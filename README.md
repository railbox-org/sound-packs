# RailBOX sound packs

Sound packs for RailBOX locomotive sound decoders, available as ready-to-upload ZIP
archives at **16 kHz** and **32 kHz**. Function descriptions are currently in Polish.

## Downloads

Download archives from the [sound-packs release](https://github.com/railbox-org/sound-packs/releases/tag/sound-packs).
Choose the pack, model option and sample rate appropriate for your decoder and locomotive.

Archive names follow these conventions:

- With an option: `<Pack>_<Option>_<Frequency>.zip`, for example `EU07_PIKO_32kHz.zip`.
- Without an option: `<Pack>_<Frequency>.zip`, for example `EP08_16kHz.zip`.

Download URLs remain stable as packs are updated, for example:

`https://github.com/railbox-org/sound-packs/releases/download/sound-packs/EU07_PIKO_32kHz.zip`

Each ZIP contains files directly at its root:

- Mono IMA ADPCM WAV sound files at the selected sample rate.
- `logic.txt` and `functions.txt`.
- `cv.txt` and `map.txt` when applicable to the selected option.

Extract the archive and upload all extracted files to one decoder sound-pack slot.
Do not mix configuration files from different options.

## Available packs

Every listed option is available at both sample rates.

| Pack | Options |
| --- | --- |
| EU07, EP09 | PIKO, SM |
| SM42, ES64U2 | PIKO, KIT |
| EN57 | PIKO, ROBO |
| Vectron | PIKO, ROCO |
| BR232_Ludmila, EP08, ET22, M62, SM31, SU45, Tp1 | No option suffix |

### EN57 ROBO lighting and information functions

| Function | Output | MTC21 pin | Purpose |
| --- | --- | --- | --- |
| F0 | F0_F / F0_R | 8 / 7 | Directional three front white / two rear red lights |
| F3 | AUX6 | 3 | Disable directional cab lighting |
| F4 | AUX4 | 4 | Passenger-compartment lighting |
| F5 | AUX3 | 13 | Destination boards at both ends |
| F6 | AUX7 | 2 | Dim white headlights |
| F7 | AUX1 | 15 | Directional shunting lights |
| F8 | AUX2 | 14 | Directional opposite-track lights (Pc2) |

ROBO shares the PIKO sound source and function numbering, except for its lighting:
F3 and F6 have the meanings above, and F9/F10 are unavailable because the board
cannot disable the cab lights independently. F7/F8 require F0; F7 takes priority
over F8. F6 also dims the rear white shunting light while F7 is active. F3 disables
the direction-dependent cab light with F0 on; with F0 off, the last cab-light state
is retained. These behaviors are provided by the ROBO lighting board.

## Generate ZIP archives locally

Requirements:

- Python 3.12.
- FFmpeg available on `PATH`.
- The repository's audio sources.

Install the Python dependencies from the repository root:

```powershell
python -m pip install -r _scripts\requirements.txt
```

Generate all packs:

```powershell
python _scripts\build_packs.py
```

Generate selected packs or a single option:

```powershell
python _scripts\build_packs.py --pack EU07 --pack EP09
python _scripts\build_packs.py --pack SM42_KIT --output dist
```

The generator creates the selected configuration files, converts audio from each pack's
`_RAW` folder to mono IMA ADPCM WAV, and writes ZIP archives to `dist/` by default.
Both sample rates are generated. Selecting a pack name builds all its options;
selecting a full option name builds only that option. Audio sources are not modified.

## Function-list HTML pages

Configuration generation and pack builds also create an HTML page beside each selected
functions TXT file, for example `SM42/_RAW/functions_SM42.html` and
`SM42/_RAW/functions_SM42_kit.html`. Each page lists the function number, icon (on-state
by default) and Polish description; `M` marks a momentary function. HTML pages and icons are not
included in decoder ZIP archives.

Generate configuration and pages without converting audio:

```powershell
python _scripts\generate_txt.py
python _scripts\generate_txt.py --pack SM42 --local-icons
```

To regenerate only the pages from existing functions TXT files:

```powershell
python _scripts\generate_html.py --pack SM42
python _scripts\generate_html.py --pack SM42 --local-icons
```

By default, images use absolute URLs under
`https://raw.githubusercontent.com/railbox-org/sound-packs/main/_icons/`.

Use `--local-icons` to open a generated page directly in a browser for offline review.
This uses relative links to the repository's `_icons/` folder. Omit the option and
regenerate before using the page on Wix.

## Automatic ZIP generation

GitHub Actions generates archives when pack sources, mappings or generation scripts
change on `master`. The workflow can also be started manually.
Updated ZIPs are published to the same [sound-packs release](https://github.com/railbox-org/sound-packs/releases/tag/sound-packs),
preserving their download URLs.
