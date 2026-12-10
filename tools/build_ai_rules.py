"""Build CLAUDE.md, AGENTS.md, GEMINI.md, and tools/ai_brief.txt from one source.

User order (2026-12-02, ai-rules-gen-1202): keep every shared AI rule once in
docs/ai_rules/*.md + docs/ai_rules/manifest.json so all four entry files stay
in sync without copy-paste drift. Edit parts in docs/ai_rules/, then run:

    python tools/build_ai_rules.py
    python tools/build_ai_rules.py --check
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RULES_DIR = Path("docs/ai_rules")
MANIFEST_NAME = "manifest.json"
NEWLINES = {"crlf": "\r\n", "lf": "\n"}


@dataclass(frozen=True)
class RuleTarget:
    """One generated AI rule file declared in docs/ai_rules/manifest.json."""

    path: str
    parts: tuple[str, ...]
    newline: str = "crlf"
    banner: bool = True

    def line_ending(self) -> str:
        if self.newline not in NEWLINES:
            raise ValueError(f"Unsupported newline {self.newline!r} for {self.path}")
        return NEWLINES[self.newline]


class AiRulesBuilder:
    """Data-driven builder that renders and verifies generated AI rule files."""

    def __init__(self, repo_root: Path | None = None, rules_dir: Path | None = None):
        self.repo_root = Path(repo_root) if repo_root else ROOT
        self.rules_dir = (
            Path(rules_dir)
            if rules_dir
            else self.repo_root / DEFAULT_RULES_DIR
        )
        self.manifest_path = self.rules_dir / MANIFEST_NAME

    def load_manifest(self) -> tuple[str, list[RuleTarget]]:
        raw = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        banner = str(raw.get("generated_banner", "")).strip()
        targets: list[RuleTarget] = []
        for entry in raw.get("targets", []):
            targets.append(
                RuleTarget(
                    path=str(entry["path"]),
                    parts=tuple(str(p) for p in entry["parts"]),
                    newline=str(entry.get("newline", "crlf")).lower(),
                    banner=bool(entry.get("banner", True)),
                )
            )
        return banner, targets

    def render(self, target: RuleTarget, banner_text: str) -> bytes:
        chunks: list[str] = []
        if target.banner and banner_text:
            chunks.append(banner_text)
        for rel_part in target.parts:
            part_path = self.rules_dir / rel_part
            if not part_path.is_file():
                raise FileNotFoundError(f"Missing rule part: {part_path}")
            text = part_path.read_text(encoding="utf-8")
            normalized = text.replace("\r\n", "\n").replace("\r", "\n").strip()
            if normalized:
                chunks.append(normalized)
        joined = "\n\n".join(chunks) + "\n"
        eol = target.line_ending()
        if eol != "\n":
            joined = joined.replace("\n", eol)
        return joined.encode("utf-8")

    def build_all(self) -> dict[str, bytes]:
        banner_text, targets = self.load_manifest()
        return {t.path: self.render(t, banner_text) for t in targets}

    def write_all(self) -> list[str]:
        written: list[str] = []
        for rel_path, expected in self.build_all().items():
            dest = self.repo_root / rel_path
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.is_file() or dest.read_bytes() != expected:
                dest.write_bytes(expected)
                written.append(rel_path)
        return written

    def check_all(self) -> list[str]:
        drifted: list[str] = []
        for rel_path, expected in self.build_all().items():
            dest = self.repo_root / rel_path
            # git hands out LF on Linux and CRLF on Windows: only the text can drift
            if not dest.is_file() or dest.read_bytes().splitlines() != expected.splitlines():
                drifted.append(rel_path)
        return drifted


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build or check generated AI rule files from docs/ai_rules/."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify generated files match docs/ai_rules/ without writing.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Override repository root (default: parent of tools/).",
    )
    args = parser.parse_args(argv)
    builder = AiRulesBuilder(repo_root=args.root)
    if args.check:
        drifted = builder.check_all()
        if drifted:
            print(
                "AI rule files out of sync (run python tools/build_ai_rules.py): "
                + ", ".join(drifted),
                file=sys.stderr,
            )
            return 1
        print("OK: all generated AI rule files match docs/ai_rules/.")
        return 0
    changed = builder.write_all()
    if changed:
        print("Updated: " + ", ".join(changed))
    else:
        print("Up to date: no AI rule files changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
