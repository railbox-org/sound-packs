"""Generate Polish decoder configuration and function-list HTML in _RAW folders."""

import argparse
from pathlib import Path

from generate_html import generate_pages
from packs import ROOT, Pack, generated_files, select_packs


def generate(root: Path, packs: list[Pack], *, local_icons: bool = False) -> None:
    outputs: dict[Path, list[str]] = {}
    for pack in packs:
        raw = pack.raw(root)
        if not raw.is_dir():
            raise FileNotFoundError(f"Missing raw source folder: {raw}")
        for name, lines in generated_files(pack).items():
            path = raw / name
            if path in outputs and outputs[path] != lines:
                raise ValueError(f"Conflicting generated profiles: {path}")
            outputs[path] = lines
    for path, lines in outputs.items():
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Generated {path.relative_to(root)}")
    generate_pages(root, packs, local_icons=local_icons)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", type=Path, default=ROOT)
    parser.add_argument("--pack", action="append", help="Pack, source folder or pack_option; repeatable")
    parser.add_argument("--local-icons", action="store_true", help="Use relative icon links for local review")
    args = parser.parse_args()
    generate(args.path.resolve(), select_packs(args.pack), local_icons=args.local_icons)


if __name__ == "__main__":
    main()
