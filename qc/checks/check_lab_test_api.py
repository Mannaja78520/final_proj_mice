"""Guards LabTestCatalog and MICEHub.spec in exe DATA layout and allowlist enforcement."""
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import qc as F

AREA = "hub"
TITLE = "LabTestCatalog loads bundled lab_tests.d when DATA is separate, blocks non-allowlisted runs, and MICEHub.spec bundles lab_noncam"
SLOW = False


def run(t):
    sys.path.insert(0, str(F.CODE / "main_python"))
    import lab_test_api
    import hub_api_apps

    expected_noncam = {
        item["id"]
        for item in json.loads((F.CODE / "config" / "lab_tests.d" / "noncam.json").read_text(encoding="utf-8"))["tests"]
    }

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        data_dir = root / "exe_data"
        data_dir.mkdir()
        # Fake exe DATA layout: DATA/config/lab_tests.d does NOT exist; only bundled asset_root has it.
        cat = lab_test_api.LabTestCatalog(data_dir, asset_root=F.CODE)
        tests = cat.list_tests()
        found_ids = {item["id"] for item in tests}
        t.ok(expected_noncam <= found_ids,
             "catalog loads noncam.json from bundled asset_root when DATA/config/lab_tests.d is missing",
             "missing=%s" % sorted(expected_noncam - found_ids))

        # Verify run() resolves cwd to asset_root and executes noncam.rs485 --dry-run cleanly.
        res = cat.run("noncam.rs485", mode="dry_run")
        t.ok(res.get("ok") and res.get("code") == 0,
             "catalog.run executes allowlisted noncam test in dry_run mode from separate DATA root",
             str(res))

        # Verify custom drop-in in DATA merges with bundled tests and overrides matching id.
        drop_d = data_dir / "config" / "lab_tests.d"
        drop_d.mkdir(parents=True)
        (drop_d / "custom.json").write_text(json.dumps({
            "tests": [
                {"id": "custom.ping", "command": "python -c \"print('ok')\""},
                {"id": "noncam.rs485", "command": "python -c \"print('override')\""},
            ]
        }), encoding="utf-8")
        merged = {item["id"]: item["command"] for item in cat.list_tests()}
        t.ok("custom.ping" in merged and expected_noncam <= set(merged),
             "DATA drop-ins merge with bundled lab_tests.d entries")
        t.eq(merged.get("noncam.rs485"), "python -c \"print('override')\"",
             "DATA drop-in overrides bundled test with the same id")

        # Verify allowlist & mode enforcement.
        blocked = False
        try:
            cat.run("not-on-allowlist", mode="dry_run")
        except ValueError:
            blocked = True
        t.ok(blocked, "catalog.run blocks commands/ids not on the allowlist")

        bad_mode = False
        try:
            cat.build_argv({"command": "python tools/lab_noncam.py rs485"}, mode="exec")
        except ValueError:
            bad_mode = True
        t.ok(bad_mode, "catalog.build_argv rejects invalid modes")

        # Verify frozen exe does not spawn sys.executable (MiceHub.exe) as python.
        with patch.object(sys, "frozen", True, create=True), \
             patch.object(sys, "executable", str(data_dir / "MiceHub.exe")):
            argv = cat.build_argv({"command": "python tools/lab_noncam.py rs485"}, mode="dry_run")
            t.ok(Path(argv[0]).name.lower() != "micehub.exe",
                 "frozen build_argv resolves a real python interpreter instead of MiceHub.exe",
                 str(argv))

        # Verify hub_api_apps._lab_catalog() reads _hub.DATA + _hub._ROOTS/_hub.asset.
        class _FakeHub:
            DATA = data_dir / "empty_data"
            _ROOTS = [DATA, F.CODE]

            @staticmethod
            def asset(*parts):
                for r in _FakeHub._ROOTS:
                    p = r.joinpath(*parts)
                    if p.exists():
                        return p
                return _FakeHub._ROOTS[-1].joinpath(*parts)

        _FakeHub.DATA.mkdir()
        with patch.object(hub_api_apps, "_hub", _FakeHub):
            hub_tests = {item["id"] for item in hub_api_apps._lab_catalog().list_tests()}
            t.ok(expected_noncam <= hub_tests,
                 "hub_api_apps._lab_catalog() finds bundled lab_tests.d when _hub.DATA is empty")

    # Verify MICEHub.spec bundles config, tools/lab_noncam.py, tools/board_login.py, and tools/lab_tests.
    spec = (F.CODE / "MICEHub.spec").read_text(encoding="utf-8")
    t.ok('"config"' in spec and '"lab_noncam.py"' in spec and '"board_login.py"' in spec and '"lab_tests"' in spec,
         "MICEHub.spec bundles config, tools/lab_noncam.py, tools/board_login.py, and tools/lab_tests")
