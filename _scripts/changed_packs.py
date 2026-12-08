"""Resolve changed sources/shared files to logical release-pack names."""

import argparse
import json
import subprocess
from pathlib import Path

from packs import ROOT, PACKS


def affected_packs(paths: list[str]) -> list[str]:
    affected: set[str] = set()
    for path in paths:
        parts = path.replace("\\", "/").split("/")
        if parts[0] == "_scripts" or path.startswith(".github/workflows/"):
            return sorted({pack.name for pack in PACKS})
        for pack in PACKS:
            if parts[0] == pack.source:
                affected.add(pack.name)
            if parts[0] == "_mappings" and len(parts) == 2 and parts[1] == pack.mapping:
                affected.add(pack.name)
    return sorted(affected)


def changed_packs(root: Path, base: str, head: str = "HEAD") -> list[str]:
    if not base or base == "0" * 40:
        return sorted({pack.name for pack in PACKS})
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", base, head], cwd=root, check=True,
    )
    result = subprocess.run(
        ["git", "diff", "--name-only", "--no-renames", "-z", base, head],
        cwd=root, check=True, capture_output=True,
    )
    paths = result.stdout.decode("utf-8").rstrip("\0").split("\0")
    return affected_packs(paths)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--base", default="")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--output", type=Path, help="GitHub Actions output file")
    args = parser.parse_args()
    names = json.dumps(changed_packs(args.root, args.base, args.head))
    print(names)
    if args.output:
        with args.output.open("a", encoding="utf-8") as output:
            output.write(f"packs={names}\n")


if __name__ == "__main__":
    main()
