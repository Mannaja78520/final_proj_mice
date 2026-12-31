"""Customizable 404 / app-unavailable fallback screen for MICE Hub.

Factory defaults live in config/hub_fallback.default.json; per-PC organizer edits
stay in .local/hub_fallback.json (gitignored) so public git stays clean.
"""
import html
import json
import os
import re
import tempfile
import threading
from pathlib import Path

_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
_TEXT_MAX = 2000
_SIZE_MIN, _SIZE_MAX = 12, 64
_WIDTH_MIN, _WIDTH_MAX = 10, 100


class HubFallback:
    """Load, validate, save and render the Hub's customizable 404/unavailable page."""

    def __init__(self, default_path, override_path):
        self.default_path = Path(default_path)
        self.override_path = Path(override_path)
        self._lock = threading.Lock()

    def defaults(self):
        return json.loads(self.default_path.read_text(encoding="utf-8"))

    def load(self):
        cfg = self.defaults()
        if self.override_path.is_file():
            try:
                raw = json.loads(self.override_path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    cfg.update(raw)
            except (OSError, ValueError):
                pass
        return self.normalize(cfg, fallback=self.defaults())

    @classmethod
    def normalize(cls, data, *, fallback=None):
        if not isinstance(data, dict):
            raise ValueError("fallback settings must be a JSON object")
        base = dict(fallback or {})
        text = str(data.get("text", base.get("text", "")))
        if len(text) > _TEXT_MAX:
            raise ValueError("message must be at most %d characters" % _TEXT_MAX)
        color = cls._hex(data.get("color", base.get("color", "#ffffff")), "color", allow_empty=False)
        bg_color = cls._hex(data.get("bg_color", base.get("bg_color", "#111827")), "bg_color", allow_empty=False)
        border_color = cls._hex(data.get("border_color", base.get("border_color", "")), "border_color", allow_empty=True)
        text_outline = cls._hex(data.get("text_outline", base.get("text_outline", "")), "text_outline", allow_empty=True)
        size = cls._int(data.get("size", base.get("size", 28)), "size", _SIZE_MIN, _SIZE_MAX)
        width_raw = cls._int(data.get("width_pct", base.get("width_pct", 0)), "width_pct", 0, _WIDTH_MAX)
        if width_raw != 0 and width_raw < _WIDTH_MIN:
            raise ValueError("width_pct must be 0 (auto) or %d-%d" % (_WIDTH_MIN, _WIDTH_MAX))
        return {
            "text": text,
            "color": color,
            "bg_color": bg_color,
            "bg_transparent": bool(data.get("bg_transparent", base.get("bg_transparent", False))),
            "border_color": border_color,
            "text_outline": text_outline,
            "size": size,
            "width_pct": width_raw,
            "scroll": bool(data.get("scroll", base.get("scroll", False))),
        }

    @staticmethod
    def _hex(value, name, *, allow_empty):
        s = "" if value is None else str(value).strip()
        if not s and allow_empty:
            return ""
        if not _HEX.match(s):
            raise ValueError("%s must be a 6-digit hex color like #ffffff" % name)
        return s.lower()

    @staticmethod
    def _int(value, name, low, high):
        if isinstance(value, bool):
            raise ValueError("%s must be a whole number" % name)
        try:
            n = int(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("%s must be a whole number" % name) from exc
        if not low <= n <= high:
            raise ValueError("%s must be between %d and %d" % (name, low, high))
        return n

    def save(self, data):
        with self._lock:
            clean = self.normalize(data, fallback=self.load())
            self.override_path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(dir=str(self.override_path.parent), suffix=".tmp")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(json.dumps(clean, ensure_ascii=False, indent=2) + "\n")
                os.replace(tmp_name, self.override_path)
            except Exception:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
                raise
            return clean

    def reset(self):
        with self._lock:
            if self.override_path.is_file():
                self.override_path.unlink()
            return self.defaults()

    def render_html(self, code=404, detail=""):
        cfg = self.load()
        text = (cfg["text"] or "").strip() or self.defaults()["text"]
        escaped = html.escape(text)
        scroll_line = html.escape(re.sub(r"\s*\n+\s*", "  •  ", text))
        duration = max(8, round(len(scroll_line) * 0.16))
        page_bg = "#0f172a" if cfg["bg_transparent"] else cfg["bg_color"]
        box_bg = "transparent" if cfg["bg_transparent"] else cfg["bg_color"]
        border_css = ("2px solid %s" % cfg["border_color"]) if cfg["border_color"] else "none"
        outline_css = (
            "-webkit-text-stroke:0.08em %s;paint-order:stroke fill;" % cfg["text_outline"]
            if cfg["text_outline"] else ""
        )
        width_css = (
            ("%d%%" % cfg["width_pct"])
            if cfg["width_pct"] > 0 else ("100%" if cfg["scroll"] else "auto")
        )
        if cfg["scroll"]:
            body_html = (
                '<div class="marquee"><div class="track">'
                '<span class="item">%s</span>'
                '<span class="item dup" aria-hidden="true">%s</span>'
                '</div></div>'
            ) % (scroll_line, scroll_line)
        else:
            body_html = '<p class="msg">%s</p>' % escaped
        detail_html = (
            '<p class="detail">%s</p>' % html.escape(detail)
            if detail else ""
        )
        return (
            "<!doctype html><html lang=\"th\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<title>%d — MICE</title><style>"
            "*{box-sizing:border-box}"
            "html,body{margin:0;min-height:100%%;font-family:system-ui,-apple-system,Segoe UI,sans-serif;"
            "background:%s;color:%s}"
            "body{display:flex;align-items:center;justify-content:center;min-height:100vh;min-height:100dvh;padding:24px}"
            ".wrap{width:100%%;max-width:1100px;display:flex;flex-direction:column;"
            "align-items:center;gap:20px;text-align:center}"
            ".box{width:%s;max-width:100%%;padding:20px 28px;border-radius:16px;"
            "background:%s;border:%s;font-size:%dpx;font-weight:700;line-height:1.4;%s"
            "overflow:hidden}"
            ".msg{margin:0;white-space:pre-line;overflow-wrap:break-word}"
            ".marquee{width:100%%;overflow:hidden}"
            ".track{display:inline-flex;align-items:center;width:max-content;white-space:nowrap;"
            "animation:miceScroll %ds linear infinite}"
            ".item{padding-right:3em}"
            "@keyframes miceScroll{from{transform:translate3d(0,0,0)}to{transform:translate3d(-50%%,0,0)}}"
            ".actions{display:flex;gap:12px;flex-wrap:wrap;justify-content:center}"
            ".btn{display:inline-block;padding:10px 20px;border-radius:999px;"
            "border:1px solid rgba(255,255,255,.35);color:#fff;text-decoration:none;"
            "background:rgba(255,255,255,.12);font-size:15px;font-weight:600}"
            ".detail{margin:0;font-size:13px;opacity:.65;max-width:65ch;overflow-wrap:anywhere}"
            "@media (prefers-reduced-motion:reduce){"
            ".track{animation:none;white-space:pre-line;width:auto}.dup{display:none}}"
            "</style></head><body><main class=\"wrap\" role=\"main\">"
            "<div class=\"box\" data-testid=\"hub-fallback-box\">%s</div>"
            "<div class=\"actions\"><a class=\"btn\" href=\"/\">กลับหน้าหลัก / Home</a></div>"
            "%s</main></body></html>"
        ) % (code, page_bg, cfg["color"], width_css, box_bg, border_css,
             cfg["size"], outline_css, duration, body_html, detail_html)
