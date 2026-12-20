#!/usr/bin/env python3
"""Static checker for a mockups tree or one dated round.

Checks HTML parse errors, local relative links, gallery coverage, round README presence,
the root README, duplicate asset hashes, unreferenced round files and a size report.

Usage:
  python3 scripts/check_mockups.py <mockups-root> [--round <round-dir>] [--budget-mb 50] [--baseline <file>] [--json]

With --round, checks run strictly on that round; the size report still covers the root.
With no --baseline, <mockups-root>/.check-baseline is read when it exists: one round path
per line (comments with #), and any finding under those rounds is left out of the report.
Exit code 1 on errors, 0 with warnings only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

VOID = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "param",
    "source",
    "track",
    "wbr",
}
SKIP_SCHEMES = {"data", "http", "https", "mailto", "tel", "javascript", "about"}
ASSET_EXTS = {
    ".css",
    ".js",
    ".mjs",
    ".woff",
    ".woff2",
    ".ttf",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".svg",
    ".gif",
    ".json",
}
TEXT_EXTS = {".html", ".css", ".md", ".svg", ".js", ".mjs"}
ROUND_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class TolerantHTMLParser(HTMLParser):
    """Collect local references and detect unbalanced tags without HTML5 auto-close surprises."""

    # opening tag -> sibling tags it implicitly closes when on top of the stack
    SIBLING_CLOSE = {
        "li": {"li"},
        "tr": {"tr"},
        "td": {"td", "th"},
        "th": {"td", "th"},
        "thead": {"thead", "tbody", "tfoot"},
        "tbody": {"tbody", "thead", "tfoot"},
        "option": {"option"},
        "dt": {"dt", "dd"},
        "dd": {"dt", "dd"},
    }
    # opening these tags closes an open <p>
    BLOCK_CLOSES_P = {
        "address",
        "article",
        "aside",
        "blockquote",
        "details",
        "div",
        "dl",
        "fieldset",
        "figcaption",
        "figure",
        "footer",
        "form",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "header",
        "hgroup",
        "hr",
        "main",
        "menu",
        "nav",
        "ol",
        "p",
        "pre",
        "section",
        "table",
        "ul",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, tuple[int, int]]] = []
        self.errors: list[str] = []
        self.refs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag not in VOID:
            if self.stack and self.stack[-1][0] == "p" and tag in self.BLOCK_CLOSES_P:
                self.stack.pop()
            closers = self.SIBLING_CLOSE.get(tag)
            if closers and self.stack and self.stack[-1][0] in closers:
                self.stack.pop()
            self.stack.append((tag, self.getpos()))
        for name, value in attrs:
            if name in {"href", "src"} and value:
                self.refs.append(value)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if name in {"href", "src"} and value:
                self.refs.append(value)

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID:
            return
        if not self.stack:
            self.errors.append(f"line {self.getpos()[0]}: unexpected </{tag}>")
            return
        if self.stack[-1][0] == tag:
            self.stack.pop()
            return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                unclosed = [t for t, _ in self.stack[i + 1 :]]
                self.errors.append(
                    f"line {self.getpos()[0]}: </{tag}> closes past unclosed {', '.join(unclosed)}"
                )
                del self.stack[i:]
                return
        self.errors.append(f"line {self.getpos()[0]}: unmatched </{tag}>")


def local_target(base: Path, ref: str) -> Path | None:
    ref = ref.strip()
    if not ref or ref.startswith("#"):
        return None
    parts = urlsplit(ref)
    if parts.scheme.lower() in SKIP_SCHEMES or ref.startswith("//"):
        return None
    path = unquote(parts.path)
    if not path:
        return None
    return (base / path).resolve()


def parse_html(path: Path) -> tuple[TolerantHTMLParser, str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    parser = TolerantHTMLParser()
    parser.feed(text)
    parser.close()
    for tag, (line, _col) in reversed(parser.stack):
        if tag not in {"html", "body", "head"}:
            parser.errors.append(f"line {line}: unclosed <{tag}>")
    return parser, text


def css_refs(css_path: Path) -> list[Path]:
    css = css_path.read_text(encoding="utf-8", errors="replace")
    out = []
    for match in re.finditer(r"""url\(\s*(['"]?)([^'")]+)\1\s*\)""", css):
        ref = match.group(2).strip()
        target = local_target(css_path.parent, ref)
        if target is not None:
            out.append(target)
    return out


def md_refs(md_path: Path) -> list[Path]:
    text = md_path.read_text(encoding="utf-8", errors="replace")
    out = []
    for match in re.finditer(r"\[[^\]]*\]\(([^)\s]+)", text):
        target = local_target(md_path.parent, match.group(1))
        if target is not None:
            out.append(target)
    return out


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def human_bytes(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


def collect_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*") if p.is_file())


def check_tree(root: Path, round_dir: Path | None, budget_mb: float) -> dict:
    report = {
        "root": str(root),
        "scope": str(round_dir or root),
        "errors": [],
        "warnings": [],
        "pages": 0,
        "links": 0,
        "duplicates": [],
        "size": {},
    }
    scope = round_dir or root
    if not scope.exists() or not scope.is_dir():
        report["errors"].append(f"scope is not a directory: {scope}")
        return report

    html_files = sorted(scope.rglob("*.html"))
    report["pages"] = len(html_files)
    parsed: dict[Path, TolerantHTMLParser] = {}
    referenced: set[Path] = set()

    for html_path in html_files:
        parser, _text = parse_html(html_path)
        parsed[html_path] = parser
        for error in parser.errors:
            report["errors"].append(f"{html_path.relative_to(root)}: {error}")
        for ref in parser.refs:
            target = local_target(html_path.parent, ref)
            if target is None:
                continue
            report["links"] += 1
            referenced.add(target)
            if not target.exists():
                report["errors"].append(
                    f"{html_path.relative_to(root)}: broken link {ref!r} -> {target}"
                )

    # Link targets referenced from CSS and markdown also count as used files.
    for path in collect_files(scope):
        if path.suffix.lower() == ".css":
            for target in css_refs(path):
                referenced.add(target)
                if not target.exists():
                    report["errors"].append(f"{path.relative_to(root)}: missing CSS url {target}")
        elif path.suffix.lower() == ".md":
            for target in md_refs(path):
                referenced.add(target)
                if not target.exists():
                    report["errors"].append(f"{path.relative_to(root)}: broken markdown link {target}")

    # Gallery coverage: every dated round with multiple HTML pages needs an index linking them.
    by_dir: dict[Path, list[Path]] = defaultdict(list)
    for html_path in html_files:
        by_dir[html_path.parent].append(html_path)
    for directory, pages in sorted(by_dir.items()):
        if len(pages) <= 1:
            continue
        index = directory / "index.html"
        is_round = ROUND_NAME.match(directory.name) is not None
        if not index.exists():
            if is_round or round_dir is not None:
                report["errors"].append(
                    f"{directory.relative_to(root)}: {len(pages)} pages but no index.html gallery"
                )
            else:
                report["warnings"].append(f"{directory.relative_to(root)}: no index.html")
            continue
        index_targets = set()
        for ref in parsed.get(index, TolerantHTMLParser()).refs:
            target = local_target(directory, ref)
            if target is not None:
                index_targets.add(target)
        for page in pages:
            if page == index or page.name == "baseline.html":
                continue
            if page.resolve() not in index_targets:
                report["errors"].append(
                    f"{directory.relative_to(root)}/index.html: does not link {page.name}"
                )

    # Root index: mockups/README.md is the short catalogue of rounds.
    if not (root / "README.md").exists():
        report["errors"].append("missing root README.md")

    # Round README presence for new rounds; legacy rounds only warn in a whole-tree survey.
    if round_dir is not None:
        if not (round_dir / "README.md").exists():
            report["errors"].append(f"{round_dir.relative_to(root)}: missing round README.md")
    else:
        for directory in sorted({p.parent for p in html_files}):
            if ROUND_NAME.match(directory.name) and not (directory / "README.md").exists():
                report["warnings"].append(
                    f"{directory.relative_to(root)}: no README.md (legacy round)"
                )

    # Unreferenced files inside the checked round (assets/pages not linked from HTML/MD/CSS).
    if round_dir is not None:
        allowed = {"README.md", "index.html", "baseline.html"}
        for path in collect_files(round_dir):
            if path.name in allowed or path.suffix.lower() == ".md":
                continue
            if path.resolve() not in referenced:
                report["warnings"].append(
                    f"{path.relative_to(root)}: not referenced by any page or README"
                )

    # Duplicate asset hashes in scope.
    by_hash: dict[str, list[Path]] = defaultdict(list)
    for path in collect_files(scope):
        if path.suffix.lower() not in ASSET_EXTS:
            continue
        by_hash[file_hash(path)].append(path)
    for digest, paths in sorted(by_hash.items()):
        if len(paths) > 1:
            report["duplicates"].append(
                {
                    "hash": digest[:12],
                    "size": paths[0].stat().st_size,
                    "paths": [str(p.relative_to(root)) for p in paths],
                }
            )

    # Size report covers the whole root; a round's own size is useful too.
    root_files = collect_files(root)
    total = sum(p.stat().st_size for p in root_files)
    scope_files = collect_files(scope)
    scope_total = sum(p.stat().st_size for p in scope_files)
    by_ext: Counter[str] = Counter()
    for path in root_files:
        by_ext[path.suffix.lower() or "(none)"] += path.stat().st_size
    report["size"] = {
        "root_bytes": total,
        "root_files": len(root_files),
        "scope_bytes": scope_total,
        "scope_files": len(scope_files),
        "by_ext": dict(by_ext.most_common(10)),
    }
    if total > budget_mb * 1024 * 1024:
        report["warnings"].append(
            f"root size {human_bytes(total)} exceeds the {budget_mb:.0f} MB soft budget"
        )
    if report["duplicates"]:
        report["warnings"].append(
            f"{len(report['duplicates'])} duplicate asset group(s) found in scope"
        )
    return report


def print_human(report: dict, budget_mb: float) -> None:
    print(f"Scope: {report['scope']}")
    print(f"Pages: {report['pages']}  Local links checked: {report['links']}")
    size = report["size"]
    print(
        "Size: scope {scope} in {scope_files} files; root {root} in {root_files} files (budget {budget:.0f} MB)".format(
            scope=human_bytes(size.get("scope_bytes", 0)),
            scope_files=size.get("scope_files", 0),
            root=human_bytes(size.get("root_bytes", 0)),
            root_files=size.get("root_files", 0),
            budget=budget_mb,
        )
    )
    if report["duplicates"]:
        print(f"Duplicate assets: {len(report['duplicates'])} group(s)")
        for group in report["duplicates"]:
            print(f"  {group['hash']} {human_bytes(group['size'])}: {', '.join(group['paths'])}")
    if report.get("baseline"):
        print(f"Baseline: {report['baseline']['ignored']} finding(s) ignored from {report['baseline']['file']}")
    if report["errors"]:
        print(f"Errors ({len(report['errors'])}):")
        for item in report["errors"]:
            print(f"  ERROR {item}")
    if report["warnings"]:
        print(f"Warnings ({len(report['warnings'])}):")
        for item in report["warnings"]:
            print(f"  WARN  {item}")
    if not report["errors"] and not report["warnings"]:
        print("OK - no static mockup issues found.")
    elif not report["errors"]:
        print("OK - no errors; review the warnings above.")


def apply_baseline(report: dict, baseline: Path, root: Path) -> None:
    """Drop the findings that belong to rounds listed in the baseline file."""
    entries = []
    for line in baseline.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            entries.append(line.removeprefix("mockups/").rstrip("/"))
    if not entries:
        return

    def ignored(item: str) -> bool:
        return any(item == e or item.startswith(e + "/") or item.startswith(e + ":") for e in entries)

    before = len(report["errors"]) + len(report["warnings"])
    report["errors"] = [e for e in report["errors"] if not ignored(e)]
    report["warnings"] = [w for w in report["warnings"] if not ignored(w)]
    dropped = before - len(report["errors"]) - len(report["warnings"])
    if dropped:
        try:
            shown = str(baseline.relative_to(root))
        except ValueError:
            shown = str(baseline)
        report["baseline"] = {"file": shown, "ignored": dropped}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", type=Path, help="mockups root directory")
    parser.add_argument("--round", dest="round_dir", type=Path, help="one dated round to check strictly")
    parser.add_argument("--budget-mb", type=float, default=50.0, help="soft size budget for the root (default 50)")
    parser.add_argument(
        "--baseline",
        type=Path,
        default=None,
        help="round paths to leave out of the report (default: <root>/.check-baseline when present)",
    )
    parser.add_argument("--json", action="store_true", help="print JSON report")
    args = parser.parse_args()

    root = args.root.resolve()
    round_dir = args.round_dir.resolve() if args.round_dir else None
    if not root.exists():
        print(f"error: mockups root not found: {root}", file=sys.stderr)
        return 2
    baseline = args.baseline
    if baseline is None:
        candidate = root / ".check-baseline"
        baseline = candidate if candidate.exists() else None
    if baseline is not None:
        baseline = baseline.resolve()
        if not baseline.exists():
            print(f"error: baseline not found: {baseline}", file=sys.stderr)
            return 2
    if round_dir is not None and not round_dir.exists():
        print(f"error: round directory not found: {round_dir}", file=sys.stderr)
        return 2
    if round_dir is not None:
        try:
            round_dir.relative_to(root)
        except ValueError:
            print(f"error: round {round_dir} is not inside root {root}", file=sys.stderr)
            return 2

    report = check_tree(root, round_dir, args.budget_mb)
    if baseline is not None:
        apply_baseline(report, baseline, root)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_human(report, args.budget_mb)
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
