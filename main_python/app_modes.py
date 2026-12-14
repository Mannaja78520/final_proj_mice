"""Per-app mode registry: realtime vs offline-quality (2026-12-02).

All apps, mode definitions and defaults live in config/app_modes.json so adding
an app or mode needs one data entry, never code. Partner (friend) apps default
to realtime and keep their default behaviour unchanged unless a caller
explicitly opts into an offline-quality mode.
"""
from dataclasses import asdict, dataclass
import json
import os
import re
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CODE = _HERE.parent
_DEFAULT_CONFIG = _CODE / "config" / "app_modes.json"

if str(_CODE / "tools") not in sys.path:
    sys.path.insert(0, str(_CODE / "tools"))

try:
    import registry as _registry
except Exception:                                        # noqa: BLE001
    _registry = None


def strip_jsonc(text):
    """Strip // line comments (outside strings) and trailing commas from JSONC."""
    out = []
    for line in text.splitlines():
        in_str, esc, cut = False, False, None
        for i, ch in enumerate(line):
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = not in_str
            elif not in_str and ch == "/" and line[i:i + 2] == "//":
                cut = i
                break
        out.append(line[:cut] if cut is not None else line)
    return re.sub(r",(\s*[}\]])", r"\1", "\n".join(out))


def load_jsonc(path):
    """Read a JSONC config file via tools.registry when available, with a string-safe fallback."""
    p = Path(path)
    if not p.is_file():
        return {}
    if _registry is not None:
        return _registry.load(p, {}) or {}
    return json.loads(strip_jsonc(p.read_text(encoding="utf-8")))


_load_jsonc = load_jsonc


@dataclass(frozen=True)
class ModeSpec:
    """Metadata for one execution mode from config/app_modes.json."""

    id: str
    label: str
    offline: bool
    opt_in: bool
    priority: str
    description: str = ""

    def to_dict(self):
        return asdict(self)


@dataclass(frozen=True)
class AppModeEntry:
    """Mode capabilities and defaults for one app."""

    app_id: str
    default: str
    modes: tuple
    partner: str = ""
    preserve_partner_default: bool = False
    mode_config: tuple = ()    # tuple of (mode_id, rel_path) pairs

    def config_for(self, mode_id):
        for mid, rel in self.mode_config:
            if mid == mode_id:
                return rel
        return ""

    def to_dict(self):
        return {
            "app_id": self.app_id,
            "default": self.default,
            "modes": list(self.modes),
            "partner": self.partner,
            "preservePartnerDefault": self.preserve_partner_default,
            "modeConfig": dict(self.mode_config),
        }


