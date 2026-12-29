"""
Catalog of procedural 3D character skins for Dirt Town.
Each entry defines metadata, 3D headgear & body gear recipes, material palettes,
and original procedural clothing texture recipes (flannel, puffer, pants, shorts, boots).
"""
from __future__ import annotations

from typing import Dict, List, Any


SKINS: List[Dict[str, Any]] = [
    # -------------------------------------------------------------------------
    # CONSTRUCTION (1-4, 16, 19)
    # -------------------------------------------------------------------------
    {
        "num": 1,
        "id": "site_foreman",
        "name_en": "Site Foreman",
        "name_ru": "Строитель-монтажник",
        "category": "construction",
        "head_type": "foreman_hardhat_lamp",
        "gear_type": "foreman_hivis_belt",
        "palette": {
            "primary": (235, 238, 242),      # crisp white helmet
            "secondary": (232, 212, 34),     # hi-vis yellow vest
            "accent": (215, 62, 28),         # safety orange trim
            "metal": (165, 172, 180),        # brushed steel
            "leather": (118, 72, 42),        # saddle brown belt
            "dark": (36, 40, 46),            # straps / radio
            "stripe": (218, 226, 232),       # prismatic silver tape
        },
        "clothing": {
            "flannel": {"style": "work_shirt", "base": (58, 78, 108), "accent": (36, 48, 68), "plaid": (168, 184, 202), "dirt": 0.25},
            "puffer": {"style": "hivis_parka", "base": (44, 54, 72), "accent": (228, 208, 36), "stripe": True, "dirt": 0.22},
            "pants": {"style": "work_canvas", "base": (72, 68, 60), "knee": (48, 45, 42), "dirt": 0.45},
            "shorts": {"style": "cargo_work", "base": (98, 90, 74), "accent": (66, 60, 50), "dirt": 0.25},
            "boots": {"style": "steel_toe", "leather": (122, 76, 40), "sole": (32, 30, 28), "mud": 0.40},
        },
    },
    {
        "num": 2,
        "id": "excavator_op",
        "name_en": "Excavator Operator",
        "name_ru": "Оператор экскаватора",
        "category": "heavy_machinery",
        "head_type": "excavator_hardhat_earmuffs",
        "gear_type": "excavator_belt_harness",
        "palette": {
            "primary": (232, 118, 26),       # safety orange helmet
            "secondary": (32, 46, 74),       # CAT navy workwear
            "accent": (240, 184, 22),        # Caterpillar yellow accent
            "metal": (175, 180, 186),        # wrenches
            "leather": (64, 48, 36),         # dark work belt
            "dark": (28, 30, 34),            # ear cushions
            "stripe": (222, 228, 234),
        },
        "clothing": {
            "flannel": {"style": "cat_workshirt", "base": (34, 48, 76), "accent": (238, 180, 24), "stripe": True, "dirt": 0.35},
            "puffer": {"style": "cat_jacket", "base": (30, 42, 66), "accent": (238, 182, 26), "stripe": True, "dirt": 0.30},
            "pants": {"style": "heavy_denim", "base": (42, 54, 78), "knee": (30, 34, 42), "dirt": 0.55},
            "shorts": {"style": "heavy_denim", "base": (46, 58, 82), "accent": (32, 38, 52), "dirt": 0.35},
            "boots": {"style": "steel_toe", "leather": (76, 52, 34), "sole": (26, 26, 26), "mud": 0.60},
        },
    },
    {
        "num": 3,
        "id": "road_crew",
        "name_en": "Road Crew Hi-Vis",
        "name_ru": "Дорожный рабочий",
        "category": "construction",
        "head_type": "road_hardhat_glasses",
        "gear_type": "road_class3_vest",
        "palette": {
            "primary": (196, 236, 38),       # neon lime helmet
            "secondary": (190, 232, 36),     # class-3 lime vest
            "accent": (236, 102, 24),        # road orange piping
            "metal": (150, 158, 168),
            "leather": (46, 46, 50),
            "dark": (34, 38, 42),
            "stripe": (232, 238, 244),       # broad silver reflectors
        },
        "clothing": {
            "flannel": {"style": "hivis_tee", "base": (56, 62, 68), "accent": (190, 232, 38), "stripe": True, "dirt": 0.35},
            "puffer": {"style": "hivis_parka", "base": (184, 224, 38), "accent": (38, 44, 52), "stripe": True, "dirt": 0.30},
            "pants": {"style": "hivis_pants", "base": (46, 52, 58), "knee": (34, 38, 42), "stripe": True, "dirt": 0.45},
            "shorts": {"style": "cargo_work", "base": (52, 56, 62), "accent": (184, 224, 38), "dirt": 0.30},
            "boots": {"style": "steel_toe", "leather": (54, 48, 44), "sole": (28, 28, 30), "mud": 0.45},
        },
    },
    {
        "num": 4,
        "id": "site_engineer",
        "name_en": "Site Engineer",
        "name_ru": "Главный инженер",
        "category": "construction",
        "head_type": "engineer_hardhat_visor",
        "gear_type": "engineer_tube_vest",
        "palette": {
            "primary": (38, 98, 186),        # cobalt engineering blue
            "secondary": (62, 68, 78),       # graphite organizer vest
            "accent": (228, 178, 38),        # ruler/brass accents
            "metal": (192, 198, 206),        # aluminum visor mount
            "leather": (74, 56, 42),
            "dark": (34, 38, 46),            # blueprint tube body
            "stripe": (212, 222, 234),
        },
        "clothing": {
            "flannel": {"style": "tech_jacket", "base": (56, 62, 72), "accent": (38, 96, 178), "stripe": False, "dirt": 0.15},
            "puffer": {"style": "tech_jacket", "base": (48, 54, 64), "accent": (38, 96, 178), "stripe": True, "dirt": 0.15},
            "pants": {"style": "work_canvas", "base": (58, 62, 68), "knee": (44, 48, 54), "dirt": 0.25},
            "shorts": {"style": "cargo_work", "base": (68, 72, 78), "accent": (46, 50, 56), "dirt": 0.18},
            "boots": {"style": "hiking_work", "leather": (66, 52, 42), "sole": (32, 34, 36), "mud": 0.25},
        },
    },
    {
        "num": 5,
        "id": "haul_trucker",
        "name_en": "Haul Trucker",
        "name_ru": "Водитель самосвала",
        "category": "heavy_machinery",
        "head_type": "trucker_cap_headset",
        "gear_type": "trucker_quilted_vest",
        "palette": {
            "primary": (162, 36, 32),        # trucker crimson cap
            "secondary": (48, 54, 62),       # charcoal quilted puffer vest
            "accent": (212, 168, 58),        # brass buckle & patch
            "metal": (184, 154, 72),
            "leather": (88, 54, 32),
            "dark": (28, 30, 34),            # CB headset
            "stripe": (214, 214, 210),
        },
        "clothing": {
            "flannel": {"style": "plaid", "base": (158, 34, 30), "accent": (26, 26, 30), "plaid": (205, 76, 58), "dirt": 0.25},
            "puffer": {"style": "quilted_work", "base": (92, 36, 32), "accent": (34, 36, 40), "stripe": False, "dirt": 0.22},
            "pants": {"style": "heavy_denim", "base": (52, 72, 102), "knee": (40, 54, 78), "dirt": 0.35},
            "shorts": {"style": "heavy_denim", "base": (58, 78, 108), "accent": (40, 54, 76), "dirt": 0.22},
            "boots": {"style": "western_work", "leather": (108, 62, 34), "sole": (30, 26, 24), "mud": 0.35},
        },
    },
    {
        "num": 6,
        "id": "heavy_welder",
        "name_en": "Heavy Welder",
        "name_ru": "Сварщик-металлург",
        "category": "specialist",
        "head_type": "welder_hood_bandana",
        "gear_type": "welder_leather_apron",
        "palette": {
            "primary": (44, 48, 54),         # matte blackened steel welding hood
            "secondary": (132, 78, 44),      # thick split cowhide leather apron
            "accent": (48, 138, 74),         # welding filter emerald glass
            "metal": (176, 180, 188),        # electrode rods / buckles
            "leather": (108, 64, 36),        # burnt sienna leather
            "dark": (30, 28, 32),            # dark flame-retardant bandana
            "stripe": (222, 142, 48),        # arc-spark orange trim
        },
        "clothing": {
            "flannel": {"style": "fr_canvas", "base": (52, 58, 66), "accent": (38, 42, 48), "stripe": False, "dirt": 0.45},
            "puffer": {"style": "fr_canvas", "base": (44, 48, 54), "accent": (98, 62, 38), "stripe": False, "dirt": 0.40},
            "pants": {"style": "heavy_denim", "base": (44, 48, 56), "knee": (34, 34, 38), "dirt": 0.50},
            "shorts": {"style": "work_canvas", "base": (54, 56, 62), "accent": (38, 40, 44), "dirt": 0.35},
            "boots": {"style": "steel_toe", "leather": (58, 42, 34), "sole": (24, 24, 26), "mud": 0.45},
        },
    },
    {
        "num": 7,
        "id": "quarry_miner",
        "name_en": "Quarry Miner",
        "name_ru": "Шахтёр-проходчик",
        "category": "heavy_machinery",
        "head_type": "miner_helmet_respirator",
        "gear_type": "miner_battery_belt",
        "palette": {
            "primary": (222, 178, 34),       # quarry yellow helmet
            "secondary": (56, 58, 62),       # charcoal battery pack & straps
            "accent": (196, 68, 96),         # P100 magenta/pink filter rings
            "metal": (196, 168, 86),         # brass headlamp bezel & canister
            "leather": (66, 52, 40),
            "dark": (30, 32, 36),            # rubber respirator
            "stripe": (232, 224, 108),       # miner reflective suspenders
        },
        "clothing": {
            "flannel": {"style": "work_shirt", "base": (68, 64, 58), "accent": (46, 44, 40), "stripe": True, "dirt": 0.65},
            "puffer": {"style": "hivis_parka", "base": (62, 58, 52), "accent": (224, 178, 34), "stripe": True, "dirt": 0.60},
            "pants": {"style": "work_canvas", "base": (58, 54, 48), "knee": (42, 38, 34), "stripe": True, "dirt": 0.72},
            "shorts": {"style": "cargo_work", "base": (64, 60, 52), "accent": (44, 42, 38), "dirt": 0.50},
            "boots": {"style": "rubber_mud", "leather": (46, 44, 40), "sole": (28, 26, 24), "mud": 0.80},
        },
    },
    {
        "num": 8,
        "id": "crane_rigger",
        "name_en": "Tower Crane Rigger",
        "name_ru": "Крановщик-высотник",
        "category": "heavy_machinery",
        "head_type": "rigger_climbing_helmet",
        "gear_type": "rigger_full_harness",
        "palette": {
            "primary": (204, 38, 36),        # climbing red helmet
            "secondary": (38, 44, 54),       # nylon harness webbing
            "accent": (236, 148, 28),        # gold/orange harness stitch & carabiners
            "metal": (194, 200, 208),        # forged steel D-ring & buckles
            "leather": (54, 52, 50),
            "dark": (26, 28, 34),            # padding
            "stripe": (226, 232, 238),
        },
        "clothing": {
            "flannel": {"style": "tech_jacket", "base": (44, 58, 76), "accent": (204, 42, 38), "stripe": True, "dirt": 0.20},
            "puffer": {"style": "tech_jacket", "base": (184, 38, 36), "accent": (36, 42, 50), "stripe": True, "dirt": 0.20},
            "pants": {"style": "work_canvas", "base": (46, 50, 58), "knee": (30, 34, 40), "dirt": 0.30},
            "shorts": {"style": "cargo_work", "base": (52, 56, 64), "accent": (186, 42, 38), "dirt": 0.22},
            "boots": {"style": "hiking_work", "leather": (48, 44, 44), "sole": (26, 28, 32), "mud": 0.30},
        },
    },
    {
        "num": 9,
        "id": "diesel_mechanic",
        "name_en": "Diesel Mechanic",
        "name_ru": "Механик тяжёлой техники",
        "category": "heavy_machinery",
        "head_type": "mechanic_cap_goggles",
        "gear_type": "mechanic_bib_wrenches",
        "palette": {
            "primary": (44, 58, 82),         # navy grease-stained cap
            "secondary": (52, 66, 92),       # denim bib overalls
            "accent": (188, 46, 38),         # red shop rag
            "metal": (186, 192, 198),        # chrome spanners & brass goggles
            "leather": (82, 56, 36),         # oiled leather wrench belt
            "dark": (30, 30, 32),            # oil grime
            "stripe": (206, 168, 78),        # brass rivets/clasps
        },
        "clothing": {
            "flannel": {"style": "oil_chambray", "base": (64, 82, 108), "accent": (40, 48, 60), "oil": True, "dirt": 0.65},
            "puffer": {"style": "quilted_work", "base": (42, 52, 70), "accent": (32, 34, 38), "oil": True, "dirt": 0.60},
            "pants": {"style": "heavy_denim", "base": (46, 60, 86), "knee": (28, 32, 38), "oil": True, "dirt": 0.70},
            "shorts": {"style": "heavy_denim", "base": (52, 66, 92), "accent": (34, 40, 48), "oil": True, "dirt": 0.50},
            "boots": {"style": "steel_toe", "leather": (54, 40, 30), "sole": (22, 22, 24), "mud": 0.65},
        },
    },
    {
        "num": 10,
        "id": "timber_logger",
        "name_en": "Timber Logger",
        "name_ru": "Лесоруб-вальщик",
        "category": "expedition",
        "head_type": "logger_helmet_mesh",
        "gear_type": "logger_chaps_yoke",
        "palette": {
            "primary": (236, 96, 22),        # forestry hi-vis orange helmet
            "secondary": (218, 92, 26),      # ballistic orange chaps/yoke
            "accent": (36, 84, 46),          # forest green suspenders
            "metal": (132, 138, 144),        # steel mesh screen
            "leather": (96, 62, 38),         # logging wedge belt
            "dark": (28, 30, 32),            # earmuff cups & straps
            "stripe": (224, 186, 42),        # felling wedge yellow
        },
        "clothing": {
            "flannel": {"style": "plaid", "base": (46, 98, 52), "accent": (24, 34, 26), "plaid": (196, 96, 36), "dirt": 0.40},
            "puffer": {"style": "quilted_work", "base": (44, 78, 48), "accent": (226, 96, 24), "stripe": True, "dirt": 0.38},
            "pants": {"style": "work_canvas", "base": (78, 68, 52), "knee": (196, 86, 26), "dirt": 0.55},
            "shorts": {"style": "cargo_work", "base": (84, 74, 56), "accent": (46, 68, 44), "dirt": 0.35},
            "boots": {"style": "logger_boot", "leather": (88, 50, 28), "sole": (26, 24, 22), "mud": 0.60},
        },
    },
    {
        "num": 11,
        "id": "emergency_rescue",
        "name_en": "Emergency Rescue",
        "name_ru": "Пожарный-спасатель",
        "category": "specialist",
        "head_type": "rescue_crested_helmet",
        "gear_type": "rescue_tactical_rig",
        "palette": {
            "primary": (232, 188, 28),       # rescue helmet yellow
            "secondary": (182, 32, 32),      # fire-rescue crimson rig
            "accent": (236, 214, 46),        # hi-vis lime-yellow chevrons
            "metal": (188, 192, 198),        # front badge & buckles
            "leather": (42, 42, 46),
            "dark": (28, 30, 36),            # goggles / MOLLE
            "stripe": (232, 236, 242),
        },
        "clothing": {
            "flannel": {"style": "rescue_turnout", "base": (162, 34, 34), "accent": (230, 214, 48), "stripe": True, "dirt": 0.25},
            "puffer": {"style": "rescue_turnout", "base": (148, 30, 32), "accent": (230, 214, 48), "stripe": True, "dirt": 0.25},
            "pants": {"style": "hivis_pants", "base": (38, 44, 58), "knee": (28, 32, 40), "stripe": True, "dirt": 0.35},
            "shorts": {"style": "cargo_work", "base": (44, 50, 64), "accent": (168, 36, 36), "dirt": 0.25},
            "boots": {"style": "tactical_boot", "leather": (34, 34, 38), "sole": (22, 22, 24), "mud": 0.35},
        },
    },
    {
        "num": 12,
        "id": "land_surveyor",
        "name_en": "Land Surveyor",
        "name_ru": "Геодезист-топограф",
        "category": "expedition",
        "head_type": "surveyor_boonie_hat",
        "gear_type": "surveyor_vest_tube",
        "palette": {
            "primary": (148, 134, 98),       # khaki field boonie hat
            "secondary": (226, 118, 32),     # surveyor safety orange vest
            "accent": (78, 96, 62),          # olive trim & tube pack
            "metal": (188, 168, 94),         # brass grommets
            "leather": (98, 72, 46),
            "dark": (44, 48, 42),            # straps
            "stripe": (226, 232, 116),       # reflective yellow bands
        },
        "clothing": {
            "flannel": {"style": "field_shirt", "base": (94, 106, 72), "accent": (66, 76, 52), "stripe": False, "dirt": 0.30},
            "puffer": {"style": "quilted_work", "base": (82, 94, 66), "accent": (218, 112, 30), "stripe": True, "dirt": 0.28},
            "pants": {"style": "work_canvas", "base": (118, 108, 84), "knee": (84, 76, 58), "dirt": 0.45},
            "shorts": {"style": "cargo_work", "base": (124, 114, 88), "accent": (88, 80, 62), "dirt": 0.30},
            "boots": {"style": "hiking_work", "leather": (114, 82, 50), "sole": (36, 34, 30), "mud": 0.45},
        },
    },
    {
        "num": 13,
        "id": "arctic_convoy",
        "name_en": "Arctic Convoy",
        "name_ru": "Арктический водитель",
        "category": "expedition",
        "head_type": "arctic_ushanka_goggles",
        "gear_type": "arctic_expedition_pack",
        "palette": {
            "primary": (62, 54, 48),         # ushanka outer shell
            "secondary": (184, 38, 34),      # polar red pack & accents
            "accent": (208, 196, 176),       # shearling fur trim
            "metal": (172, 178, 186),        # thermos / buckles
            "leather": (76, 54, 38),
            "dark": (30, 34, 42),            # snow goggles & roll straps
            "stripe": (224, 234, 244),       # frost reflective band
        },
        "clothing": {
            "flannel": {"style": "plaid", "base": (166, 38, 36), "accent": (28, 32, 40), "plaid": (214, 218, 224), "dirt": 0.15, "frost": True},
            "puffer": {"style": "polar_parka", "base": (176, 34, 34), "accent": (30, 34, 42), "stripe": True, "dirt": 0.12, "frost": True},
            "pants": {"style": "snow_pants", "base": (38, 42, 50), "knee": (26, 30, 36), "dirt": 0.18, "frost": True},
            "shorts": {"style": "cargo_work", "base": (46, 50, 58), "accent": (158, 38, 36), "dirt": 0.15},
            "boots": {"style": "arctic_boot", "leather": (52, 46, 44), "sole": (32, 34, 38), "mud": 0.15, "frost": True},
        },
    },
    {
        "num": 14,
        "id": "drill_roughneck",
        "name_en": "Drill Rig Roughneck",
        "name_ru": "Буровик",
        "category": "heavy_machinery",
        "head_type": "roughneck_fullbrim_goggles",
        "gear_type": "roughneck_apron_pad",
        "palette": {
            "primary": (236, 188, 24),       # yellow full-brim roughneck hat
            "secondary": (52, 64, 54),       # rubberized slicker oil apron
            "accent": (218, 108, 28),        # shoulder pad & radio trim
            "metal": (166, 170, 174),        # chain/wrench
            "leather": (74, 52, 34),
            "dark": (28, 30, 32),            # oil slick & rubber
            "stripe": (214, 218, 128),
        },
        "clothing": {
            "flannel": {"style": "fr_canvas", "base": (158, 76, 32), "accent": (46, 44, 42), "oil": True, "stripe": True, "dirt": 0.65},
            "puffer": {"style": "hivis_parka", "base": (146, 68, 28), "accent": (36, 38, 42), "oil": True, "stripe": True, "dirt": 0.60},
            "pants": {"style": "work_canvas", "base": (56, 52, 46), "knee": (32, 30, 28), "oil": True, "dirt": 0.72},
            "shorts": {"style": "cargo_work", "base": (66, 62, 54), "accent": (42, 40, 36), "oil": True, "dirt": 0.55},
            "boots": {"style": "rubber_mud", "leather": (42, 38, 34), "sole": (22, 22, 22), "mud": 0.75},
        },
    },
    {
        "num": 15,
        "id": "blasting_spec",
        "name_en": "Blasting Specialist",
        "name_ru": "Подрывник карьера",
        "category": "specialist",
        "head_type": "blasting_tactical_visor",
        "gear_type": "blasting_chest_rig",
        "palette": {
            "primary": (54, 58, 64),         # matte graphite ballistic helmet
            "secondary": (84, 82, 66),       # khaki/olive chest rig
            "accent": (226, 148, 32),        # amber visor & warning tags
            "metal": (144, 148, 154),        # gunmetal clips
            "leather": (52, 48, 42),
            "dark": (28, 30, 34),            # black webbing
            "stripe": (222, 168, 38),        # hazard yellow/black accents
        },
        "clothing": {
            "flannel": {"style": "tech_jacket", "base": (88, 84, 68), "accent": (36, 38, 42), "stripe": False, "dirt": 0.45},
            "puffer": {"style": "tech_jacket", "base": (68, 66, 54), "accent": (32, 34, 38), "stripe": False, "dirt": 0.40},
            "pants": {"style": "work_canvas", "base": (46, 48, 46), "knee": (30, 32, 32), "dirt": 0.55},
            "shorts": {"style": "cargo_work", "base": (78, 74, 60), "accent": (38, 40, 38), "dirt": 0.40},
            "boots": {"style": "tactical_boot", "leather": (44, 42, 38), "sole": (24, 24, 24), "mud": 0.55},
        },
    },
    {
        "num": 16,
        "id": "concrete_crew",
        "name_en": "Concrete Crew",
        "name_ru": "Специалист по бетону",
        "category": "construction",
        "head_type": "concrete_hardhat_neckmask",
        "gear_type": "concrete_apron_kneepads",
        "palette": {
            "primary": (136, 142, 148),      # cool concrete-grey hard hat
            "secondary": (78, 84, 88),       # rubberized grey apron
            "accent": (212, 146, 38),        # trowel handle / knee pad shell
            "metal": (182, 186, 190),        # steel trowel blade
            "leather": (68, 64, 58),
            "dark": (42, 46, 50),            # knee pad foam & straps
            "stripe": (196, 198, 194),       # cement dust
        },
        "clothing": {
            "flannel": {"style": "concrete_work", "base": (84, 92, 98), "accent": (166, 168, 164), "dust": True, "dirt": 0.60},
            "puffer": {"style": "concrete_work", "base": (74, 80, 86), "accent": (158, 162, 158), "dust": True, "dirt": 0.55},
            "pants": {"style": "work_canvas", "base": (78, 82, 86), "knee": (146, 148, 144), "dust": True, "dirt": 0.65},
            "shorts": {"style": "cargo_work", "base": (86, 88, 92), "accent": (148, 150, 146), "dust": True, "dirt": 0.50},
            "boots": {"style": "rubber_mud", "leather": (62, 64, 64), "sole": (34, 34, 34), "dust": True, "mud": 0.70},
        },
    },
    {
        "num": 17,
        "id": "hv_electrician",
        "name_en": "High-Voltage Tech",
        "name_ru": "Электрик подстанции",
        "category": "specialist",
        "head_type": "hv_dielectric_shield",
        "gear_type": "hv_lineman_belt",
        "palette": {
            "primary": (240, 242, 246),      # Class-E pure white dielectric helmet
            "secondary": (36, 78, 146),      # arc-rated cobalt blue harness
            "accent": (240, 202, 32),        # high-voltage yellow insulation
            "metal": (182, 188, 194),        # D-rings & tool heads
            "leather": (96, 62, 36),         # insulated lineman leather belt
            "dark": (32, 38, 48),            # visor bracket
            "stripe": (146, 212, 192),       # arc-flash green-tint polycarbonate
        },
        "clothing": {
            "flannel": {"style": "arc_uniform", "base": (38, 76, 138), "accent": (236, 198, 34), "stripe": True, "dirt": 0.15},
            "puffer": {"style": "arc_uniform", "base": (34, 68, 126), "accent": (236, 198, 34), "stripe": True, "dirt": 0.15},
            "pants": {"style": "hivis_pants", "base": (34, 56, 98), "knee": (26, 42, 74), "stripe": True, "dirt": 0.22},
            "shorts": {"style": "cargo_work", "base": (40, 64, 108), "accent": (228, 192, 34), "dirt": 0.18},
            "boots": {"style": "steel_toe", "leather": (46, 44, 48), "sole": (212, 168, 38), "mud": 0.20},
        },
    },
    {
        "num": 18,
        "id": "site_paramedic",
        "name_en": "Site Paramedic",
        "name_ru": "Полевой фельдшер",
        "category": "specialist",
        "head_type": "paramedic_helmet_cross",
        "gear_type": "paramedic_vest_medpack",
        "palette": {
            "primary": (240, 242, 245),      # white EMS helmet
            "secondary": (202, 36, 38),      # medical trauma red pack
            "accent": (218, 232, 42),        # hi-vis EMS vest
            "metal": (190, 196, 202),        # shears / buckles
            "leather": (42, 48, 58),
            "dark": (30, 36, 46),            # straps
            "stripe": (242, 244, 248),       # crisp white medical cross & reflectors
        },
        "clothing": {
            "flannel": {"style": "ems_uniform", "base": (36, 54, 86), "accent": (204, 38, 40), "stripe": True, "dirt": 0.12},
            "puffer": {"style": "ems_uniform", "base": (196, 36, 38), "accent": (236, 240, 244), "stripe": True, "dirt": 0.12},
            "pants": {"style": "hivis_pants", "base": (32, 46, 74), "knee": (24, 36, 58), "stripe": True, "dirt": 0.20},
            "shorts": {"style": "cargo_work", "base": (38, 52, 82), "accent": (196, 38, 40), "dirt": 0.15},
            "boots": {"style": "tactical_boot", "leather": (32, 34, 40), "sole": (22, 24, 28), "mud": 0.20},
        },
    },
    {
        "num": 19,
        "id": "timber_carpenter",
        "name_en": "Timber Carpenter",
        "name_ru": "Мастер-плотник",
        "category": "construction",
        "head_type": "carpenter_cap_pencil",
        "gear_type": "carpenter_framing_rig",
        "palette": {
            "primary": (122, 84, 52),        # brown duck canvas cap
            "secondary": (146, 94, 50),      # saddle-tan leather tool pouches
            "accent": (214, 52, 38),         # carpenter red pencil / tape measure
            "metal": (188, 194, 200),        # steel framing square & hammer head
            "leather": (118, 72, 38),        # oiled leather framing belt
            "dark": (54, 44, 36),            # padded suspenders
            "stripe": (218, 178, 62),        # tape measure blade & brass rivets
        },
        "clothing": {
            "flannel": {"style": "plaid", "base": (162, 128, 86), "accent": (68, 52, 36), "plaid": (196, 168, 124), "dirt": 0.30},
            "puffer": {"style": "quilted_work", "base": (132, 98, 62), "accent": (64, 48, 34), "stripe": False, "dirt": 0.28},
            "pants": {"style": "work_canvas", "base": (148, 124, 88), "knee": (112, 90, 62), "dirt": 0.40},
            "shorts": {"style": "cargo_work", "base": (152, 128, 92), "accent": (112, 92, 64), "dirt": 0.28},
            "boots": {"style": "moc_toe", "leather": (142, 88, 44), "sole": (196, 186, 166), "mud": 0.32},
        },
    },
    {
        "num": 20,
        "id": "backcountry_scout",
        "name_en": "Backcountry Scout",
        "name_ru": "Экспедиционник",
        "category": "expedition",
        "head_type": "scout_beanie_aviators",
        "gear_type": "scout_alpine_pack",
        "palette": {
            "primary": (62, 82, 66),         # forest knit watch cap
            "secondary": (84, 98, 72),       # alpine olive/tan rucksack
            "accent": (208, 118, 44),        # rolled rust sleeping bag
            "metal": (194, 178, 118),        # gold aviator frames & canteen
            "leather": (92, 64, 42),         # leather lash tabs
            "dark": (30, 34, 32),            # dark lenses & antenna
            "stripe": (222, 198, 128),       # headlamp strap
        },
        "clothing": {
            "flannel": {"style": "plaid", "base": (66, 86, 62), "accent": (36, 42, 34), "plaid": (176, 112, 48), "dirt": 0.35},
            "puffer": {"style": "polar_parka", "base": (68, 88, 66), "accent": (176, 98, 42), "stripe": False, "dirt": 0.32},
            "pants": {"style": "work_canvas", "base": (82, 76, 62), "knee": (54, 50, 42), "dirt": 0.48},
            "shorts": {"style": "cargo_work", "base": (94, 86, 68), "accent": (62, 58, 46), "dirt": 0.35},
            "boots": {"style": "hiking_work", "leather": (96, 66, 42), "sole": (34, 32, 30), "mud": 0.50},
        },
    },
    # -------------------------------------------------------------------------
    # CONSTRUCTION EXPANSION (21-25)
    # -------------------------------------------------------------------------
    {
        "num": 21,
        "id": "asphalt_paver",
        "name_en": "Asphalt Paver",
        "name_ru": "Асфальтоукладчик",
        "category": "construction",
        "head_type": "asphalt_cap_bandana_shades",
        "gear_type": "asphalt_heat_vest_rake",
        "palette": {
            "primary": (42, 44, 48),         # bitumen-charcoal work cap
            "secondary": (236, 122, 24),     # high-heat highway orange mesh vest
            "accent": (196, 44, 34),         # crimson fume bandana & filter trim
            "metal": (176, 182, 188),        # steel asphalt lute/rake
            "leather": (86, 56, 36),         # heat-resistant belt
            "dark": (26, 28, 30),            # dark shades / respirator / tar grime
            "stripe": (228, 234, 240),       # highway silver reflective tape
        },
        "clothing": {
            "flannel": {"style": "hivis_tee", "base": (48, 50, 54), "accent": (232, 118, 26), "stripe": True, "dirt": 0.55},
            "puffer": {"style": "hivis_parka", "base": (42, 44, 48), "accent": (232, 118, 26), "stripe": True, "oil": True, "dirt": 0.50},
            "pants": {"style": "heavy_denim", "base": (38, 40, 44), "knee": (26, 26, 28), "oil": True, "dirt": 0.65},
            "shorts": {"style": "cargo_work", "base": (48, 50, 54), "accent": (222, 112, 24), "dirt": 0.45},
            "boots": {"style": "steel_toe", "leather": (46, 38, 34), "sole": (24, 24, 24), "mud": 0.65},
        },
    },
    {
        "num": 22,
        "id": "ironworker_steel",
        "name_en": "Structural Ironworker",
        "name_ru": "Монтажник металлоконструкций",
        "category": "construction",
        "head_type": "ironworker_aluminum_hat",
        "gear_type": "ironworker_bolt_rig",
        "palette": {
            "primary": (196, 204, 212),      # stamped brushed aluminum hard hat
            "secondary": (124, 76, 42),      # heavy canvas bolt bags & rigging
            "accent": (212, 74, 34),         # iron-oxide structural primer orange
            "metal": (184, 190, 198),        # forged spud wrenches & drift pins
            "leather": (104, 62, 34),        # thick ironworker harness leather
            "dark": (32, 36, 42),            # suspension / chinstrap
            "stripe": (234, 206, 56),        # union gold trim
        },
        "clothing": {
            "flannel": {"style": "plaid", "base": (58, 76, 98), "accent": (30, 38, 50), "plaid": (182, 86, 46), "dirt": 0.40},
            "puffer": {"style": "quilted_work", "base": (54, 60, 68), "accent": (118, 72, 40), "stripe": False, "dirt": 0.35},
            "pants": {"style": "heavy_denim", "base": (44, 58, 84), "knee": (34, 44, 64), "dirt": 0.50},
            "shorts": {"style": "heavy_denim", "base": (52, 66, 92), "accent": (36, 46, 66), "dirt": 0.35},
            "boots": {"style": "moc_toe", "leather": (126, 74, 38), "sole": (198, 190, 174), "mud": 0.40},
        },
    },
    {
        "num": 23,
        "id": "masonry_bricklayer",
        "name_en": "Master Mason",
        "name_ru": "Каменщик-облицовщик",
        "category": "construction",
        "head_type": "mason_flatcap_dustglasses",
        "gear_type": "mason_canvas_apron_level",
        "palette": {
            "primary": (138, 118, 94),       # tweed/canvas 8-panel flat cap
            "secondary": (164, 146, 118),    # natural heavy duck mason apron
            "accent": (176, 68, 44),         # terracotta brick & spirit level
            "metal": (188, 192, 196),        # steel pointing trowel & level edge
            "leather": (108, 72, 42),        # tool loops & apron straps
            "dark": (44, 42, 40),            # dust-glasses frame & mortar shadow
            "stripe": (212, 206, 194),       # dry mortar dust
        },
        "clothing": {
            "flannel": {"style": "work_shirt", "base": (146, 134, 116), "accent": (92, 82, 68), "dust": True, "dirt": 0.50},
            "puffer": {"style": "quilted_work", "base": (118, 92, 72), "accent": (72, 58, 46), "dust": True, "dirt": 0.45},
            "pants": {"style": "work_canvas", "base": (124, 114, 96), "knee": (152, 144, 132), "dust": True, "dirt": 0.60},
            "shorts": {"style": "cargo_work", "base": (132, 122, 102), "accent": (96, 86, 70), "dust": True, "dirt": 0.45},
            "boots": {"style": "moc_toe", "leather": (116, 78, 46), "sole": (176, 168, 152), "dust": True, "mud": 0.55},
        },
    },
    {
        "num": 24,
        "id": "industrial_painter",
        "name_en": "Industrial Painter",
        "name_ru": "Промышленный маляр",
        "category": "construction",
        "head_type": "painter_hood_respirator",
        "gear_type": "painter_coverall_spray",
        "palette": {
            "primary": (226, 230, 234),      # crisp white Tyvek spray hood
            "secondary": (218, 224, 230),    # white Tyvek coverall & spray rig
            "accent": (38, 148, 212),        # industrial cyan paint trim & cartridges
            "metal": (186, 192, 198),        # HVLP aluminum spray gun & cup
            "leather": (68, 72, 78),         # chemical-resistant harness
            "dark": (34, 38, 44),            # silicone respirator & goggle frame
            "stripe": (234, 186, 32),        # paint-yellow air hose & stripe
        },
        "clothing": {
            "flannel": {"style": "paint_splatter", "base": (224, 228, 232), "accent": (38, 148, 212), "dirt": 0.15},
            "puffer": {"style": "paint_splatter", "base": (218, 222, 228), "accent": (38, 148, 212), "dirt": 0.15},
            "pants": {"style": "paint_splatter", "base": (220, 224, 228), "knee": (196, 200, 206), "dirt": 0.25},
            "shorts": {"style": "paint_splatter", "base": (222, 226, 230), "accent": (196, 202, 208), "dirt": 0.18},
            "boots": {"style": "rubber_mud", "leather": (208, 212, 216), "sole": (44, 48, 54), "mud": 0.30},
        },
    },
    {
        "num": 25,
        "id": "plumbing_pipefitter",
        "name_en": "Pipefitter",
        "name_ru": "Монтажник трубопроводов",
        "category": "construction",
        "head_type": "pipefitter_weldingcap_hardhat",
        "gear_type": "pipefitter_wrench_rig",
        "palette": {
            "primary": (38, 128, 122),       # industrial teal reversed hard hat
            "secondary": (46, 56, 72),       # slate-navy pipefitter rig
            "accent": (212, 62, 38),         # heavy pipe-wrench red & welding cap
            "metal": (182, 188, 194),        # cast-iron wrench & brass fittings
            "leather": (102, 64, 38),        # rugged leather wrench belt
            "dark": (30, 34, 38),            # rubber gaskets & straps
            "stripe": (226, 202, 72),        # brass pressure markings
        },
        "clothing": {
            "flannel": {"style": "work_shirt", "base": (52, 74, 86), "accent": (34, 48, 58), "stripe": False, "dirt": 0.42},
            "puffer": {"style": "quilted_work", "base": (42, 58, 70), "accent": (36, 118, 112), "stripe": True, "dirt": 0.38},
            "pants": {"style": "heavy_denim", "base": (44, 54, 68), "knee": (30, 36, 44), "oil": True, "dirt": 0.55},
            "shorts": {"style": "cargo_work", "base": (50, 62, 76), "accent": (36, 112, 108), "dirt": 0.35},
            "boots": {"style": "rubber_mud", "leather": (58, 46, 38), "sole": (26, 26, 28), "mud": 0.55},
        },
    },
    # -------------------------------------------------------------------------
    # HEAVY MACHINERY EXPANSION (26-30)
    # -------------------------------------------------------------------------
    {
        "num": 26,
        "id": "bulldozer_pilot",
        "name_en": "Dozer Operator",
        "name_ru": "Бульдозерист",
        "category": "heavy_machinery",
        "head_type": "dozer_cap_earmuffs_shades",
        "gear_type": "dozer_vest_thermos",
        "palette": {
            "primary": (226, 168, 22),       # heavy-equipment golden-amber cap
            "secondary": (56, 52, 46),       # dusty dark-earth canvas work vest
            "accent": (234, 178, 26),        # dozer yellow earmuff cups & trim
            "metal": (186, 190, 196),        # stainless thermos & aviator frames
            "leather": (94, 62, 36),         # heavy tractor belt
            "dark": (28, 30, 32),            # dark shades / headband / soot
            "stripe": (224, 228, 232),       # reflective vest piping
        },
        "clothing": {
            "flannel": {"style": "cat_workshirt", "base": (54, 52, 48), "accent": (224, 168, 24), "stripe": False, "dirt": 0.55},
            "puffer": {"style": "cat_jacket", "base": (48, 46, 44), "accent": (224, 168, 24), "stripe": True, "dirt": 0.50},
            "pants": {"style": "work_canvas", "base": (68, 60, 48), "knee": (44, 38, 32), "dirt": 0.65},
            "shorts": {"style": "cargo_work", "base": (76, 68, 54), "accent": (48, 44, 38), "dirt": 0.45},
            "boots": {"style": "steel_toe", "leather": (86, 56, 34), "sole": (26, 24, 24), "mud": 0.68},
        },
    },
    {
        "num": 27,
        "id": "dump_convoy_lead",
        "name_en": "Heavy Haul Escort",
        "name_ru": "Сопровождение негабарита",
        "category": "heavy_machinery",
        "head_type": "escort_cap_strobe_headset",
        "gear_type": "escort_beacon_vest",
        "palette": {
            "primary": (188, 236, 42),       # neon hi-vis lime escort cap
            "secondary": (238, 128, 24),     # oversize-load safety orange vest
            "accent": (248, 178, 24),        # amber LED strobe beacon dome
            "metal": (184, 190, 198),        # radio whip antenna & boom
            "leather": (46, 48, 52),         # utility belt
            "dark": (28, 32, 38),            # comms headset & strobe mount
            "stripe": (236, 242, 248),       # prismatic silver reflective tape
        },
        "clothing": {
            "flannel": {"style": "hivis_tee", "base": (42, 48, 56), "accent": (188, 236, 42), "stripe": True, "dirt": 0.22},
            "puffer": {"style": "hivis_parka", "base": (232, 118, 24), "accent": (36, 42, 50), "stripe": True, "dirt": 0.22},
            "pants": {"style": "hivis_pants", "base": (38, 44, 52), "knee": (28, 32, 38), "stripe": True, "dirt": 0.30},
            "shorts": {"style": "cargo_work", "base": (44, 50, 58), "accent": (188, 236, 42), "dirt": 0.22},
            "boots": {"style": "tactical_boot", "leather": (36, 38, 44), "sole": (24, 26, 30), "mud": 0.30},
        },
    },
    {
        "num": 28,
        "id": "fuel_tanker_tech",
        "name_en": "Fuel Tanker Driver",
        "name_ru": "Водитель бензовоза",
        "category": "heavy_machinery",
        "head_type": "tanker_fr_helmet_goggles",
        "gear_type": "tanker_hazmat_harness",
        "palette": {
            "primary": (198, 34, 34),        # petrochem FR red safety helmet
            "secondary": (38, 52, 78),       # Nomex FR dark-navy harness
            "accent": (238, 178, 28),        # flammable-placard amber trim
            "metal": (192, 198, 204),        # grounding clamps & visor pivots
            "leather": (74, 48, 34),         # FR work belt
            "dark": (28, 32, 38),            # visor frame, goggles & gaskets
            "stripe": (234, 238, 244),       # high-contrast FR reflective tape
        },
        "clothing": {
            "flannel": {"style": "fr_canvas", "base": (36, 52, 82), "accent": (192, 36, 36), "stripe": True, "dirt": 0.25},
            "puffer": {"style": "arc_uniform", "base": (32, 46, 74), "accent": (196, 36, 36), "stripe": True, "dirt": 0.22},
            "pants": {"style": "hivis_pants", "base": (32, 44, 68), "knee": (24, 32, 50), "stripe": True, "oil": True, "dirt": 0.35},
            "shorts": {"style": "cargo_work", "base": (38, 50, 76), "accent": (188, 38, 38), "dirt": 0.25},
            "boots": {"style": "steel_toe", "leather": (42, 36, 36), "sole": (24, 24, 26), "mud": 0.35},
        },
    },
    {
        "num": 29,
        "id": "grader_finisher",
        "name_en": "Motor Grader Op",
        "name_ru": "Грейдерист",
        "category": "heavy_machinery",
        "head_type": "grader_visor_cap_sunglasses",
        "gear_type": "grader_laser_rig",
        "palette": {
            "primary": (44, 108, 178),       # highway-dept royal blue cap
            "secondary": (226, 214, 44),     # hi-vis grade-checker yellow rig
            "accent": (234, 96, 28),         # laser-receiver target orange
            "metal": (188, 194, 200),        # laser bracket & survey hardware
            "leather": (82, 58, 40),         # belt
            "dark": (30, 34, 40),            # sport sunglasses & dust buff
            "stripe": (232, 238, 244),       # silver reflective piping
        },
        "clothing": {
            "flannel": {"style": "tech_jacket", "base": (46, 86, 138), "accent": (224, 208, 42), "stripe": True, "dirt": 0.35},
            "puffer": {"style": "hivis_parka", "base": (40, 74, 122), "accent": (226, 210, 44), "stripe": True, "dirt": 0.32},
            "pants": {"style": "work_canvas", "base": (68, 66, 62), "knee": (46, 46, 44), "dust": True, "dirt": 0.50},
            "shorts": {"style": "cargo_work", "base": (74, 72, 68), "accent": (46, 92, 152), "dirt": 0.35},
            "boots": {"style": "hiking_work", "leather": (86, 62, 42), "sole": (32, 32, 34), "dust": True, "mud": 0.45},
        },
    },
    {
        "num": 30,
        "id": "crawler_crane_chief",
        "name_en": "Heavy Lift Chief",
        "name_ru": "Бригадир тяжёлого крана",
        "category": "heavy_machinery",
        "head_type": "cranechief_white_comms",
        "gear_type": "cranechief_rigging_vest",
        "palette": {
            "primary": (238, 240, 244),      # supervisor white brimless helmet
            "secondary": (42, 52, 68),       # heavy-lift navy rigging vest
            "accent": (232, 148, 24),        # signal amber-gold crown & trim
            "metal": (196, 202, 208),        # shackles, boom mic & UHF whip
            "leather": (64, 50, 40),         # utility belt
            "dark": (26, 30, 36),            # dual-ear intercom & chinstrap
            "stripe": (236, 242, 248),       # white/silver command reflectors
        },
        "clothing": {
            "flannel": {"style": "tech_jacket", "base": (42, 54, 76), "accent": (232, 152, 28), "stripe": True, "dirt": 0.18},
            "puffer": {"style": "tech_jacket", "base": (36, 46, 66), "accent": (232, 152, 28), "stripe": True, "dirt": 0.18},
            "pants": {"style": "hivis_pants", "base": (40, 46, 56), "knee": (28, 32, 40), "stripe": True, "dirt": 0.28},
            "shorts": {"style": "cargo_work", "base": (48, 54, 64), "accent": (226, 148, 28), "dirt": 0.20},
            "boots": {"style": "steel_toe", "leather": (44, 38, 36), "sole": (26, 26, 28), "mud": 0.28},
        },
    },
    # -------------------------------------------------------------------------
    # SPECIALIST EXPANSION (31-35)
    # -------------------------------------------------------------------------
    {
        "num": 31,
        "id": "hazmat_decon",
        "name_en": "Hazmat Responder",
        "name_ru": "Специалист химзащиты",
        "category": "specialist",
        "head_type": "hazmat_hood_gasmask",
        "gear_type": "hazmat_scba_pack",
        "palette": {
            "primary": (238, 208, 28),       # sealed yellow Tychem hazmat hood
            "secondary": (234, 202, 24),     # chemical yellow SCBA shroud
            "accent": (222, 74, 26),         # biohazard orange valves & rings
            "metal": (182, 188, 194),        # SCBA regulator & emitter grille
            "leather": (42, 44, 48),         # chemical-resistant neoprene straps
            "dark": (26, 28, 32),            # butyl full-face gas mask & filter
            "stripe": (232, 236, 240),       # silver decon reflective tape
        },
        "clothing": {
            "flannel": {"style": "hazmat_suit", "base": (236, 204, 26), "accent": (30, 32, 36), "stripe": True, "dirt": 0.10},
            "puffer": {"style": "hazmat_suit", "base": (232, 198, 24), "accent": (30, 32, 36), "stripe": True, "dirt": 0.10},
            "pants": {"style": "hazmat_suit", "base": (234, 202, 26), "knee": (34, 36, 40), "stripe": True, "dirt": 0.15},
            "shorts": {"style": "hazmat_suit", "base": (234, 202, 26), "accent": (34, 36, 40), "dirt": 0.12},
            "boots": {"style": "rubber_mud", "leather": (218, 188, 24), "sole": (26, 28, 30), "mud": 0.20},
        },
    },
    {
        "num": 32,
        "id": "hydraulic_tech",
        "name_en": "Hydraulic Specialist",
        "name_ru": "Мастер-гидравлик",
        "category": "specialist",
        "head_type": "hydraulic_bumpcap_loupe",
        "gear_type": "hydraulic_gauge_rig",
        "palette": {
            "primary": (34, 72, 118),        # precision steel-blue bump cap
            "secondary": (46, 54, 64),       # oil-resistant slate gauge vest
            "accent": (234, 152, 28),        # brass hydraulic fittings & bezel
            "metal": (196, 202, 210),        # chrome pressure gauges & LED body
            "leather": (74, 52, 38),         # tool belt
            "dark": (28, 30, 34),            # rubber hose seals & loupe barrel
            "stripe": (226, 232, 238),       # gauge faces & cap piping
        },
        "clothing": {
            "flannel": {"style": "oil_chambray", "base": (44, 68, 102), "accent": (30, 42, 62), "oil": True, "dirt": 0.45},
            "puffer": {"style": "tech_jacket", "base": (38, 56, 86), "accent": (228, 148, 28), "oil": True, "stripe": True, "dirt": 0.40},
            "pants": {"style": "heavy_denim", "base": (38, 48, 66), "knee": (26, 30, 38), "oil": True, "dirt": 0.55},
            "shorts": {"style": "cargo_work", "base": (44, 54, 72), "accent": (218, 144, 28), "oil": True, "dirt": 0.40},
            "boots": {"style": "steel_toe", "leather": (48, 38, 34), "sole": (24, 24, 26), "mud": 0.50},
        },
    },
    {
        "num": 33,
        "id": "mine_rescue_captain",
        "name_en": "Mine Rescue",
        "name_ru": "Горноспасатель",
        "category": "specialist",
        "head_type": "minerescue_red_helmet_lamp",
        "gear_type": "minerescue_rebreather_pack",
        "palette": {
            "primary": (196, 28, 32),        # mine-rescue crimson helmet
            "secondary": (48, 52, 58),       # soot-resistant rebreather pack
            "accent": (238, 198, 34),        # mine-rescue gold chevrons & trim
            "metal": (192, 198, 204),        # twin lamp bezels & O2 valves
            "leather": (54, 42, 36),         # harness straps
            "dark": (26, 28, 32),            # rubber edging, cable & frame
            "stripe": (236, 240, 246),       # luminous rescue stripes
        },
        "clothing": {
            "flannel": {"style": "rescue_turnout", "base": (52, 56, 64), "accent": (196, 30, 34), "stripe": True, "dirt": 0.45},
            "puffer": {"style": "rescue_turnout", "base": (168, 28, 32), "accent": (236, 198, 34), "stripe": True, "dirt": 0.40},
            "pants": {"style": "hivis_pants", "base": (44, 48, 54), "knee": (30, 32, 36), "stripe": True, "dirt": 0.55},
            "shorts": {"style": "cargo_work", "base": (50, 54, 60), "accent": (186, 32, 36), "dirt": 0.40},
            "boots": {"style": "rubber_mud", "leather": (40, 38, 38), "sole": (24, 24, 26), "mud": 0.65},
        },
    },
    {
        "num": 34,
        "id": "site_security",
        "name_en": "Quarry Security",
        "name_ru": "Охрана карьера",
        "category": "specialist",
        "head_type": "security_patrol_cap_earpiece",
        "gear_type": "security_patrol_vest",
        "palette": {
            "primary": (32, 42, 62),         # dark-navy security patrol cap
            "secondary": (34, 40, 52),       # tactical patrol vest
            "accent": (218, 178, 52),        # gold cap braid & badge trim
            "metal": (204, 182, 86),         # polished brass shield badge
            "leather": (36, 36, 40),         # black duty belt
            "dark": (24, 26, 30),            # glossy visor & earpiece
            "stripe": (226, 232, 240),       # silver acoustic coil & piping
        },
        "clothing": {
            "flannel": {"style": "work_shirt", "base": (44, 58, 86), "accent": (28, 36, 54), "stripe": False, "dirt": 0.12},
            "puffer": {"style": "tech_jacket", "base": (30, 38, 56), "accent": (214, 176, 56), "stripe": True, "dirt": 0.12},
            "pants": {"style": "work_canvas", "base": (32, 38, 52), "knee": (24, 28, 40), "dirt": 0.18},
            "shorts": {"style": "cargo_work", "base": (36, 42, 56), "accent": (26, 30, 42), "dirt": 0.15},
            "boots": {"style": "tactical_boot", "leather": (28, 28, 32), "sole": (20, 20, 22), "mud": 0.20},
        },
    },
    {
        "num": 35,
        "id": "geologist_core",
        "name_en": "Site Geologist",
        "name_ru": "Инженер-геолог",
        "category": "specialist",
        "head_type": "geologist_pith_sunhat",
        "gear_type": "geologist_sample_pack",
        "palette": {
            "primary": (196, 178, 138),      # khaki cork pith sun helmet
            "secondary": (122, 108, 82),     # canvas field sample pack
            "accent": (146, 86, 46),         # saddle-tan puggaree hatband
            "metal": (196, 172, 92),         # brass hand-lens loupe & hammer
            "leather": (108, 68, 38),        # field leather straps
            "dark": (42, 40, 36),            # lens bezel & dark trim
            "stripe": (228, 218, 192),       # sample tag labels
        },
        "clothing": {
            "flannel": {"style": "field_shirt", "base": (166, 152, 122), "accent": (118, 102, 76), "stripe": False, "dirt": 0.35},
            "puffer": {"style": "quilted_work", "base": (132, 114, 86), "accent": (92, 74, 52), "stripe": False, "dirt": 0.30},
            "pants": {"style": "work_canvas", "base": (112, 98, 76), "knee": (84, 72, 54), "dust": True, "dirt": 0.50},
            "shorts": {"style": "cargo_work", "base": (138, 124, 96), "accent": (98, 86, 64), "dirt": 0.35},
            "boots": {"style": "hiking_work", "leather": (118, 82, 48), "sole": (38, 34, 30), "dust": True, "mud": 0.50},
        },
    },
    # -------------------------------------------------------------------------
    # EXPEDITION EXPANSION (36-40)
    # -------------------------------------------------------------------------
    {
        "num": 36,
        "id": "swamp_recovery",
        "name_en": "Swamp Recovery",
        "name_ru": "Эвакуатор болот",
        "category": "expedition",
        "head_type": "swamp_souwester_rainhat",
        "gear_type": "swamp_wader_winch_rig",
        "palette": {
            "primary": (226, 178, 30),       # storm-yellow oilskin sou'wester
            "secondary": (64, 78, 56),       # olive neoprene marsh waders
            "accent": (216, 88, 28),         # recovery tow-strap rescue orange
            "metal": (176, 182, 188),        # winch hook & steel shackles
            "leather": (72, 54, 38),         # waterproof belt
            "dark": (32, 36, 34),            # rubber lining & chin ties
            "stripe": (228, 234, 238),       # marine reflective strip
        },
        "clothing": {
            "flannel": {"style": "work_shirt", "base": (68, 82, 62), "accent": (46, 56, 42), "stripe": False, "dirt": 0.55},
            "puffer": {"style": "hivis_parka", "base": (214, 168, 32), "accent": (46, 58, 44), "stripe": True, "dirt": 0.45},
            "pants": {"style": "work_canvas", "base": (56, 68, 50), "knee": (38, 44, 34), "dirt": 0.75},
            "shorts": {"style": "cargo_work", "base": (64, 76, 56), "accent": (42, 50, 38), "dirt": 0.55},
            "boots": {"style": "rubber_mud", "leather": (46, 56, 42), "sole": (26, 26, 24), "mud": 0.85},
        },
    },
    {
        "num": 37,
        "id": "taiga_trapper",
        "name_en": "Taiga Forester",
        "name_ru": "Таёжный егерь",
        "category": "expedition",
        "head_type": "taiga_fur_cap_earflaps",
        "gear_type": "taiga_canvas_rucksack",
        "palette": {
            "primary": (92, 68, 46),         # warm Siberian brown fur treukh
            "secondary": (62, 76, 52),       # waxed taiga-green canvas pack
            "accent": (156, 118, 76),        # frosted fur flap trim
            "metal": (176, 168, 128),        # aged brass goggle rims & axe
            "leather": (94, 58, 34),         # oiled rawhide crown & straps
            "dark": (34, 36, 32),            # dark pine webbing & ties
            "stripe": (206, 184, 138),       # canvas bedroll ties
        },
        "clothing": {
            "flannel": {"style": "taiga_camo", "base": (56, 76, 48), "accent": (92, 68, 46), "dirt": 0.40},
            "puffer": {"style": "taiga_camo", "base": (52, 70, 46), "accent": (88, 64, 44), "dirt": 0.35},
            "pants": {"style": "taiga_camo", "base": (54, 72, 46), "knee": (64, 52, 38), "dirt": 0.55},
            "shorts": {"style": "taiga_camo", "base": (60, 78, 52), "accent": (82, 64, 44), "dirt": 0.40},
            "boots": {"style": "logger_boot", "leather": (84, 52, 30), "sole": (28, 26, 24), "mud": 0.65},
        },
    },
    {
        "num": 38,
        "id": "mountain_driller",
        "name_en": "Alpine Climber",
        "name_ru": "Горный альпинист",
        "category": "expedition",
        "head_type": "alpine_helmet_goggles_buff",
        "gear_type": "alpine_rope_pack",
        "palette": {
            "primary": (38, 176, 186),       # glacier turquoise alpine helmet
            "secondary": (48, 56, 68),       # slate technical alpine pack
            "accent": (238, 112, 36),        # alpine rescue orange rope & clips
            "metal": (194, 200, 208),        # carabiners & rock anchors
            "leather": (58, 54, 52),         # harness lash tabs
            "dark": (28, 34, 42),            # thermal buff & goggle frame
            "stripe": (234, 240, 246),       # glacier white reflectors
        },
        "clothing": {
            "flannel": {"style": "tech_jacket", "base": (44, 62, 78), "accent": (38, 174, 184), "stripe": True, "dirt": 0.22},
            "puffer": {"style": "polar_parka", "base": (36, 152, 162), "accent": (32, 38, 46), "stripe": True, "frost": True, "dirt": 0.18},
            "pants": {"style": "snow_pants", "base": (42, 48, 56), "knee": (28, 32, 38), "frost": True, "dirt": 0.25},
            "shorts": {"style": "cargo_work", "base": (48, 54, 62), "accent": (38, 166, 176), "dirt": 0.20},
            "boots": {"style": "arctic_boot", "leather": (46, 50, 56), "sole": (228, 108, 34), "frost": True, "mud": 0.25},
        },
    },
    {
        "num": 39,
        "id": "desert_hauler",
        "name_en": "Desert Convoy",
        "name_ru": "Водитель пустыни",
        "category": "expedition",
        "head_type": "desert_keffiyeh_goggles",
        "gear_type": "desert_hydration_rig",
        "palette": {
            "primary": (216, 198, 158),      # sand-beige woven keffiyeh wrap
            "secondary": (168, 146, 108),    # coyote-tan hydration carrier
            "accent": (156, 76, 46),         # desert rust shemagh weave
            "metal": (186, 168, 114),        # sandblasted brass hardware
            "leather": (118, 82, 48),        # sun-baked camel leather
            "dark": (48, 42, 36),            # braided agal cord & sand goggles
            "stripe": (232, 220, 192),       # bleached desert trim
        },
        "clothing": {
            "flannel": {"style": "field_shirt", "base": (182, 164, 130), "accent": (136, 118, 88), "dust": True, "dirt": 0.40},
            "puffer": {"style": "quilted_work", "base": (154, 134, 102), "accent": (106, 88, 64), "dust": True, "dirt": 0.35},
            "pants": {"style": "work_canvas", "base": (156, 140, 108), "knee": (122, 106, 78), "dust": True, "dirt": 0.50},
            "shorts": {"style": "cargo_work", "base": (164, 148, 114), "accent": (124, 108, 82), "dust": True, "dirt": 0.35},
            "boots": {"style": "hiking_work", "leather": (146, 118, 82), "sole": (52, 46, 38), "dust": True, "mud": 0.45},
        },
    },
    {
        "num": 40,
        "id": "night_watch_rover",
        "name_en": "Night Shift Ops",
        "name_ru": "Ночная смена",
        "category": "expedition",
        "head_type": "nightshift_beanie_dual_lamp",
        "gear_type": "nightshift_reflex_pack",
        "palette": {
            "primary": (30, 34, 42),         # midnight-black fleece watch beanie
            "secondary": (34, 40, 50),       # stealth dark-charcoal reflex pack
            "accent": (68, 224, 198),        # high-vis cyan LED bar accents
            "metal": (186, 194, 204),        # twin aluminum floodlight barrels
            "leather": (40, 44, 52),         # matte black harness straps
            "dark": (22, 24, 30),            # lamp bridge & rear battery pack
            "stripe": (224, 240, 248),       # bright silver-blue 3M reflex tape
        },
        "clothing": {
            "flannel": {"style": "tech_jacket", "base": (32, 38, 48), "accent": (64, 212, 190), "stripe": True, "dirt": 0.18},
            "puffer": {"style": "hivis_parka", "base": (28, 34, 44), "accent": (64, 212, 190), "stripe": True, "dirt": 0.18},
            "pants": {"style": "hivis_pants", "base": (30, 34, 42), "knee": (22, 26, 32), "stripe": True, "dirt": 0.25},
            "shorts": {"style": "cargo_work", "base": (34, 38, 46), "accent": (64, 212, 190), "dirt": 0.20},
            "boots": {"style": "tactical_boot", "leather": (28, 30, 36), "sole": (20, 22, 26), "mud": 0.25},
        },
    },
]


