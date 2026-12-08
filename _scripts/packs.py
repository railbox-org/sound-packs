"""Sound packs keyed by name, with shared metadata and per-option overrides.

The key supplies the pack name and default source folder/display label.
Options inherit metadata; *_file keys override the selected raw TXT filenames.
F_PC2 is opt-in through extra_functions, not a locomotive-type default.
"""

from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path
from typing import TypedDict

from cv_definitions import cv_values, lighting_effect, max_brightness


ROOT = Path(__file__).resolve().parent.parent
RATES = (16000, 32000)


class LocoType(IntEnum):
    Steam = 1
    Electric = 2
    Diesel = 3


@dataclass(frozen=True)
class Pack:
    name: str
    option: str
    source: str
    mapping: str | None
    loco_type: LocoType
    display_name: str = ""
    has_cv: bool = True
    logic: str = "logic.txt"
    cv: str = "cv.txt"
    functions: str = ""

    def __post_init__(self) -> None:
        if not self.functions:
            object.__setattr__(self, "functions", f"functions_{self.name}.txt")

    @property
    def key(self) -> str:
        return f"{self.name}_{self.option}" if self.option else self.name

    def raw(self, root: Path = ROOT) -> Path:
        return root / self.source / "_RAW"

    def decoder_files(self, root: Path, rate: int) -> list[tuple[Path, str]]:
        if rate not in RATES:
            raise ValueError(f"Unsupported sample rate: {rate}")
        folder = root / self.source / f"{rate // 1000}kHz"
        audio = sorted(folder.glob("*.wav"))
        if not audio:
            raise FileNotFoundError(f"No converted WAV files in {folder}; convert this pack first")
        unexpected = [path.name for path in folder.iterdir() if path not in audio]
        if unexpected:
            raise ValueError(f"Non-WAV files in {folder}: {', '.join(unexpected)}")
        entries = [(path, path.name) for path in audio]
        entries += [(self.raw(root) / self.logic, "logic.txt"),
                    (self.raw(root) / self.functions, "functions.txt")]
        if self.has_cv:
            entries.append((self.raw(root) / self.cv, "cv.txt"))
        if self.mapping:
            entries.append((root / "_mappings" / self.mapping, "map.txt"))
        for path, _ in entries:
            if not path.is_file():
                raise FileNotFoundError(f"Missing decoder file: {path}")
        return entries


def block_drive(*functions: int) -> list[str]:
    return [f"F{number}_BLOCKDRV" for number in functions]


FIRST_ANNOUNCEMENT_FUNCTIONS = {15, 25}
SECOND_ANNOUNCEMENT_FUNCTIONS = {16, 26}
ANNOUNCEMENT_FUNCTIONS = FIRST_ANNOUNCEMENT_FUNCTIONS | SECOND_ANNOUNCEMENT_FUNCTIONS
F_FAN = 4
F_SHUNT = 6
F_END = 7
F_WHEELS = 12
F_RAILS = 13
F_COMPRESSOR = 17
F_SMALL_AIR = 19
F_OIL_PUMP = 19
F_PANTOGRAPH = 24
F_PC2 = 27

BLOCK_DRIVE = block_drive(9, 10, 11, 14, 20)
BLOCK_DRIVE_SINGLE_ANNOUNCEMENT = BLOCK_DRIVE + block_drive(*sorted(FIRST_ANNOUNCEMENT_FUNCTIONS))
BLOCK_DRIVE_DUAL_ANNOUNCEMENT = BLOCK_DRIVE_SINGLE_ANNOUNCEMENT + block_drive(*sorted(SECOND_ANNOUNCEMENT_FUNCTIONS))

ESTOP = ["F2_L1500_ESTOP_D200"]
WHEELS = [f"F{F_SHUNT}_BLOCK_F{F_WHEELS}"]
COMPRESSOR = [f"F{F_COMPRESSOR}_L4000_DCL_V300"]
OIL_PUMP = [f"F{F_OIL_PUMP}_L4000_ACC_V200"]
F_PC2_BLOCK = [f"F{F_PC2}_BLOCK_F0"]
DIM = ["F5_DIM_F0_V100"]
HALL = [f"I1_TOGETHER_F{F_RAILS}_INMOVE"]
PRESSURE = ["F18_RANDOM_S40_E90_L3000_INMOVE"]

