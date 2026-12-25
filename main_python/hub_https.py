"""A second, HTTPS door to the same hub, so another device's browser may use its camera.

A browser opens a camera only on a secure page (or on this PC itself). The hub
makes its own certificate once (openssl, which Git for Windows brings), so the
first visit shows the browser's warning. Same handler, same login rules.
"""
import os
import shutil
import socket
import ssl
import subprocess
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

_state = {"port": 0, "ips": None}
REMAKE_AFTER = 800 * 86400          # the certificate lasts 825 days
IDLE = 30                           # seconds a silent connection may hold a thread


def find_openssl():
    got = shutil.which("openssl")
    if got:
        return got
    roots = []
    git = shutil.which("git")
    if git:
        roots.append(Path(git).resolve().parent.parent)
    roots.append(Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Git")
    for root in roots:
        for sub in ("usr/bin/openssl.exe", "mingw64/bin/openssl.exe"):
            if (root / sub).is_file():
                return str(root / sub)
    return ""


def make_cert(folder, names, ips):
    """(cert, key, why-not). Made again only when this PC's addresses change."""
    folder = Path(folder)
    cert, key, stamp = folder / "cert.pem", folder / "key.pem", folder / "made-for.txt"
    alt = ",".join(["DNS:" + n for n in ["localhost"] + names] +
                   ["IP:" + i for i in ["127.0.0.1"] + sorted(set(ips))])
    if cert.is_file() and key.is_file() and stamp.is_file() and stamp.read_text() == alt \
            and time.time() - stamp.stat().st_mtime < REMAKE_AFTER:
        return cert, key, ""
    openssl = find_openssl()
    if not openssl:
        return None, None, "openssl was not found (it comes with Git for Windows)"
    folder.mkdir(parents=True, exist_ok=True)
    cnf = folder / "openssl.cnf"
    cnf.write_text("[req]\ndistinguished_name=dn\nprompt=no\nx509_extensions=ext\n"
                   "[dn]\nCN=MICE hub\n[ext]\nsubjectAltName=%s\n" % alt)
    run = subprocess.run(
        [openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "825",
         "-config", str(cnf), "-keyout", str(key), "-out", str(cert)],
        capture_output=True, timeout=60,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if run.returncode:
        return None, None, "openssl could not make the certificate"
    os.chmod(key, 0o600)
    stamp.write_text(alt)
    return cert, key, ""


class _Server(ThreadingHTTPServer):
    allow_reuse_address = False       # never share a port another program holds
    request_queue_size = 64

    def get_request(self):
        sock, addr = super().get_request()
        sock.settimeout(IDLE)          # a stalled handshake or request ends
        return sock, addr


def port_for(asked, qc, app_id, hub_port):
    """The HTTPS port to open, 0 = none. `asked` is MICE_HTTPS_PORT ("0" = off).
    Else only the real hub or the camera app: a QC hub must not take 8443."""
    if asked:
        return int(asked)
    if qc or not (app_id == "camera" if app_id else hub_port == 8642):
        return 0
    return 8443


def stop():
    srv = _state.pop("server", None)
    if srv:
        srv.shutdown()
        srv.server_close()
    _state.update(port=0, ips=None)


def start(host, port, handler, folder, names, ips):
    """Serve `handler` over TLS on `port`. `ips` is a function. -> why not."""
    try:
        mine = ips()
        cert, key, why = make_cert(folder, [socket.gethostname()] + names, mine)
        if why:
            return why
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(str(cert), str(key))
        srv = _Server((host, port), handler)
        # the handshake happens in the visitor's own thread, so one slow
        # visitor does not stop the others from connecting
        srv.socket = ctx.wrap_socket(srv.socket, server_side=True,
                                     do_handshake_on_connect=False)
    except (OSError, ssl.SSLError, subprocess.SubprocessError) as e:
        return str(e)
    threading.Thread(target=srv.serve_forever, name="mice-https", daemon=True).start()
    _state.update(port=port, ips=ips, server=srv)
    return ""


def sender_url():
    """The address to open on the other device, or "" when HTTPS is off."""
    if not _state["port"]:
        return ""
    return "https://%s:%d/app/camera/send.html" % (_state["ips"]()[0], _state["port"])
