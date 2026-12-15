#!/usr/bin/env python3
"""Build the deterministic Extra Meta XPI and its Zotero update manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
RELEASES = "https://github.com/xiaosq2000/zotero-extra-meta/releases"


def collect_plugin_files(source_dir: Path) -> list[Path]:
    files: list[Path] = []
    for name in ("manifest.json", "bootstrap.js"):
        path = source_dir / name
        if path.is_symlink():
            raise ValueError(f"symlink not allowed in plugin source: {name}")
        if not path.is_file():
            raise ValueError(f"missing required plugin file: {name}")
        files.append(path)
    for dirname in ("content", "locale"):
        root = source_dir / dirname
        if root.is_symlink():
            raise ValueError(f"symlink not allowed in plugin source: {dirname}")
        if not root.is_dir():
            continue
        for entry in root.rglob("*"):
            rel_parts = entry.relative_to(source_dir).parts
            if any(part.startswith(".") for part in rel_parts):
                continue
            if entry.is_symlink():
                raise ValueError(
                    f"symlink not allowed in plugin source: {entry.relative_to(source_dir).as_posix()}"
                )
            if entry.is_file():
                files.append(entry)
    return sorted(files)


def build_xpi(out_path: Path) -> None:
    files = collect_plugin_files(ROOT)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(out_path, "w") as package:
        for file_path in files:
            rel = file_path.relative_to(ROOT).as_posix()
            info = ZipInfo(rel, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            package.writestr(info, file_path.read_bytes())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    outputs = parser.add_mutually_exclusive_group()
    outputs.add_argument(
        "output", nargs="?", type=Path, help="build just an XPI at this path"
    )
    outputs.add_argument(
        "--dist", type=Path, default=ROOT / "dist", help="release output directory"
    )
    parser.add_argument("--tag", help="require a matching release tag")
    args = parser.parse_args()

    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    version = manifest["version"]
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        parser.error("expected a stable X.Y.Z manifest version")
    if args.tag is not None and args.tag != f"v{version}":
        parser.error(f"tag {args.tag!r} does not match v{version}")
    package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    if package["version"] != version:
        parser.error("package.json and manifest.json versions differ")

    app = manifest["applications"]["zotero"]
    if app["id"] != "extra-meta@dotfiles.local":
        parser.error("unexpected Zotero plugin ID")
    if app["update_url"] != f"{RELEASES}/latest/download/updates.json":
        parser.error("unexpected Zotero update URL")
    target = {key: app[key] for key in ("strict_min_version", "strict_max_version")}
    if not all(isinstance(v, str) and v for v in target.values()):
        parser.error("missing Zotero compatibility range")

    xpi = args.output or args.dist / f"zotero-extra-meta-{version}.xpi"
    build_xpi(xpi)
    print(xpi)
    if args.output:
        return

    # Only the feed URL floats. Cached manifests must keep pointing at the
    # exact archive whose bytes were hashed, even after a newer release.
    update = {
        "version": version,
        "applications": {"zotero": target},
        "update_link": f"{RELEASES}/download/v{version}/{xpi.name}",
        "update_hash": "sha256:" + hashlib.sha256(xpi.read_bytes()).hexdigest(),
    }
    feed = {"addons": {app["id"]: {"updates": [update]}}}
    path = args.dist / "updates.json"
    path.write_text(json.dumps(feed, indent=2) + "\n", encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