SHUNTING_LIGHT_BLOCKS = [f"F{F_SHUNT}_BLOCK_F0", f"F{F_SHUNT}_BLOCK_F{F_END}"]
SHUNTING_BLOCKS = SHUNTING_LIGHT_BLOCKS + [f"F{F_SHUNT}_BLOCK_F{F_PC2}"]
SHUNTING = SHUNTING_BLOCKS + F_PC2_BLOCK

COMMON = ESTOP + WHEELS + BLOCK_DRIVE + COMPRESSOR
ES_RANDOM = ["F62_RANDOM_S10_E80_L5000_INMOVE"]

FAN_COUPLED_ELECTRIC = (
    [f"F1_TOGETHER_F{F_FAN}"] + WHEELS + SHUNTING
    + BLOCK_DRIVE_DUAL_ANNOUNCEMENT
    + COMPRESSOR
)

SM42_CV = cv_values(
    BACKEMF_PID_INTERVAL=50, BACKEMF_MEASUREMENT_DELAY=3, LOAD_MIN_AT_DRIVE=5,
) + max_brightness(F0_F=10, F0_R=10)

# Values are decoder icon/type (with optional M) and the displayed Polish label.
FUNCTIONS = {
    0: ("3", "F0"),
    1: ("6", "Silnik"),
    2: ("16M", "Trąbka Wysoka"),
    3: ("16M", "Trąbka Niska"),
    F_FAN: ("19", "Wentylator"),
    5: ("14", "Światła długie"),
    F_SHUNT: ("9", "Tryb manewrowy"),
    F_END: ("64", "Światła tylne"),
    8: ("4", "Światła kabiny"),
    9: ("34M", "Gwizdek"),
    10: ("30M", "Sprzęganie"),
    11: ("30M", "Rozsprzęganie"),
    F_WHEELS: ("31", "Stukot kół"),
    F_RAILS: ("23", "Skrzypienie kół"),
    14: ("43", "Hamulec"),
    15: ("8", "Zapowiedź 1"),
    16: ("8", "Zapowiedź 2"),
    F_COMPRESSOR: ("44", "Sprężarka"),
    18: ("28M", "Ciśnienie"),
    F_SMALL_AIR: ("44", "Sprężarka mała"),
    20: ("18", "Drzwi lokomotywy"),
    21: ("57", "Piaskowanie"),
    22: ("43", "Wył. dźwięk hamowania"),
    23: ("101", "Wyciszenie"),
    F_PANTOGRAPH: ("13", "Pantograf"),
    25: ("18", "Drzwi wagonu 1"),
    26: ("18", "Drzwi wagonu 2"),
    F_PC2: ("50", "Sygnał Pc2"),
    28: ("65", "Wi-Fi"),
}
COMMON_FUNCTIONS = {
    0, 1, 2, 3, 5, F_SHUNT, 9, 10, 11, F_WHEELS, F_RAILS, 14, F_COMPRESSOR, 18, 19, 20, 21, 22, 23, 28,
} # Exceptions: 4, 7, 8, 15, 16, 24, 25, 26, 27
LIGHT_FUNCTIONS = {F_END, 8}
TYPE_FUNCTIONS = {
    LocoType.Electric: COMMON_FUNCTIONS | ANNOUNCEMENT_FUNCTIONS | LIGHT_FUNCTIONS | {F_FAN, F_PANTOGRAPH},
    LocoType.Diesel: COMMON_FUNCTIONS | LIGHT_FUNCTIONS,
    LocoType.Steam: COMMON_FUNCTIONS | ANNOUNCEMENT_FUNCTIONS | {24},
}
TYPE_OVERRIDES = {
    LocoType.Electric: {},
    LocoType.Diesel: {F_OIL_PUMP: ("67", "Pompa oleju")},
    LocoType.Steam: {
        2: ("17M", "Gwizdek długi"), 3: ("66M", "Gwizdek krótki"),
        17: ("15", "Dzwon"), 18: ("28M", "Para"), 19: ("20", "Węgel"),
        20: ("37", "Nawadnianie"), 24: ("42", "Nawęglanie"),
    },
}
INTERNAL_LIGHT = {5: ("2", "Światło wewnętrzne")}


