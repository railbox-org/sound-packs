"""Convert a pack's _RAW OGG sources to audio-only sample-rate folders."""

import argparse
import re
import tempfile
from pathlib import Path

from pydub import AudioSegment


def convert_ogg_files(in_path: Path, out_path: Path, otype: str, rate: int) -> None:
    sources = sorted(in_path.glob("*.ogg"))
    if not sources:
        raise FileNotFoundError(f"No OGG sources in {in_path}")
    names: set[str] = set()
    for source in sources:
        print(f"Converting {source.name!a} to {rate} Hz")
        audio = AudioSegment.from_ogg(source)
        name = source.stem
        if audio.frame_rate != rate:
            def scale_loop_point(match: re.Match[str]) -> str:
                tag, value = match.groups()
                sample = int(value) + (tag == "C")
                sample = (sample * rate + audio.frame_rate // 2) // audio.frame_rate
                if tag == "C":
                    sample = max(1, sample) - 1
                return f"_{tag}{sample}"

            name = re.sub(r"_(B|C)(\d+)", scale_loop_point, name)
        output = audio.set_channels(1).set_sample_width(2).set_frame_rate(rate)
        if otype == "adpcm" and "_LOOP" in name:
            samples = len(output.raw_data) // output.frame_width
            name = re.sub(r"_(?:T|L)\d+(?=_|$)", "", name)
            name = f"{name}_L{samples}"
        name += ".ogg" if otype == "ogg" else ".wav"
        if name in names:
            raise ValueError(f"Duplicate converted filename: {name}")
        names.add(name)
        target = out_path / name
        if otype == "ogg":
            output.export(target, format="ogg").close()
        else:
            codec = "adpcm_ima_wav" if otype == "adpcm" else "pcm_s16le"
            output.export(target, format="wav", codec=codec).close()


def convert_pack(path: Path, rates: tuple[int, ...], otype: str = "adpcm") -> None:
    raw = path / "_RAW"
    if not raw.is_dir():
        raise FileNotFoundError(f"Missing raw source folder: {raw}")
    for rate in rates:
        if rate not in (16000, 32000):
            raise ValueError(f"Unsupported sample rate: {rate}")
        target = path / f"{rate // 1000}kHz"
        if target.is_symlink():
            raise ValueError(f"Converted folder must not be a symlink: {target}")
        existing = list(target.iterdir()) if target.exists() else []
        for entry in existing:
            if not entry.is_file() or entry.suffix.lower() not in (".wav", ".ogg", ".txt"):
                raise ValueError(f"Unexpected entry in generated folder: {entry}")
        with tempfile.TemporaryDirectory(prefix=f".{rate}-", dir=path) as staging:
            stage = Path(staging)
            convert_ogg_files(raw, stage, otype, rate)
            target.mkdir(exist_ok=True)
            # Only replace generated audio/TXT after the entire conversion succeeds.
            for entry in existing:
                entry.unlink()
            for entry in stage.iterdir():
                entry.replace(target / entry.name)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="Pack directory containing _RAW")
    parser.add_argument("--otype", choices=("wav", "ogg", "adpcm"), default="adpcm")
    parser.add_argument("--rate", choices=("32000", "16000", "all"), default="all")
    args = parser.parse_args()
    rates = (16000, 32000) if args.rate == "all" else (int(args.rate),)
    convert_pack(args.path.resolve(), rates, args.otype)


if __name__ == "__main__":
    main()
