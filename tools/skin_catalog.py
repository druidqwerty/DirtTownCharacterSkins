"""
Catalog of all 20 procedural 3D character skins for Dirt Town.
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
]

assert len(SKINS) == 20
assert len({s["id"] for s in SKINS}) == 20