class PackDefinition(TypedDict, total=False):
    source: str
    mapping: str | None
    loco_type: LocoType
    display_name: str
    has_cv: bool
    logic_file: str
    cv_file: str
    functions_file: str
    logic: list[str]
    cv: list[str]
    extra_functions: set[int]
    omitted_functions: set[int]
    function_overrides: dict[int, tuple[str, str]]
    options: dict[str, "PackDefinition"]
    extra_files: dict[str, list[str]]


###################################################################################################
# PACK_DEFINITIONS ################################################################################
###################################################################################################
PACK_DEFINITIONS: dict[str, PackDefinition] = {
    "BR232_Ludmila": {
        "loco_type": LocoType.Diesel,
        "display_name": "BR232",
        "mapping": "map_br232_ludmila.txt",
        "has_cv": False,
        "functions_file": "functions_BR232.txt",
        "logic": COMMON + OIL_PUMP + SHUNTING,
        "extra_functions": {F_PC2},
        "function_overrides": INTERNAL_LIGHT,
    },
    "EN57": {
        "loco_type": LocoType.Electric,
        "options": {
            "PIKO": {
                "source": "EN57_PIKO",
                "mapping": "map_en57_piko.txt",
                "logic": [
                    "F2_L1500_ESTOP_D200",
                    "F4_DIM_F0_V100",
                    "F7_BLOCK_F0",
                    f"F7_BLOCK_F{F_WHEELS}",
                    "F7_BLOCK_F7",
                    "F7_BLOCK_F8",
                    "F8_BLOCK_F0",
                    "F11_BLOCKDRV",
                    "F14_RANDOM_S20_E90_L7000_INMOVE",
                    f"F{F_COMPRESSOR}_L4000_DCL_V300",
                    f"F19_L4000_ACC_V200",
                    "F20_BLOCKDRV",
                ],
                "cv": cv_values(SHUNTING_MODE_FUNCTION_NUMBER=7, PINS_CONFIGURATION=1),
                "extra_functions": {29, 30, 31},
                "omitted_functions": {9, 10},
                "function_overrides": {
                    3: ("4", "Światła kabiny"),
                    4: ("2", "Światło wewnętrzne"),
                    5: ("22", "Światła tablicy"),
                    6: ("16M", "Trąbka Niska"),
                    7: ("9", "Tryb manewrowy"),
                    8: ("50", "Sygnał Pc2"),
                    11: ("34M", "Gwizdek"),
                    14: ("7", "Hałas od gum"),
                    19: ("44", "Sprężarka 2"),
                    20: ("8M", "Info ->"),
                    21: ("8M", "Info <-"),
                    25: ("18", "Drzwi wagonu"),
                    26: ("15", "Bzyczek"),
                    29: ("18", "Drzwi kabiny"),
                    30: ("57", "Piaskowanie"),
                    31: ("19", "Wentylator"),
                },
            },
            "ROBO": {
                "source": "EN57_ROBO",
                "mapping": "map_en57_robo.txt",
                "logic": ESTOP + block_drive(9, 27, 14, 13, 18, 20, 29)
                + ["F10_L4000_DCL_V300", "F25_L4000_ACC_V200"],
                "cv": cv_values(MUTE_BRAKING_SOUND=21, MUTE_ALL_SOUNDS_AT_ONCE=19),
                "extra_functions": {27, 29, 30},
                "omitted_functions": {12, 19, 21},
                "function_overrides": {
                    0: ("3", "Światła białe/czerwone"),
                    2: ("16M", "Trąbka Niska"),
                    3: ("2", "Oświetlenie pasażerskie"), 4: ("22", "Oświetlenie tablic kierunkowych"),
                    5: ("50", "Sygnał Pc2"), 6: ("9", "Tryb manewrowy"),
                    7: ("14", "Przyciemnienie świateł"), 8: ("4", "Wył. oświetlenia kabiny"),
                    9: ("18", "Drzwi wagonu"), 10: ("44", "Sprężarka"),
                    11: ("13", "Pantograf"), 13: ("8", "Zapowiedź 1"),
                    14: ("8", "Zapowiedź 2"), 15: ("8M", "Info ->"),
                    16: ("8M", "Info <-"),
                    17: ("16M", "Trąbka Wysoka"), 18: ("15", "Bzyczek"),
                    20: ("34M", "Gwizdek"), 22: ("23", "Skrzypienie kół"),
                    23: ("31", "Stukot kół"), 24: ("19", "Wentylator"),
                    25: ("7", "Hałas od gum"), 26: ("28M", "Ciśnienie"),
                    27: ("30M", "Sprzęganie / rozsprzęganie"),
                    29: ("18", "Drzwi kabiny"), 30: ("57", "Piaskowanie"),
                },
            },
        },
    },
    "EP08": {
        "loco_type": LocoType.Electric,
        "mapping": "map_ep08.txt",
        "has_cv": False,
        "logic": COMMON + OIL_PUMP + SHUNTING + DIM,
        "extra_functions": {F_PC2},
        "omitted_functions": SECOND_ANNOUNCEMENT_FUNCTIONS,
    },
    "EP09": {
        "loco_type": LocoType.Electric,
        "has_cv": False,
        "logic": [line for line in FAN_COUPLED_ELECTRIC if line != "F20_BLOCKDRV"], #Take all from FAN_COUPLED_ELECTRIC without F20_BLOCKDRV
        "extra_functions": {F_PC2},
        "omitted_functions": {20},
        "options": {
            "PIKO": {
                "mapping": "map_ep09_piko.txt",
            },
            "SM": {
                "mapping": "map_ep09_sm.txt",
                "logic_file": "logic_sm.txt",
                "functions_file": "functions_EP09_sm.txt",
                "logic": FAN_COUPLED_ELECTRIC,
                "extra_functions": {20, 29},
                "function_overrides": {
                    20: ("4", "Podświetlenie pulpitu"),
                    29: ("6", "Styczniki"),
                },
            },
        },
    },
    "ES64U2": {
        "loco_type": LocoType.Electric,
        "logic": COMMON + ES_RANDOM + block_drive(*sorted(FIRST_ANNOUNCEMENT_FUNCTIONS)) 
        + PRESSURE + DIM,
        "omitted_functions": LIGHT_FUNCTIONS | SECOND_ANNOUNCEMENT_FUNCTIONS | {F_SMALL_AIR},
        "options": {
            "PIKO": {
                "cv": max_brightness(F0_F=127, F0_R=127),
            },
            "KIT": {
                "mapping": "map_es64u2_kit.txt",
                "logic_file": "logic_kit.txt",
                "cv_file": "cv_kit.txt",
                "functions_file": "functions_ES64U2_kit.txt",
                "logic": COMMON + ES_RANDOM + block_drive(*sorted(FIRST_ANNOUNCEMENT_FUNCTIONS))
                + PRESSURE + SHUNTING + DIM + HALL,
                "cv": cv_values(PINS_CONFIGURATION=2) + max_brightness(
                    F0_F=255, F0_R=255, AUX1=127, AUX2=127, AUX3=255, AUX4=127, AUX5=127, AUX6=255, AUX7=255,
                ) + lighting_effect(
                    F0_F=0, F0_R=0, AUX1=0, AUX2=0, AUX3=0, AUX4=0, AUX5=0, AUX6=0, AUX7=0,
                ),
                "extra_functions": LIGHT_FUNCTIONS | {F_PC2},
            },
        },
    },
    "ET22": {
        "loco_type": LocoType.Electric,
        "mapping": "map_et22.txt",
        "logic_file": "logic_et22.txt",
        "logic": COMMON + DIM + SHUNTING + block_drive(*sorted(FIRST_ANNOUNCEMENT_FUNCTIONS))
        + ["F62_FAN_S35_E30", "F63_SPD_S30_E100"],
        "cv": max_brightness(F0_F=127, F0_R=127) + cv_values(
            LOAD_ACCEL=200, LOAD_DECEL=50, LOAD_MIN_AT_DRIVE=40,
        ),
        "omitted_functions": SECOND_ANNOUNCEMENT_FUNCTIONS,
        "function_overrides": {
            4: ("2", "Podświetlenie przedziału maszynowego"),
        },
    },
    "EU07": {
        "loco_type": LocoType.Electric,
        "display_name": "EU07/EP07",
        "has_cv": False,
        "logic": FAN_COUPLED_ELECTRIC,
        "extra_functions": {F_PC2},
        "options": {
            "PIKO": {
                "mapping": "map_eu07_piko.txt",
            },
            "SM": {
                "mapping": "map_eu07_sm.txt",
            },
        },
    },
    "M62": {
        "loco_type": LocoType.Diesel,
        "display_name": "ST44/M62",
        "mapping": "map_m62.txt",
        "has_cv": False,
        "functions_file": "functions_ST44_M62.txt",
        "logic": COMMON + OIL_PUMP,
        "extra_functions": {F_PC2},
        "function_overrides": INTERNAL_LIGHT,
    },
    "SM31": {
        "loco_type": LocoType.Diesel,
        "mapping": "map_sm31.txt",
        "has_cv": False,
        "logic": COMMON + OIL_PUMP + DIM,
        "extra_functions": {F_PC2},
        "omitted_functions": LIGHT_FUNCTIONS,
    },
    "SM42": {
        "loco_type": LocoType.Diesel,
        "logic": [f"F1_TOGETHER_F{F_OIL_PUMP}_D2000"] + COMMON
        + block_drive(*sorted(ANNOUNCEMENT_FUNCTIONS)) + PRESSURE + DIM,
        "cv": SM42_CV,
        "extra_functions": ANNOUNCEMENT_FUNCTIONS,
        "omitted_functions": LIGHT_FUNCTIONS,
        "options": {
            "PIKO": {
                "mapping": "map_sm42_piko.txt",
                "extra_files": {
                    "cv_piko.txt": SM42_CV + cv_values(
                        PID_KP_FAST_DRIVING=50, PID_KP_SLOW_DRIVING=120, PID_KSM=20,
                        PID_EMF_A=0, PID_KD_FAST_DRIVING=10, PID_KD_SLOW_DRIVING=15,
                    ),
                },
            },
            "KIT": {
                "mapping": "map_sm42_kit.txt",
                "logic_file": "logic_kit.txt",
                "cv_file": "cv_kit.txt",
                "functions_file": "functions_SM42_kit.txt",
                "logic": [f"F1_TOGETHER_F{F_OIL_PUMP}_D2000"] + COMMON
                + block_drive(*sorted(ANNOUNCEMENT_FUNCTIONS)) + PRESSURE + SHUNTING + DIM + HALL,
                "cv": cv_values(PINS_CONFIGURATION=2) + SM42_CV
                + max_brightness(AUX1=10, AUX2=10, AUX3=10, AUX4=10, AUX6=10, AUX7=10)
                + lighting_effect(F0_F=16, F0_R=16, AUX1=16, AUX2=16, AUX3=16, AUX4=16, AUX6=16, AUX7=16),
                "extra_functions": LIGHT_FUNCTIONS | {F_PC2, 24},
                "function_overrides": {24: ("4", "Swiatla pulpitu")},
            },
        },
    },
    #ESTOP + WHEELS + BLOCK_DRIVE + COMPRESSOR
    "SU45": {
        "loco_type": LocoType.Diesel,
        "display_name": "SU45/SU46",
        "mapping": "map_su45.txt",
        "logic": [
            "F62_ACC_V500_L8000", "F63_VOLLOAD_S20_E100", "F22_MINLOAD_V50",
            "F1_TOGETHER_F63_D2000", f"F1_TOGETHER_F{F_OIL_PUMP}_D2000", "F18_START_L2500_D500",
        ] + ESTOP + WHEELS + BLOCK_DRIVE_DUAL_ANNOUNCEMENT
        + PRESSURE + [f"F{F_COMPRESSOR}_L6000_DCL_V400"],
        "cv": cv_values(MUTE_BRAKING_SOUND=69, LOAD_ACCEL=30, LOAD_DECEL=50, LOAD_MIN_AT_DRIVE=0),
        "extra_functions": ANNOUNCEMENT_FUNCTIONS,
        "function_overrides": {
            22: ("6", "Prądnica ogrzewcza"),
            26: ("18", "Drzwi wagonu "),
        },
    },
    "Tp1": {
        "loco_type": LocoType.Steam,
        "display_name": "Tp1/BR55",
        "has_cv": False,
        "functions_file": "functions_Tp1_Br55.txt",
        "logic": COMMON + OIL_PUMP,
        "omitted_functions": {25, 26},
    },
    "Vectron": {
        "loco_type": LocoType.Electric,
        "has_cv": False,
        "logic": COMMON + SHUNTING + DIM,
        "omitted_functions": ANNOUNCEMENT_FUNCTIONS | {F_SMALL_AIR},
        "options": {
            "PIKO": {
                "mapping": "map_vectron_piko.txt",
                "extra_functions": {F_PC2},
            },
            "ROCO": {
                "mapping": "map_vectron_roco.txt",
                "logic_file": "logic_roco.txt",
                "functions_file": "functions_Vectron_roco.txt",
                "logic": COMMON + SHUNTING_LIGHT_BLOCKS + DIM,
                "omitted_functions": LIGHT_FUNCTIONS,
            },
        },
    },
}
###################################################################################################
# END #############################################################################################
###################################################################################################


