"""Category and item definitions for Tuxo Detektív (6x6 colorblind-friendly icons)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ItemDef:
    id: str
    row: int
    index: int
    name_hu: str
    name_en: str
    color: tuple[int, int, int]
    accent: tuple[int, int, int]


@dataclass(frozen=True)
class CategoryDef:
    id: str
    row: int
    name_hu: str
    name_en: str
    items: tuple[ItemDef, ...]


CATEGORIES: tuple[CategoryDef, ...] = (
    CategoryDef(
        id="penguins",
        row=0,
        name_hu="Pingvinek",
        name_en="Penguins",
        items=(
            ItemDef("p_detective", 0, 0, "Nagyítós pingvin", "Detective Penguin", (64, 178, 176), (236, 192, 86)),
            ItemDef("p_bowtie", 0, 1, "Csokornyakkendős", "Bowtie Penguin", (232, 104, 118), (255, 224, 128)),
            ItemDef("p_scarf", 0, 2, "Sálas pingvin", "Scarf Penguin", (236, 168, 62), (220, 88, 92)),
            ItemDef("p_glasses", 0, 3, "Szemüveges pingvin", "Glasses Penguin", (146, 114, 224), (118, 212, 232)),
            ItemDef("p_crown", 0, 4, "Koronás pingvin", "Crown Penguin", (82, 152, 236), (246, 198, 56)),
            ItemDef("p_beret", 0, 5, "Sapkás művész", "Beret Penguin", (76, 194, 134), (244, 128, 152)),
        ),
    ),
    CategoryDef(
        id="fish",
        row=1,
        name_hu="Halak",
        name_en="Fish",
        items=(
            ItemDef("f_salmon", 1, 0, "Lazac", "Salmon", (238, 118, 108), (255, 196, 184)),
            ItemDef("f_puffer", 1, 1, "Gömbhal", "Pufferfish", (242, 194, 68), (255, 238, 168)),
            ItemDef("f_eel", 1, 2, "Angolna", "Eel", (54, 176, 146), (146, 230, 206)),
            ItemDef("f_ray", 1, 3, "Rája", "Stingray", (98, 146, 232), (186, 214, 255)),
            ItemDef("f_seahorse", 1, 4, "Csikóhal", "Seahorse", (240, 142, 72), (255, 210, 158)),
            ItemDef("f_starfish", 1, 5, "Tengericsillag", "Starfish", (196, 98, 212), (242, 184, 248)),
        ),
    ),
    CategoryDef(
        id="hats",
        row=2,
        name_hu="Sapkák",
        name_en="Hats",
        items=(
            ItemDef("h_tophat", 2, 0, "Cilinder", "Top Hat", (72, 86, 124), (242, 194, 72)),
            ItemDef("h_beanie", 2, 1, "Bojtos sapka", "Pom Beanie", (232, 92, 112), (255, 244, 248)),
            ItemDef("h_viking", 2, 2, "Viking sisak", "Viking Helm", (102, 148, 206), (248, 244, 232)),
            ItemDef("h_wizard", 2, 3, "Varázslókalap", "Wizard Hat", (134, 96, 214), (252, 216, 84)),
            ItemDef("h_cap", 2, 4, "Baseball sapka", "Baseball Cap", (64, 186, 134), (218, 252, 232)),
            ItemDef("h_fedora", 2, 5, "Detektívkalap", "Fedora Hat", (206, 152, 86), (124, 84, 48)),
        ),
    ),
    CategoryDef(
        id="arctic",
        row=3,
        name_hu="Sarki tárgyak",
        name_en="Arctic",
        items=(
            ItemDef("a_igloo", 3, 0, "Iglu", "Igloo", (128, 196, 242), (232, 246, 255)),
            ItemDef("a_iceberg", 3, 1, "Jéghegy", "Iceberg", (78, 168, 224), (210, 242, 255)),
            ItemDef("a_sled", 3, 2, "Szán", "Sled", (202, 126, 74), (242, 196, 146)),
            ItemDef("a_snowflake", 3, 3, "Hópehely", "Snowflake", (74, 198, 224), (226, 250, 255)),
            ItemDef("a_aurora", 3, 4, "Sarki fény", "Aurora", (72, 202, 156), (174, 124, 238)),
            ItemDef("a_anchor", 3, 5, "Horgony", "Anchor", (78, 108, 146), (176, 198, 224)),
        ),
    ),
    CategoryDef(
        id="numbers",
        row=4,
        name_hu="Számok",
        name_en="Numbers",
        items=(
            ItemDef("n_1", 4, 0, "1-es", "Number 1", (76, 150, 236), (226, 242, 255)),
            ItemDef("n_2", 4, 1, "2-es", "Number 2", (232, 96, 114), (255, 228, 234)),
            ItemDef("n_3", 4, 2, "3-as", "Number 3", (64, 188, 132), (222, 250, 236)),
            ItemDef("n_4", 4, 3, "4-es", "Number 4", (236, 178, 52), (255, 244, 208)),
            ItemDef("n_5", 4, 4, "5-ös", "Number 5", (152, 110, 224), (238, 228, 255)),
            ItemDef("n_6", 4, 5, "6-os", "Number 6", (238, 128, 66), (255, 234, 218)),
        ),
    ),
    CategoryDef(
        id="flags",
        row=5,
        name_hu="Zászlók",
        name_en="Flags",
        items=(
            ItemDef("l_a", 5, 0, "A zászló", "Flag A", (228, 88, 104), (255, 226, 232)),
            ItemDef("l_b", 5, 1, "B zászló", "Flag B", (74, 138, 228), (222, 238, 255)),
            ItemDef("l_c", 5, 2, "C zászló", "Flag C", (60, 182, 126), (220, 248, 234)),
            ItemDef("l_d", 5, 3, "D zászló", "Flag D", (232, 172, 46), (255, 242, 204)),
            ItemDef("l_e", 5, 4, "E zászló", "Flag E", (148, 106, 218), (236, 224, 255)),
            ItemDef("l_f", 5, 5, "F zászló", "Flag F", (52, 174, 176), (218, 246, 246)),
        ),
    ),
)


def get_item(row: int, index: int) -> ItemDef:
    return CATEGORIES[row].items[index]


def item_name(row: int, index: int, lang: str) -> str:
    it = CATEGORIES[row].items[index]
    return it.name_hu if lang == "hu" else it.name_en


def category_name(row: int, lang: str) -> str:
    cat = CATEGORIES[row]
    return cat.name_hu if lang == "hu" else cat.name_en
