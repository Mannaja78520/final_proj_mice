"""Hub Video API and link-fetcher logic without a browser (non-browser QC).

Covers main_python/hub_video.py and /api/video/* routes in hub_api_studio.py:
* Google Drive and Dropbox share-link rewriting (and share HTML refusal);
* choosing direct download (Content-Type or magic-byte sniff) vs yt-dlp;
* fake yt-dlp script execution (success, error message, missing binary);
* keep-count pruning of old cached files while sparing active jobs;
* human-readable error messages via Links.say() and size/URL guards;
* /api/video/fetch, /api/video/file (200, 206 Range, 416), /api/video/put, /api/video/lan.
"""
import functools
import http.server
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import qc as F

AREA = "studio"
TITLE = "hub_video converts share links, picks direct vs yt-dlp, prunes cache, and explains errors"
SLOW = False

# Minimal valid headers so _sniff() recognizes mp4 / webm without ffmpeg.
FAKE_MP4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"\x00" * 64
FAKE_WEBM = b"\x1a\x45\xdf\xa3\x9f\x42\x86\x81\x01\x42\xf7\x81\x01\x42\xf2\x81" + b"\x00" * 64


class _VideoHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def guess_type(self, path):
        if path.endswith(".bin"):
            return "application/octet-stream"
        if path.endswith(".mp3"):
            return "audio/mpeg"
        return super().guess_type(path)


def _serve(folder):
    srv = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0),
        functools.partial(_VideoHandler, directory=str(folder)),
    )
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/" % srv.server_port


def _wait(links, jid, seconds=15):
    end = time.time() + seconds
    while links.status(jid)["state"] == "working" and time.time() < end:
        time.sleep(0.05)
    return links.status(jid)


