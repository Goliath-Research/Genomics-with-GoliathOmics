"""Stage tracked course Markdown files and Mermaid diagrams into _docs_build/ for MkDocs.

Rewrites repo-relative links to non-Markdown artifacts (Python scripts, SQL, notebooks,
directories) to GitHub blob/tree URLs so `mkdocs build --strict` passes with zero broken
links, and generates `diagrams/catalog.md` containing all 44 DomainProgram Mermaid charts.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from urllib.parse import quote, unquote

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "_docs_build"
REPO_URL = "https://github.com/Goliath-Research/Genomics-with-GoliathOmics"

_LINK_RE = re.compile(r"(\[[^\]]*\]\()([^)#]+)(#[^)]*)?(\))")


def _encode_rel(rel_posix: str) -> str:
    return "/".join(quote(part, safe="-._~") for part in rel_posix.split("/"))


def _rewrite_links(text: str, rel_dir: Path) -> str:
    def replace(match: re.Match[str]) -> str:
        prefix, target, anchor, suffix = match.groups()
        anchor = anchor or ""
        if target.startswith(("http://", "https://", "mailto:", "data:")):
            return match.group(0)
        decoded = unquote(target)
        resolved = (ROOT / rel_dir / decoded).resolve()
        try:
            rel_repo = resolved.relative_to(ROOT)
        except ValueError:
            return match.group(0)

        rel_posix = rel_repo.as_posix()
        if rel_posix == "README.md":
            new_target = ("../" * len(rel_dir.parts)) + "index.md"
            return f"{prefix}{new_target}{anchor}{suffix}"
        if rel_posix == "diagrams/README.md":
            if rel_dir == Path("."):
                return f"{prefix}diagrams/index.md{anchor}{suffix}"
            return f"{prefix}{'../' * len(rel_dir.parts)}diagrams/index.md{anchor}{suffix}"
        if resolved.is_file() and resolved.suffix.lower() == ".md":
            return match.group(0)
        if resolved.is_dir():
            return f"{prefix}{REPO_URL}/tree/main/{_encode_rel(rel_posix)}{anchor}{suffix}"
        if resolved.is_file():
            return f"{prefix}{REPO_URL}/blob/main/{_encode_rel(rel_posix)}{anchor}{suffix}"
        return match.group(0)

    return _LINK_RE.sub(replace, text)


def _generate_diagram_catalog() -> None:
    diagrams_dir = ROOT / "diagrams"
    mmd_files = sorted(diagrams_dir.glob("*.mmd"))
    out_dir = OUT / "diagrams"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Overview page from diagrams/README.md
    overview = (diagrams_dir / "README.md").read_text(encoding="utf-8")
    overview += (
        f"\n\n---\n\n**All {len(mmd_files)} rendered flowcharts:** "
        "[Browse the full Mermaid diagram catalog](catalog.md).\n"
    )
    (out_dir / "index.md").write_text(
        _rewrite_links(overview, Path("diagrams")), encoding="utf-8"
    )

    # Rendered catalog embedding every .mmd file directly
    lines = [
        "# All DomainProgram Workflow Diagrams",
        "",
        f"All **{len(mmd_files)}** standalone Mermaid flowcharts generated from "
        "GoliathOmics `workflow_engine/domain/fixtures/*.program.json`.",
        "",
    ]
    for mmd in mmd_files:
        stem = mmd.stem
        body = mmd.read_text(encoding="utf-8").strip()
        lines.append(f"## `{stem}`")
        lines.append("")
        lines.append(f"[Source: `diagrams/{mmd.name}`]({REPO_URL}/blob/main/diagrams/{quote(mmd.name)})")
        lines.append("")
        lines.append("```mermaid")
        lines.append(body)
        lines.append("```")
        lines.append("")

    (out_dir / "catalog.md").write_text("\n".join(lines), encoding="utf-8")


def stage() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)

    for top in ("README.md", "HOSTED_LABS.md"):
        src = ROOT / top
        dest_name = "index.md" if top == "README.md" else top
        content = src.read_text(encoding="utf-8")
        (OUT / dest_name).write_text(_rewrite_links(content, Path(".")), encoding="utf-8")

    # data/README.md
    data_readme = ROOT / "data" / "README.md"
    if data_readme.is_file():
        (OUT / "data").mkdir(parents=True, exist_ok=True)
        (OUT / "data" / "README.md").write_text(
            _rewrite_links(data_readme.read_text(encoding="utf-8"), Path("data")),
            encoding="utf-8",
        )

    # All 12 module Markdown files (including glossary & templates)
    for md in sorted(ROOT.glob("[0-9]* - */*.md")):
        rel = md.relative_to(ROOT)
        dest = OUT / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        content = md.read_text(encoding="utf-8")
        dest.write_text(_rewrite_links(content, rel.parent), encoding="utf-8")

    # Diagrams overview + embedded catalog of all 44 .mmd flowcharts
    _generate_diagram_catalog()

    # Copy shared Goliath stylesheet into staged docs
    css_src = ROOT / "docs_assets" / "stylesheets" / "goliath.css"
    if css_src.is_file():
        css_dest = OUT / "stylesheets" / "goliath.css"
        css_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(css_src, css_dest)

    count = sum(1 for _ in OUT.rglob("*.md"))
    print(f"Staged {count} Markdown pages into {OUT}")


if __name__ == "__main__":
    stage()
