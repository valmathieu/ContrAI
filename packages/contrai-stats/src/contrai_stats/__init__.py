"""Corpus statistics and report plates for ContrAI game records.

Public API — consumers write ``from contrai_stats import side_rounds,
Catalog, …`` without knowing the internal module layout.
"""

from .facts import (
    CARD_POINTS_CAP,
    GAME_LINE_FIELDS,
    HEIGHT_BINS,
    OPENING_BINS,
    SLAM_BIN,
    GameLine,
    Opening,
    Played,
    SideRound,
    game_line,
    height_bin,
    opening_bin,
    precisions,
    side_round,
    side_rounds,
)
from .selection import (
    Catalog,
    CatalogGame,
    DuoGame,
    Player,
    PlayerLookupError,
)

__all__ = [
    # facts
    "CARD_POINTS_CAP",
    "GAME_LINE_FIELDS",
    "HEIGHT_BINS",
    "OPENING_BINS",
    "SLAM_BIN",
    "GameLine",
    "Opening",
    "Played",
    "SideRound",
    "game_line",
    "height_bin",
    "opening_bin",
    "precisions",
    "side_round",
    "side_rounds",
    # selection
    "Catalog",
    "CatalogGame",
    "DuoGame",
    "Player",
    "PlayerLookupError",
]
