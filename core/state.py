"""
Shared game state, carried between scenes.

Per docs/project_structure.md ss4.2: a single dataclass instance passed
through all scenes, carrying complete inventory, story flags, and cooking
stages. This is the one real GameState for the project going forward.

The menu screens migrated in this task (TitleScene/SettingsScene/
GuideScene) only touch state.music_volume and state.sfx_volume; every
other field exists for scenes that have not been migrated yet.
"""

from dataclasses import dataclass, field


@dataclass
class Inventory:
    # Scene 2 (Momoshima Fishing Island)
    sushi_fish: int = 0         # Standard catch for the sushi counter
    mythical_fish: int = 0      # Rare rainbow fish traded to Captain Hook
    boat_ticket: bool = False   # Ticket received from Captain Hook

    # Scene 3 (Farming Island)
    paddy_rice: int = 0         # Raw harvested paddy
    processed_rice: int = 0     # Processed rice from the station
    vegetables: int = 0         # Harvested farm vegetables
    eggs: int = 0               # Collected from the chicken coop
    beef: int = 0               # Reward from the barn keeper

    # Scene 4 (Culinary Preparations & Completed Dishes)
    hangiri_cooled_rice: bool = False
    sashimi_slices: int = 0
    dish_nigiri_sushi: int = 0
    dish_gyudon: int = 0
    dish_fried_rice: int = 0


@dataclass
class GameState:
    character: str = "female"       # 'female' (Shōtei) or 'male'
    day: int = 1

    # Scene 1 Story Progression
    has_letter: bool = False        # Received family letter
    has_map: bool = False           # Received archipelago map
    has_menu: bool = False          # Received recipe checklist

    # Scene 2 & 3 Island Progression
    captain_unlocked: bool = False  # Traded ticket with Captain Hook
    cattle_cared: bool = False      # Fed and brushed cattle for Barn Keeper

    # Full Inventory
    inventory: Inventory = field(default_factory=Inventory)

    # Audio Settings
    music_volume: float = 0.7
    sfx_volume: float = 0.8
