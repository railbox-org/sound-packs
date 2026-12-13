import io
import re
import shutil
import sys
import tempfile
import unittest
import zipfile
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from pydub import AudioSegment

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from build_packs import create_archive, validate_wav
from changed_packs import affected_packs
from cv_definitions import max_brightness
from generate_html import ICON_URL, generate_pages
from generate_txt import generate
from packs import PACKS, LocoType, function_lines, generated_files, get_pack, select_packs
from wave_convert import convert_pack


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def prepare(self, packs):
        if not (self.root / "_icons").exists():
            shutil.copytree(Path(__file__).resolve().parents[2] / "_icons",
                            self.root / "_icons")
        for pack in packs:
            pack.raw(self.root).mkdir(parents=True, exist_ok=True)
            if pack.mapping:
                mapping = self.root / "_mappings" / pack.mapping
                mapping.parent.mkdir(exist_ok=True)
                mapping.write_text("O1:F0>\n", encoding="utf-8")
        generate(self.root, packs)

    def audio(self, path, rate=32000, otype="wav"):
        AudioSegment.silent(duration=100, frame_rate=rate).export(
            path, format=otype,
            **({"codec": "adpcm_ima_wav"} if otype == "wav" else {}),
        ).close()

    def test_max_brightness_translates_named_outputs_to_cvs(self):
        self.assertEqual(
            max_brightness(F0_F=0, F0_R=255, AUX1=1, AUX2=2, AUX3=3, AUX4=4,
                           AUX5=5, AUX6=6, AUX7=7, DATA=8, CLK=9),
            ["cv119=0", "cv120=255", "cv121=1", "cv122=2", "cv123=3", "cv124=4",
             "cv125=5", "cv219=6", "cv220=7", "cv221=8", "cv222=9"],
        )
        self.assertEqual(max_brightness(AUX7=10), ["cv220=10"])

    def test_max_brightness_rejects_unknown_outputs_and_invalid_values(self):
        with self.assertRaisesRegex(ValueError, "Unknown brightness output: AUX8"):
            max_brightness(AUX8=10)
        for value in (-1, 256, True):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "integer from 0 to 255"):
                    max_brightness(F0_F=value)

    def test_variant_archives_contain_only_selected_configuration(self):
        packs = list(PACKS)
        self.prepare(packs)
        for source in {pack.source for pack in packs}:
            folder = self.root / source / "32kHz"
            folder.mkdir()
            self.audio(folder / "F1_LOOP_L3200.wav")
        for pack in packs:
            with self.subTest(pack=pack.key):
                archive = create_archive(pack, self.root, 32000, self.root / "dist")
                with zipfile.ZipFile(archive) as bundle:
                    names = bundle.namelist()
                    self.assertTrue(all("/" not in name for name in names))
                    self.assertFalse(any(name.endswith((".html", ".svg")) for name in names))
                    self.assertEqual(len([n for n in names if n.startswith("functions")]), 1)
                    self.assertEqual(bundle.read("functions.txt"),
                                     (pack.raw(self.root) / pack.functions).read_bytes())
                    self.assertEqual(bundle.read("logic.txt"),
                                     (pack.raw(self.root) / pack.logic).read_bytes())
                    self.assertEqual("map.txt" in names, pack.mapping is not None)
                    self.assertEqual("cv.txt" in names, pack.has_cv)
                    self.assertEqual(archive.name, f"{pack.key}_32kHz.zip")
                    if pack.key == "SM42_PIKO":
                        self.assertEqual(bundle.read("cv.txt"),
                                         (pack.raw(self.root) / "cv.txt").read_bytes())
                        self.assertNotEqual(bundle.read("cv.txt"),
                                            (pack.raw(self.root) / "cv_piko.txt").read_bytes())
                        self.assertNotIn("cv_piko.txt", names)
                    if pack.option == "ROCO":
                        self.assertNotIn(b"F27", bundle.read("logic.txt"))
                        self.assertNotIn(b"F27:", bundle.read("functions.txt"))

    def test_wrong_rate_rejects_archive_without_overwriting_previous_zip(self):
        pack = get_pack("EP08")
        self.prepare([pack])
        folder = self.root / "EP08" / "16kHz"
        folder.mkdir()
        self.audio(folder / "F1.wav", rate=32000)
        output = self.root / "dist"
        output.mkdir()
        previous = output / "EP08_16kHz.zip"
        previous.write_bytes(b"previous release")
        with self.assertRaisesRegex(ValueError, "16000"):
            create_archive(pack, self.root, 16000, output)
        self.assertEqual(previous.read_bytes(), b"previous release")

    def test_generation_is_idempotent_and_does_not_walk_unregistered_folders(self):
        packs = select_packs(["EN57", "EP09"])
        self.prepare(packs)
        unrelated = self.root / "_scripts" / "nested"
        unrelated.mkdir(parents=True)
        before = {p: p.read_bytes() for p in self.root.rglob("*.txt")}
        generate(self.root, packs)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*.txt")})
        self.assertEqual(list(unrelated.iterdir()), [])
        self.assertNotEqual(
            (self.root / "EN57_PIKO" / "_RAW" / "functions_EN57.txt").read_bytes(),
            (self.root / "EN57_PIKO" / "_RAW" / "functions_EN57_robo.txt").read_bytes(),
        )

    def test_filename_overrides_are_used_for_generation_and_packaging(self):
        pack = replace(get_pack("SM42", "KIT"), logic="custom_logic.txt",
                       cv="custom_cv.txt", functions="custom_functions.txt")
        self.prepare([pack])
        folder = self.root / pack.source / "32kHz"
        folder.mkdir()
        self.audio(folder / "F1.wav")
        archive = create_archive(pack, self.root, 32000, self.root / "dist")
        with zipfile.ZipFile(archive) as bundle:
            for source, target in (
                (pack.logic, "logic.txt"), (pack.cv, "cv.txt"),
                (pack.functions, "functions.txt"),
            ):
                self.assertEqual(bundle.read(target), (pack.raw(self.root) / source).read_bytes())

    def test_function_html_reads_txt_and_maps_icons_with_escaped_labels(self):
        pack = get_pack("SM42", "PIKO")
        self.prepare([pack])
        functions = pack.raw(self.root) / pack.functions
        functions.write_text(
            '3:A & <B>\nF2:16M:Horn <loud>: "test" & more\nF11:30:Couple\n'
            "F23:101:Mute\nF30:124:Oil\nF31:0:Unknown\n",
            encoding="utf-8",
        )
        for state, icons in (
            ("_on", ("func_horn_on.svg", "func_hook_set_on.svg", "func_mute_on.svg",
                     "func_oil_on.svg", "func_unknown_on.svg")),
            ("_off", ("func_horn_off.svg", "func_hook_off.svg", "func_mute_off.svg",
                      "func_oil_off.svg", "func_unknown_off.svg")),
        ):
            with self.subTest(state=state), patch("generate_html.ICON_STATE", state):
                generate_pages(self.root, [pack])
                page = functions.with_suffix(".html").read_text(encoding="utf-8")
                self.assertIn("<h1>A &amp; &lt;B&gt;</h1>", page)
                self.assertIn("Horn &lt;loud&gt;: &quot;test&quot; &amp; more", page)
                self.assertIn('title="Funkcja chwilowa">(M)</span>', page)
                for name in icons:
                    self.assertIn(f'src="{ICON_URL}/{name}"', page)
                self.assertEqual(page.count('<th scope="row">'), 5)

    def test_function_html_local_links_preserve_separate_profiles(self):
        packs = select_packs(["SM42", "EN57"])
        self.prepare(packs)
        before = {path: path.read_bytes() for path in self.root.rglob("*.txt")}
        generate(self.root, packs, local_icons=True)
        pages = {path: path.read_bytes() for path in self.root.rglob("*.html")}
        self.assertEqual(len(pages), 4)
        for path, content in pages.items():
            with self.subTest(page=path.name):
                page = content.decode("utf-8")
                self.assertNotIn("raw.githubusercontent.com", page)
                for src in re.findall(r'<img src="([^"]+)"', page):
                    self.assertTrue(src.startswith("../../_icons/"), src)
                    self.assertTrue(src.endswith(("_on.svg", "_off.svg")), src)
                    self.assertTrue((path.parent / src).is_file(), src)
        raw = get_pack("SM42", "KIT").raw(self.root)
        self.assertIn("Swiatla pulpitu", (raw / "functions_SM42_kit.html").read_text(encoding="utf-8"))
        self.assertNotIn("Swiatla pulpitu", (raw / "functions_SM42.html").read_text(encoding="utf-8"))
        generate(self.root, packs, local_icons=True)
        self.assertEqual(before, {path: path.read_bytes() for path in self.root.rglob("*.txt")})
        self.assertEqual(pages, {path: path.read_bytes() for path in self.root.rglob("*.html")})

    def test_invalid_function_profiles_preserve_previous_html(self):
        pack = get_pack("EP08")
        self.prepare([pack])
        functions = pack.raw(self.root) / pack.functions
        previous = functions.with_suffix(".html").read_bytes()
        for content, error, message in (
            ("Invalid header\nF0:3:Lights\n", ValueError, "Expected locomotive type"),
            ("2:EP08\nF0:3\n", ValueError, "Invalid function entry"),
            ("2:EP08\nF0:125:Unknown\n", ValueError, "Unknown PIKO function type 125"),
            ("2:EP08\nF0:3:Lights\nF0:4:Cab\n", ValueError, "Duplicate function F0"),
        ):
            with self.subTest(content=content):
                functions.write_text(content, encoding="utf-8")
                with self.assertRaisesRegex(error, message):
                    generate_pages(self.root, [pack])
                self.assertEqual(functions.with_suffix(".html").read_bytes(), previous)
        functions.write_text("2:EP08\nF0:3:Lights\n", encoding="utf-8")
        for state in ("_on", "_off"):
            (self.root / "_icons" / f"func_main_light{state}.svg").unlink()
        with self.assertRaisesRegex(FileNotFoundError, "Missing function icon"):
            generate_pages(self.root, [pack])
        self.assertEqual(functions.with_suffix(".html").read_bytes(), previous)

    def test_function_header_and_shared_defaults_follow_catalogue_metadata(self):
        base = get_pack("M62")
        for loco_type, header, function in (
            (LocoType.Electric, "2:Example", "F19:44:Sprężarka mała"),
            (LocoType.Diesel, "3:Example", "F19:67:Pompa oleju"),
            (LocoType.Steam, "1:Example", "F19:20:Węgel"),
        ):
            with self.subTest(loco_type=loco_type):
                pack = replace(base, name="Example", display_name="", loco_type=loco_type)
                lines = function_lines(pack)
                self.assertEqual(lines[0], header)
                self.assertIn(function, lines)
                named = replace(pack, display_name="Custom_name")
                self.assertEqual(function_lines(named)[0], f"{loco_type.value}:Custom_name")

    def test_option_definitions_extend_base_without_changing_siblings(self):
        sm42 = get_pack("SM42", "PIKO")
        base = generated_files(sm42)
        kit = function_lines(get_pack("SM42", "KIT"))
        self.assertIn("F7:64:Światła tylne", kit)
        self.assertIn("F24:61:Swiatla pulpitu", kit)
        self.assertNotIn("F7:64:Światła tylne", function_lines(sm42))
        self.assertEqual(generated_files(sm42), base)
        for pack in select_packs(["SM42"]):
            with self.subTest(pack=pack.key):
                lines = function_lines(pack)
                self.assertEqual(lines.count("F16:8M:Zapowiedź 2"), 1)
                self.assertEqual(lines.count("F26:18:Drzwi wagonu 2"), 1)

        ep09 = get_pack("EP09", "PIKO")
        base = function_lines(ep09)
        sm = function_lines(get_pack("EP09", "SM"))
        self.assertIn("F20:4:Podświetlenie pulpitu", sm)
        self.assertIn("F29:6:Styczniki", sm)
        self.assertFalse(any(line.startswith("F20:") for line in base))
        self.assertFalse(any(line.startswith("F29:") for line in base))
        sm_pack = get_pack("EP09", "SM")
        self.assertNotIn("F20_BLOCKDRV", generated_files(ep09)[ep09.logic])
        self.assertIn("F20_BLOCKDRV", generated_files(sm_pack)[sm_pack.logic])
        self.assertEqual(function_lines(ep09), base)

    def test_enabled_cv_requires_settings_in_the_pack_definition(self):
        pack = replace(get_pack("EP08"), has_cv=True)
        with self.assertRaisesRegex(ValueError, "No CV settings defined for EP08"):
            generated_files(pack)

    def test_et22_logic_adds_estop_and_preserves_existing_rules(self):
        pack = get_pack("ET22")
        self.prepare([pack])
        self.assertCountEqual(
            (pack.raw(self.root) / pack.logic).read_text(encoding="utf-8").splitlines(),
            [
                "F2_L1500_ESTOP_D200", "F5_DIM_F0_V100", "F6_BLOCK_F12",
                "F6_BLOCK_F0", "F6_BLOCK_F7", "F6_BLOCK_F27", "F27_BLOCK_F0",
                "F9_BLOCKDRV", "F10_BLOCKDRV", "F11_BLOCKDRV", "F14_BLOCKDRV",
                "F20_BLOCKDRV", "F15_BLOCKDRV", "F25_BLOCKDRV",
                "F17_L4000_DCL_V300", "F62_FAN_S35_E30", "F63_SPD_S30_E100",
            ],
        )

    def test_tp1_keeps_announcements_without_adding_coach_doors(self):
        lines = function_lines(get_pack("Tp1"))
        self.assertIn("F15:8M:Zapowiedź 1", lines)
        self.assertIn("F16:8M:Zapowiedź 2", lines)
        self.assertFalse(any(line.startswith(("F25:", "F26:")) for line in lines))
        electric = function_lines(get_pack("EU07", "PIKO"))
        self.assertIn("F25:18:Drzwi wagonu 1", electric)
        self.assertIn("F26:18:Drzwi wagonu 2", electric)

    def test_robo_function_remapping_does_not_change_piko_functions(self):
        robo = function_lines(get_pack("EN57", "ROBO"))
        self.assertIn("F9:4:Wył. oświetlenia kabiny", robo)
        self.assertIn("F6:14:Przyciemnienie świateł", robo)
        self.assertIn("F7:9:Tryb manewrowy", robo)
        self.assertIn("F8:50:Sygnał Pc2", robo)
        self.assertIn("F20:8M:Info ->", robo)
        self.assertIn("F21:8M:Info <-", robo)
        self.assertFalse(any(line.startswith(("F3:", "F10:")) for line in robo))
        piko = function_lines(get_pack("EN57", "PIKO"))
        self.assertIn("F7:9:Tryb manewrowy", piko)
        self.assertIn("F8:50:Sygnał Pc2", piko)
        self.assertIn("F16:8M:Zapowiedź 2", piko)
        mapping = Path(__file__).resolve().parents[2] / "_mappings" / "map_en57_robo.txt"
        self.assertIn("O9:F6", mapping.read_text(encoding="utf-8").splitlines())
        self.assertIn("O8:F9", mapping.read_text(encoding="utf-8").splitlines())

    def test_conversion_scales_inclusive_loop_points_and_removes_stale_outputs(self):
        pack = self.root / "Sample"
        raw = pack / "_RAW"
        raw.mkdir(parents=True)
        self.audio(raw / "F2_FULL_B32_C63_ŚWIATŁO.ogg", otype="ogg")
        (raw / "logic.txt").write_text("source config", encoding="utf-8")
        target = pack / "16kHz"
        target.mkdir()
        (target / "logic.txt").write_text("stale config", encoding="utf-8")
        (target / "old.wav").write_bytes(b"stale audio")
        with io.TextIOWrapper(io.BytesIO(), encoding="ascii") as console:
            with patch("sys.stdout", console):
                convert_pack(pack, (16000,))
        self.assertEqual([p.name for p in target.iterdir()], ["F2_FULL_B16_C31_ŚWIATŁO.wav"])
        validate_wav(target / "F2_FULL_B16_C31_ŚWIATŁO.wav", 16000)
        self.assertEqual((raw / "logic.txt").read_text(encoding="utf-8"), "source config")

    def test_loop_duration_uses_resampled_pcm_length(self):
        pack = self.root / "Sample"
        raw = pack / "_RAW"
        raw.mkdir(parents=True)
        source = raw / "F1_LOOP_T999_L999.ogg"
        self.audio(source, otype="ogg")
        pcm = AudioSegment.from_ogg(source).set_channels(1).set_sample_width(2).set_frame_rate(16000)
        frames = len(pcm.raw_data) // pcm.frame_width
        convert_pack(pack, (16000,))
        output = pack / "16kHz" / f"F1_LOOP_L{frames}.wav"
        self.assertTrue(output.is_file())
        validate_wav(output, 16000)

    def test_failed_conversion_keeps_previous_outputs(self):
        pack = self.root / "Sample"
        raw = pack / "_RAW"
        raw.mkdir(parents=True)
        (raw / "bad.ogg").write_bytes(b"broken")
        target = pack / "16kHz"
        target.mkdir()
        previous = target / "previous.wav"
        previous.write_bytes(b"previous audio")
        with patch("wave_convert.AudioSegment.from_ogg", side_effect=RuntimeError("decode failed")):
            with self.assertRaisesRegex(RuntimeError, "decode failed"):
                convert_pack(pack, (16000,))
        self.assertEqual(previous.read_bytes(), b"previous audio")

    def test_missing_mapping_fails_before_packaging(self):
        pack = get_pack("SM42", "KIT")
        self.prepare([pack])
        folder = self.root / "SM42" / "32kHz"
        folder.mkdir()
        self.audio(folder / "F1.wav")
        (self.root / "_mappings" / pack.mapping).unlink()
        with self.assertRaises(FileNotFoundError):
            create_archive(pack, self.root, 32000, self.root / "dist")
        self.assertFalse((self.root / "dist").exists())

    def test_change_detection_covers_options_shared_files_and_multiple_packs(self):
        self.assertEqual(affected_packs(["EN57_PIKO/_RAW/F1.ogg"]), ["EN57"])
        self.assertEqual(affected_packs(["_mappings/map_sm42_kit.txt"]), ["SM42"])
        self.assertEqual(
            affected_packs([
                "_mappings/map_br232_ludmila.txt", "_mappings/map_ep09_piko.txt",
                "_mappings/map_eu07_sm.txt", "_mappings/map_m62.txt",
                "_mappings/map_vectron_piko.txt", "_mappings/map_vectron_roco.txt",
            ]),
            ["BR232_Ludmila", "EP09", "EU07", "M62", "Vectron"],
        )
        self.assertEqual(affected_packs(["EP09/_RAW/removed.ogg", "EU07/_RAW/new.ogg"]),
                         ["EP09", "EU07"])
        self.assertEqual(affected_packs(["_scripts/generate_txt.py"]),
                         sorted({pack.name for pack in PACKS}))
        self.assertEqual(affected_packs(["MAKIETA/16kHz/file.wav", "README.md"]), [])
        with self.assertRaisesRegex(ValueError, "Unknown"):
            select_packs(["typo"])


if __name__ == "__main__":
    unittest.main()
