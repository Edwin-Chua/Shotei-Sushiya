"""Shared in-memory session, passed between views.

Inventory, character choice and quest flags survive scene transitions through
one GameState instance. Scene-local timers, sprites and crop plots stay with
the owning view; this module does not implement disk saves."""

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

    # Which island the player is on: a key of game.app.travel.ISLANDS
    # ("home", "fishing", "farming"). Set by travel_to() on arrival.
    island: str = "home"

    # Scene 2 & 3 Island Progression
    captain_met: bool = False       # Heard Captain Hook ask for a Mythical Fish
    captain_unlocked: bool = False  # Traded ticket with Captain Hook
    cattle_cared: bool = False      # Fed and brushed cattle for Barn Keeper

    # Full Inventory
    inventory: Inventory = field(default_factory=Inventory)

    # Audio Settings
    music_volume: float = 0.7
    sfx_volume: float = 0.8
