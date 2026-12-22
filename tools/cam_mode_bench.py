#!/usr/bin/env python3
"""Measure delivered fps and ffmpeg CPU % for each capture mode of one DirectShow camera.

    python tools/cam_mode_bench.py "FHD Camera" --out .local/cam_probe/2026-12-02/mode_bench.json

Modes come from the camera's own `ffmpeg -list_options` text (main_python/cam_caps.py), not a hardcoded
list. Hold .local/perf/BENCH_LOCK and plan.py RUNNING while it runs (it opens the camera for ~5 s per mode).
"""
import argparse, json, re, subprocess, sys, time
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "main_python"))
import cam_caps  # noqa: E402


def list_options(device):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-f", "dshow", "-list_options", "true", "-i", f"video={device}"],
                       capture_output=True, text=True, errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.stdout + r.stderr


def modes_from(text):
    seen = []
    for m in re.finditer(r"(pixel_format|vcodec)=(\w+)\s+min s=(\d+)x(\d+) fps=([\d.]+) max s=(\d+)x(\d+) fps=([\d.]+)", text):
        kind, fmt, _, _, _, w, h, fps = m.groups()
        key = (kind, fmt, int(w), int(h), float(fps))
        if key not in seen:
            seen.append(key)
    return seen


def run_mode(device, kind, fmt, w, h, fps, secs):
    fmt_args = ["-pixel_format", fmt] if kind == "pixel_format" else ["-vcodec", fmt]
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "info", "-stats", "-f", "dshow", *fmt_args,
           "-video_size", f"{w}x{h}", "-framerate", cam_caps._fmt_fps(fps), "-i", f"video={device}", "-t", str(secs), "-f", "null", "-"]
    p = subprocess.Popen(cmd, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True, errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    cpu = 0.0
    try:
        ps = psutil.Process(p.pid)
        ps.cpu_percent(None)
        time.sleep(1.5)  # skip device start-up
        ps.cpu_percent(None)
        time.sleep(max(1.0, secs - 2.5))
        cpu = ps.cpu_percent(None) / psutil.cpu_count()
    except psutil.NoSuchProcess:
        pass  # mode refused by the camera: ffmpeg exited early, reported as ok=False
    err = p.communicate()[1]
    frames = [int(x) for x in re.findall(r"frame=\s*(\d+)", err)]
    out_t = re.findall(r"time=(\d+):(\d+):([\d.]+)", err)
    secs_out = (int(out_t[-1][0]) * 3600 + int(out_t[-1][1]) * 60 + float(out_t[-1][2])) if out_t else 0
    delivered = round(frames[-1] / secs_out, 1) if frames and secs_out > 0 else 0.0
    return {"mode": f"{w}x{h} {fmt}", "requested_fps": fps, "delivered_fps": delivered,
            "ffmpeg_cpu_pct_of_all_cores": round(cpu, 1), "ok": bool(frames)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("device"); ap.add_argument("--out"); ap.add_argument("--secs", type=float, default=5)
    ap.add_argument("--only", help="regex on 'WxH codec fps', e.g. '(3840x2160|1920x1080|1280x720) mjpeg'")
    a = ap.parse_args()
    modes = modes_from(list_options(a.device))
    if a.only:
        modes = [m for m in modes if re.search(a.only, f"{m[2]}x{m[3]} {m[1]}")]
    rows = [run_mode(a.device, *m, a.secs) for m in modes]
    txt = json.dumps({"device": a.device, "rows": rows}, indent=1)
    print(txt)
    if a.out:
        Path(a.out).write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