def _field_crew(num, sid, en, ru, category, head, gear, colors, shirt, parka, pants, boots, *,
                style="work_shirt", insulated="hivis_parka", tape=True, dirt=0.25, oil=False, frost=False):
    """Field Crew fabrics share the trim, leather and webbing colours of the hardware."""
    primary, secondary, accent, leather, dark, stripe = colors
    wear = {"dirt": dirt, "oil": oil, "frost": frost}
    return {
        "num": num, "id": sid, "name_en": en, "name_ru": ru,
        "category": category, "collection": "field_crew",
        "head_type": head, "gear_type": gear,
        "palette": {"primary": primary, "secondary": secondary, "accent": accent,
                    "metal": (187, 197, 205), "leather": leather, "dark": dark, "stripe": stripe},
        "clothing": {
            "flannel": {"style": style, "base": shirt, "accent": dark, "plaid": accent, "stripe": tape, **wear},
            "puffer": {"style": insulated, "base": parka, "accent": accent, "stripe": tape, **wear},
            "pants": {"style": "work_canvas", "base": pants, "knee": dark, "stripe": tape, **wear},
            "shorts": {"style": "cargo_work", "base": pants, "accent": secondary, **wear},
            "boots": {"style": boots, "leather": leather, "sole": dark, "mud": dirt + 0.08, **wear},
        },
    }