class AppModesRegistry:
    """Data-driven registry mapping each app to its supported execution modes."""

    def __init__(self, path=None, loader=None, code_root=None):
        self._explicit_path = Path(path) if path else None
        self._loader = loader or _load_jsonc
        self.code_root = Path(code_root) if code_root else _CODE
        self._default_mode = ""
        self._modes = {}
        self._apps = {}
        self.reload()

    @property
    def path(self):
        if self._explicit_path is not None:
            return self._explicit_path
        env = os.environ.get("MICE_APP_MODES_CONFIG")
        return Path(env) if env else _DEFAULT_CONFIG

    def reload(self):
        data = self._loader(self.path)
        if not isinstance(data, dict) or not data.get("modes"):
            raise ValueError("app_modes config missing modes table: %s" % self.path)
        raw_modes = data.get("modes")
        if not isinstance(raw_modes, dict):
            raise ValueError("modes must be a JSON object")

        modes = {}
        for mid, spec in raw_modes.items():
            if not isinstance(spec, dict):
                raise ValueError("mode %r must be an object" % (mid,))
            modes[str(mid)] = ModeSpec(
                id=str(mid),
                label=str(spec.get("label") or mid),
                offline=bool(spec.get("offline", False)),
                opt_in=bool(spec.get("optIn", False)),
                priority=str(spec.get("priority") or "latency"),
                description=str(spec.get("description") or ""),
            )

        global_default = str(data.get("defaultMode") or "")
        if global_default not in modes:
            raise ValueError("defaultMode %r is not defined in modes" % (global_default,))
        if modes[global_default].opt_in:
            raise ValueError("defaultMode %r cannot be opt-in" % (global_default,))

        raw_apps = data.get("apps") or {}
        if not isinstance(raw_apps, dict):
            raise ValueError("apps must be a JSON object")

        apps = {}
        for app_id, row in raw_apps.items():
            if not isinstance(row, dict):
                raise ValueError("app %r must be an object" % (app_id,))
            supported = tuple(str(m) for m in (row.get("modes") or ()))
            if not supported:
                raise ValueError("app %r must declare at least one mode" % (app_id,))
            for m in supported:
                if m not in modes:
                    raise ValueError("app %r names unknown mode %r" % (app_id, m))
            app_default = str(row.get("default") or global_default)
            if app_default not in supported:
                raise ValueError("app %r default %r not in its modes" % (app_id, app_default))
            preserve = bool(row.get("preservePartnerDefault", False))
            if preserve and (app_default != global_default or modes[app_default].opt_in):
                raise ValueError(
                    "partner app %r must default to non-opt-in %r" % (app_id, global_default)
                )
            raw_mc = row.get("modeConfig") or {}
            mc_pairs = []
            if isinstance(raw_mc, dict):
                for mk, mv in raw_mc.items():
                    if str(mk) not in supported:
                        raise ValueError(
                            "app %r modeConfig names unsupported mode %r" % (app_id, mk)
                        )
                    mc_pairs.append((str(mk), str(mv)))
            apps[str(app_id)] = AppModeEntry(
                app_id=str(app_id),
                default=app_default,
                modes=supported,
                partner=str(row.get("partner") or ""),
                preserve_partner_default=preserve,
                mode_config=tuple(mc_pairs),
            )

        self._default_mode = global_default
        self._modes = modes
        self._apps = apps
        return self

    def global_default(self):
        return self._default_mode

    def modes(self):
        return dict(self._modes)

    def mode_spec(self, mode_id):
        return self._modes.get(str(mode_id))

    def apps(self):
        return dict(self._apps)

    def app(self, app_id):
        return self._apps.get(str(app_id))

    def default_mode(self, app_id):
        entry = self._apps.get(str(app_id))
        return entry.default if entry else self._default_mode

    def supported_modes(self, app_id):
        entry = self._apps.get(str(app_id))
        return entry.modes if entry else (self._default_mode,)

    def supports(self, app_id, mode_id):
        return str(mode_id) in self.supported_modes(app_id)

    def apps_with_mode(self, mode_id):
        mid = str(mode_id)
        return sorted(aid for aid, entry in self._apps.items() if mid in entry.modes)

    def mode_config_path(self, app_id, mode_id):
        entry = self._apps.get(str(app_id))
        if not entry:
            return None
        rel = entry.config_for(str(mode_id))
        return (self.code_root / rel) if rel else None

    def resolve(self, app_id, requested=None, *, opt_in=False):
        """Return effective mode or raise ValueError on invalid/unconfirmed opt-in."""
        if requested is None or str(requested).strip() == "":
            return self.default_mode(app_id)
        req = str(requested).strip()
        if not self.supports(app_id, req):
            raise ValueError("app %r does not support mode %r" % (app_id, req))
        spec = self._modes[req]
        if spec.opt_in and not opt_in:
            raise ValueError("mode %r for app %r requires opt_in=True" % (req, app_id))
        return req

    def choose(self, app_id, requested=None, *, opt_in=False):
        """Safe resolver: (effective_mode, reason). Never raises on bad requests."""
        fallback = self.default_mode(app_id)
        if requested is None or str(requested).strip() == "":
            return fallback, ""
        req = str(requested).strip()
        if not self.supports(app_id, req):
            return fallback, "mode %r is not supported by %r" % (req, app_id)
        spec = self._modes[req]
        if spec.opt_in and not opt_in:
            return fallback, "mode %r is opt-in only" % (req,)
        return req, ""

    def to_dict(self):
        return {
            "defaultMode": self._default_mode,
            "modes": {k: v.to_dict() for k, v in self._modes.items()},
            "apps": {k: v.to_dict() for k, v in self._apps.items()},
        }
