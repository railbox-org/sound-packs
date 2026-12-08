"""Build production audio folders and, optionally, user ZIP archives."""

import argparse
import struct
import zipfile
from pathlib import Path

from generate_txt import generate
from packs import ROOT, RATES, Pack, select_packs
from wave_convert import convert_pack


def validate_wav(path: Path, rate: int) -> None:
    with path.open("rb") as stream:
        header = stream.read(12)
        if header[:4] != b"RIFF" or header[8:] != b"WAVE":
            raise ValueError(f"Not a RIFF WAV: {path}")
        while chunk := stream.read(8):
            if len(chunk) != 8:
                raise ValueError(f"Truncated WAV chunk: {path}")
            kind, size = struct.unpack("<4sI", chunk)
            if kind == b"fmt ":
                data = stream.read(16)
                if len(data) != 16:
                    raise ValueError(f"Truncated WAV format: {path}")
                codec, channels, sample_rate = struct.unpack("<HHI", data[:8])
                if (codec, channels, sample_rate) != (0x11, 1, rate):
                    raise ValueError(f"Expected mono IMA ADPCM at {rate} Hz: {path}")
                return
            stream.seek(size + size % 2, 1)
    raise ValueError(f"Missing WAV format: {path}")


def create_archive(pack: Pack, root: Path, rate: int, output: Path) -> Path:
    entries = pack.decoder_files(root, rate)
    for path, _ in entries:
        if path.suffix.lower() == ".wav":
            validate_wav(path, rate)
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f"{pack.key}_{rate // 1000}kHz.zip"
    temporary = archive.with_suffix(".zip.tmp")
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
            for path, name in entries:
                bundle.write(path, name)
        temporary.replace(archive)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Built {archive.name}")
    return archive


def build(root: Path, packs: list[Pack], output: Path | None) -> list[Path]:
    generate(root, packs)
    for source in sorted({pack.source for pack in packs}):
        convert_pack(root / source, RATES)
    archives = []
    if output is not None:
        for pack in packs:
            for rate in RATES:
                archives.append(create_archive(pack, root, rate, output))
    return archives


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--pack", action="append", help="Pack, source folder or pack_option; repeatable")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--internal", action="store_true", help="Only generate raw TXT and audio folders")
    args = parser.parse_args()
    build(args.root.resolve(), select_packs(args.pack),
          None if args.internal else args.output.resolve())


if __name__ == "__main__":
    main()