SKINS.extend([
    _field_crew(41, "glass_installer", "Glass Installer", "Монтажник стекла", "construction",
                "glazier_shield", "vacuum_lifter",
                ((236, 243, 245), (23, 138, 161), (249, 185, 37), (63, 68, 72), (25, 44, 64), (181, 240, 242)),
                (47, 83, 104), (27, 75, 98), (53, 69, 82), "steel_toe", dirt=0.12),
    _field_crew(42, "cable_layer", "Cable Layer", "Кабельщик", "construction",
                "cable_lamp", "cable_reel",
                ((250, 132, 26), (57, 63, 98), (245, 109, 24), (103, 64, 41), (31, 35, 46), (242, 222, 98)),
                (93, 95, 126), (53, 56, 82), (65, 61, 65), "hiking_work", style="plaid", dirt=0.36),
    _field_crew(43, "tire_service", "Tire Technician", "Шиномонтажник", "heavy_machinery",
                "pit_ear_defenders", "impact_driver",
                ((173, 26, 48), (57, 59, 66), (229, 39, 43), (61, 46, 43), (27, 28, 37), (232, 223, 206)),
                (154, 38, 45), (100, 32, 41), (54, 56, 65), "steel_toe", style="oil_chambray",
                insulated="quilted_work", oil=True, tape=False, dirt=0.48),
    _field_crew(44, "pump_operator", "Pump Operator", "Машинист насоса", "heavy_machinery",
                "pump_splash_helmet", "pump_manifold",
                ((51, 126, 72), (210, 174, 47), (188, 45, 29), (58, 64, 50), (25, 49, 44), (241, 237, 203)),
                (36, 92, 77), (35, 72, 68), (51, 69, 59), "rubber_mud", dirt=0.41),
    _field_crew(45, "drone_pilot", "Drone Pilot", "Пилот дрона", "specialist",
                "fpv_display", "quad_carrier",
                ((51, 47, 78), (63, 64, 100), (84, 233, 210), (43, 45, 60), (23, 26, 44), (229, 232, 245)),
                (92, 106, 149), (57, 59, 91), (48, 50, 74), "tactical_boot", style="tech_jacket",
                insulated="polar_parka", tape=False, dirt=0.10),
    _field_crew(46, "field_camera", "Field Photographer", "Полевой фотограф", "specialist",
                "canvas_sunhat", "camera_tripod",
                ((191, 156, 108), (124, 92, 58), (227, 154, 51), (95, 57, 32), (35, 33, 31), (233, 219, 180)),
                (110, 126, 93), (90, 97, 72), (105, 90, 67), "hiking_work", style="field_shirt",
                insulated="quilted_work", tape=False, dirt=0.22),
    _field_crew(47, "river_guide", "River Guide", "Речной проводник", "expedition",
                "river_helmet", "life_ring",
                ((245, 194, 29), (240, 77, 24), (255, 175, 32), (41, 57, 72), (22, 43, 63), (244, 245, 235)),
                (34, 92, 145), (31, 68, 103), (36, 63, 90), "rubber_mud", style="tech_jacket", dirt=0.17),
    _field_crew(48, "weather_scout", "Weather Observer", "Метеонаблюдатель", "expedition",
                "storm_knit", "weather_station",
                ((144, 44, 85), (55, 102, 125), (236, 119, 52), (68, 47, 43), (41, 38, 60), (212, 239, 248)),
                (120, 57, 88), (114, 44, 76), (54, 57, 79), "arctic_boot", style="plaid",
                insulated="polar_parka", tape=False, frost=True, dirt=0.14),
])

assert [s["num"] for s in SKINS] == list(range(1, 49))
assert len({s["id"] for s in SKINS}) == len(SKINS)
