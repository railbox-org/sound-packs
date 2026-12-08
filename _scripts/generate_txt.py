"""Generate Polish decoder configuration in registered packs' _RAW folders."""

import argparse
from pathlib import Path

from packs import ROOT, Pack, generated_files, select_packs


def generate(root: Path, packs: list[Pack]) -> None:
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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", type=Path, default=ROOT)
    parser.add_argument("--pack", action="append", help="Pack, source folder or pack_option; repeatable")
    args = parser.parse_args()
    generate(args.path.resolve(), select_packs(args.pack))


if __name__ == "__main__":
    main()