def _build_catalogue() -> tuple[Pack, ...]:
    packs: list[Pack] = []
    for name, base in PACK_DEFINITIONS.items():
        for option, overrides in base.get("options", {"": {}}).items():
            settings = base | overrides
            packs.append(Pack(
                name=name,
                option=option,
                source=settings.get("source", name),
                mapping=settings.get("mapping"),
                loco_type=settings["loco_type"],
                display_name=settings.get("display_name", ""),
                has_cv=settings.get("has_cv", True),
                logic=settings.get("logic_file", "logic.txt"),
                cv=settings.get("cv_file", "cv.txt"),
                functions=settings.get("functions_file", ""),
            ))
    return tuple(packs)


PACKS = _build_catalogue()
_DEFINITIONS_BY_SOURCE = {
    pack.source: PACK_DEFINITIONS[pack.name] for pack in PACKS
}


def select_packs(names: list[str] | None = None) -> list[Pack]:
    if not names:
        return list(PACKS)
    selected = [
        pack for pack in PACKS
        if pack.key in names or pack.name in names or pack.source in names
    ]
    unknown = set(names) - {
        value for pack in selected for value in (pack.key, pack.name, pack.source)
    }
    if unknown:
        raise ValueError(f"Unknown sound packs: {', '.join(sorted(unknown))}")
    return selected