def _req(url, data=None, headers=None):
    req = F._with_cookie(
        urllib.request.Request(
            url, data=data, headers=headers or {},
            method="POST" if data is not None else "GET",
        )
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def _write_fake_ytdlp(script_path):
    """Create a cross-platform fake yt-dlp Python script in a temp folder."""
    script_path.write_text(
        'import os, pathlib, sys\n'
        'args = sys.argv[1:]\n'
        'if "--version" in args:\n'
        '    print("2026.01.01")\n'
        '    sys.exit(0)\n'
        'url = args[-1]\n'
        'if "fail_private" in url:\n'
        '    print("ERROR: [youtube] xyz: Private video. Sign in if you have access")\n'
        '    sys.exit(1)\n'
        'out_tmpl = args[args.index("-o") + 1]\n'
        'out_path = pathlib.Path(out_tmpl.replace("%(ext)s", "mp4"))\n'
        'out_path.write_bytes(b"\\x00\\x00\\x00\\x18ftypmp42" + b"Y" * 40)\n'
        'print("MICETITLE Fake Video Title")\n'
        'print("MICEPCT 50.0%")\n'
        'print("MICEFILE " + str(out_path))\n'
        'sys.exit(0)\n',
        encoding="utf-8",
    )


def _test_share_patterns(t, cfg):
    shares = {s["id"]: s for s in cfg["shares"]}
    drive = shares["drive"]
    for url in (
        "https://drive.google.com/file/d/1AbCdEfGhIjKlMnOp/view?usp=sharing",
        "https://drive.google.com/open?id=1AbCdEfGhIjKlMnOp",
        "https://drive.google.com/uc?export=view&id=1AbCdEfGhIjKlMnOp",
    ):
        m = re.search(drive["match"], url)
        direct = m.expand(drive["direct"]) if m else ""
        t.ok(
            m and "drive.usercontent.google.com/download?id=1AbCdEfGhIjKlMnOp" in direct,
            "Drive share link converts to direct download: %s" % url,
            direct,
        )

    dropbox = shares["dropbox"]
    for url in (
        "https://www.dropbox.com/scl/fi/ab/x.mp4?rlkey=k&dl=0",
        "https://dropbox.com/s/abcdef123456/clip.mp4?dl=0",
    ):
        m = re.search(dropbox["match"], url)
        direct = m.expand(dropbox["direct"]) if m else ""
        t.ok(
            m and direct.endswith("dl=1"),
            "Dropbox share link converts dl=0 to dl=1: %s" % url,
            direct,
        )


def _test_direct_vs_ytdlp(t, hub_video, cfg_path, tmp, local):
    cache = tmp / "cache_fetch"
    links = hub_video.Links(cfg_path, cache)
    links.allow_local = True

    fake_yt = tmp / "fake_ytdlp.py"
    _write_fake_ytdlp(fake_yt)
    links.cfg["ytdlp"]["run"] = [[sys.executable, str(fake_yt)]]
    links._ytdlp = None

    # 1. Direct video by Content-Type (.mp4)
    st = _wait(links, links.start(local + "clip.mp4")[0])
    t.ok(
        st["state"] == "done" and st["how"] == "" and st["size"] == len(FAKE_MP4),
        "direct video Content-Type saves without yt-dlp",
        st,
    )

    # 2. Direct video by magic bytes when server answers application/octet-stream
    st = _wait(links, links.start(local + "drive_blob.bin")[0])
    t.ok(
        st["state"] == "done" and st["how"] == "" and st["size"] == len(FAKE_WEBM),
        "octet-stream WebM is sniffed and saved directly",
        st,
    )

    # 3. Audio-only link is rejected in plain words
    st = _wait(links, links.start(local + "only_sound.mp3")[0])
    t.ok(
        st["state"] == "failed" and "sound only" in st["error"].lower(),
        "audio-only link explains Moves needs a video",
        st,
    )

    # 4. HTML page routes to fake yt-dlp and succeeds
    st = _wait(links, links.start(local + "page.html")[0])
    t.ok(
        st["state"] == "done" and st["how"] == "yt-dlp" and st["title"] == "Fake Video Title" and st["size"] > 0,
        "HTML page routes to yt-dlp and records title/file",
        st,
    )

    # 5. Fake yt-dlp error maps to human-readable message
    st = _wait(links, links.start(local + "page.html?fail_private=1")[0])
    t.ok(
        st["state"] == "failed" and "needs a login" in st["error"].lower() and "Private video" in st["tech"],
        "yt-dlp failure maps to human-readable error and keeps tech detail",
        st,
    )

    # 6. Share URL rewriting end-to-end (direct video succeeds, HTML refuses without yt-dlp)
    links.cfg["shares"] = [
        {
            "id": "qc",
            "label": "QC share",
            "match": re.escape(local) + r"share/([\w.]+)",
            "direct": local + r"\1",
            "html": "Open Share settings to Anyone with the link.",
        }
    ]
    st = _wait(links, links.start(local + "share/clip.mp4")[0])
    t.ok(
        st["state"] == "done" and st["how"] == "QC share",
        "share link rewrites to direct download",
        st,
    )
    st = _wait(links, links.start(local + "share/page.html")[0])
    t.ok(
        st["state"] == "failed" and st["error"] == "Open Share settings to Anyone with the link.",
        "share link returning HTML shows share instructions instead of yt-dlp",
        st,
    )

    # 7. Missing yt-dlp shows install command
    none_links = hub_video.Links(cfg_path, tmp / "cache_none")
    none_links.allow_local = True
    none_links.cfg["ytdlp"]["run"] = [["no-such-yt-dlp-qc-1214"]]
    st = _wait(none_links, none_links.start(local + "page.html")[0])
    t.ok(
        st["state"] == "failed" and none_links.cfg["ytdlp"]["install"] in st["error"],
        "missing yt-dlp names install command",
        st,
    )


def _test_keep_pruning(t, hub_video, cfg_path, tmp):
    keep_dir = tmp / "cache_keep"
    keep_dir.mkdir(parents=True, exist_ok=True)
    links = hub_video.Links(cfg_path, keep_dir)
    links.cfg["keep"] = 2  # keep * 2 == 4 files

    base_t = time.time() - 100
    created = []
    for i in range(6):
        f = keep_dir / ("old_%d.mp4" % i)
        f.write_bytes(b"x")
        os.utime(f, (base_t + i * 10, base_t + i * 10))
        created.append(f)

    # Mark oldest file as belonging to a currently working job so it is spared.
    links.jobs["busy1"] = {"file": str(created[0]), "state": "working"}
    links._new_file("newest", ".mp4")

    t.ok(created[0].is_file(), "working job file is spared from keep pruning")
    t.ok(not created[1].is_file(), "oldest idle file beyond keep*2 is pruned")
    for idx in range(2, 6):
        t.ok(created[idx].is_file(), "newest file %d within keep*2 is kept" % idx)


def _test_error_messages_and_guards(t, hub_video, cfg_path, tmp):
    links = hub_video.Links(cfg_path, tmp / "cache_err")
    cases = [
        ("Sign in to confirm you're not a bot", "not a robot"),
        ("Unable to download video data: HTTP Error 403", "update the link reader"),
        ("ERROR: Private video. Sign in", "needs a login"),
        ("ERROR: Video unavailable in your country", "not there any more"),
        ("ERROR: Unsupported URL", "no video at this link"),
        ("HTTP Error 429: Too Many Requests", "too many tries"),
        ("File is larger than max-filesize", "too big"),
        ("urlopen error [Errno 11001] getaddrinfo failed", "could not reach the site"),
        ("completely unexpected failure xyz", "could not be read"),
    ]
    for tech, expected in cases:
        msg = links.say(tech)
        t.ok(expected in msg.lower(), "say() translates %r" % tech, msg)

    for bad in ("ftp://example.com/v.mp4", "not-a-url"):
        jid, why = links.start(bad)
        t.ok(jid is None and "https://" in why, "non-web link rejected: %s" % bad, why)

    for bad in ("http://127.0.0.1/v.mp4", "http://localhost/v.mp4", "http://169.254.169.254/latest/"):
        jid, why = links.start(bad)
        t.ok(jid is None and "this pc itself" in why.lower(), "local/metadata link rejected: %s" % bad, why)

    jid, why = links.start("http://192.168.50.10/v.mp4")
    t.ok(jid is None and "own network" in why.lower(), "unlisted LAN link rejected", why)

    links.cfg["maxMB"] = 1
    try:
        links.put(lambda n: b"0" * n, 2 << 20, "big.mp4")
        t.ok(False, "put() over maxMB should raise ValueError")
    except ValueError as e:
        t.ok("too big" in str(e).lower(), "put() over maxMB raises human-readable error", str(e))


def _test_api_routes(t, hub_video, cfg_path, tmp, local):
    import hub_api_studio

    base, _main = F.start_hub()
    orig_links = hub_api_studio.LINKS
    links = hub_video.Links(cfg_path, tmp / "cache_api", lan_file=tmp / "lan_api.json")
    links.allow_local = True
    hub_api_studio.LINKS = links
    try:
        body = json.dumps({"url": local + "clip.mp4"}).encode()
        F.logout_qc()
        code, _, _ = _req(base + "/api/video/fetch", body, {"Content-Type": "application/json"})
        t.eq(code, 401, "/api/video/fetch requires login")

        F.login(base)
        code, _, raw = _req(base + "/api/video/fetch", body, {"Content-Type": "application/json"})
        got = json.loads(raw or b"{}")
        jid = got.get("id", "")
        t.ok(code == 200 and jid, "/api/video/fetch starts job", raw[:160])

        st = _wait(links, jid)
        t.eq(st["state"], "done", "fetched clip completes")

        code, _, raw = _req(base + "/api/video/fetch?id=" + jid)
        t.ok(code == 200 and json.loads(raw)["state"] == "done", "GET /api/video/fetch?id= returns status")

        code, h, raw = _req(base + "/api/video/file?id=" + jid, headers={"Range": "bytes=4-11"})
        t.ok(
            code == 206 and raw == FAKE_MP4[4:12]
            and h.get("Content-Range") == "bytes 4-11/%d" % len(FAKE_MP4),
            "/api/video/file supports 206 Range requests",
            (code, h.get("Content-Range")),
        )

        code, _, _ = _req(base + "/api/video/file?id=" + jid, headers={"Range": "bytes=99999-999999"})
        t.eq(code, 416, "/api/video/file returns 416 for out-of-bounds Range")

        code, _, raw = _req(base + "/api/video/file?id=" + jid)
        t.ok(code == 200 and raw == FAKE_MP4, "/api/video/file returns full file")

        code, _, raw = _req(
            base + "/api/video/put?name=uploaded.webm", FAKE_WEBM,
            {"Content-Type": "application/octet-stream"},
        )
        pid = json.loads(raw or b"{}").get("id", "")
        code2, _, back = _req(base + "/api/video/file?id=" + pid)
        t.ok(code == 200 and code2 == 200 and back == FAKE_WEBM, "/api/video/put stores and serves file")

        lan_hdr = {"Content-Type": "application/json"}
        code, _, raw = _req(base + "/api/video/lan", json.dumps({"add": "192.168.77.5"}).encode(), lan_hdr)
        t.ok(code == 200 and json.loads(raw)["hosts"] == ["192.168.77.5"], "/api/video/lan adds host")
        code, _, _ = _req(base + "/api/video/lan", json.dumps({"add": "127.0.0.1"}).encode(), lan_hdr)
        t.eq(code, 400, "/api/video/lan rejects loopback")
        code, _, raw = _req(base + "/api/video/lan", json.dumps({"remove": "192.168.77.5"}).encode(), lan_hdr)
        t.ok(code == 200 and json.loads(raw)["hosts"] == [], "/api/video/lan removes host")
    finally:
        hub_api_studio.LINKS = orig_links


def run(t):
    if str(F.HUB) not in sys.path:
        sys.path.insert(0, str(F.HUB))
    import hub_video

    tmp = Path(tempfile.mkdtemp(prefix="qc_hub_video_"))
    web = tmp / "web"
    web.mkdir()
    (web / "clip.mp4").write_bytes(FAKE_MP4)
    (web / "drive_blob.bin").write_bytes(FAKE_WEBM)
    (web / "only_sound.mp3").write_bytes(b"ID3" + b"\x00" * 32)
    (web / "page.html").write_text("<html><body>not a direct video</body></html>", encoding="utf-8")

    cfg_path = F.CODE / "config" / "video_links.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    srv, local = _serve(web)
    try:
        _test_share_patterns(t, cfg)
        _test_direct_vs_ytdlp(t, hub_video, cfg_path, tmp, local)
        _test_keep_pruning(t, hub_video, cfg_path, tmp)
        _test_error_messages_and_guards(t, hub_video, cfg_path, tmp)
        _test_api_routes(t, hub_video, cfg_path, tmp, local)
    finally:
        srv.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)
