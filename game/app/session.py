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

    # Collected by kind, for the ingredient checklist and the kitchen, which
    # cooks from these (one of each fish, one of each vegetable). The combined
    # counts above (sushi_fish, vegetables) are kept by the islands as they
    # were. Use add_fish / add_crop.
    salmon: int = 0
    red_tuna: int = 0
    white_tuna: int = 0
    carrot: int = 0
    onion: int = 0
    corn: int = 0

    # Scene 4 (Culinary Preparations & Completed Dishes)
    hangiri_cooled_rice: bool = False
    sashimi_slices: int = 0
    dish_nigiri_sushi: int = 0
    dish_gyudon: int = 0
    dish_fried_rice: int = 0

    # Fishing island species (game.locations.fishing.fish.FISH_SPECIES) that
    # are checklist ingredients, and the field each counts towards.
    FISH_KINDS = {"salmon": "salmon", "tuna": "red_tuna", "white_tuna": "white_tuna"}
    CROP_KINDS = ("carrot", "onion", "corn")

    def add_fish(self, species=None):
        """One fish landed: always a sushi fish, and counted by kind too
        when it is one of the checklist's fish."""
        self.sushi_fish += 1
        kind = self.FISH_KINDS.get(species)
        if kind:
            setattr(self, kind, getattr(self, kind) + 1)

    def add_crop(self, key):
        """A vegetable harvested: counted by kind (the combined `vegetables`
        count is added by the farm itself)."""
        if key in self.CROP_KINDS:
            setattr(self, key, getattr(self, key) + 1)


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