def get_pack(name: str, option: str = "") -> Pack:
    for pack in PACKS:
        if pack.name == name and pack.option == option:
            return pack
    raise ValueError(f"Unknown sound pack option: {name}/{option}")


def function_lines(pack: Pack) -> list[str]:
    base = _DEFINITIONS_BY_SOURCE[pack.source]
    option = base.get("options", {}).get(pack.option, {})
    definitions = (
        FUNCTIONS | TYPE_OVERRIDES[pack.loco_type]
        | base.get("function_overrides", {}) | option.get("function_overrides", {})
    )
    ids = (
        TYPE_FUNCTIONS[pack.loco_type] | base.get("extra_functions", set())
    ) - base.get("omitted_functions", set())
    ids = (ids | option.get("extra_functions", set())) - option.get("omitted_functions", set())
    header = f"{pack.loco_type.value}:{pack.display_name or pack.name}"
    return [header] + [
        f"F{number}:{definitions[number][0]}:{definitions[number][1]}"
        for number in sorted(ids)
    ]


def generated_files(pack: Pack) -> dict[str, list[str]]:
    base = _DEFINITIONS_BY_SOURCE[pack.source]
    option = base.get("options", {}).get(pack.option, {})
    logic = (base | option)["logic"]
    result = {pack.logic: logic, pack.functions: function_lines(pack)}
    if pack.has_cv:
        cv = option.get("cv", base.get("cv"))
        if cv is None:
            raise ValueError(f"No CV settings defined for {pack.key}")
        result[pack.cv] = cv
    result.update(base.get("extra_files", {}))
    result.update(option.get("extra_files", {}))
    return result
