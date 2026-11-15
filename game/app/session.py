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
    eggs: int = 0               # Collected from the chicken coop
    beef: int = 0               # Reward from the barn keeper

    # Specific fish stock is shared by the checklist and kitchen.
    # The fishing island also maintains its existing sushi_fish total.
    salmon: int = 0
    red_tuna: int = 0
    white_tuna: int = 0
    # Actual vegetable stock: harvesting adds here and cooking consumes here.
    carrot: int = 0
    onion: int = 0
    corn: int = 0

    # Every fish landed, by species (game.locations.fishing.fish's names):
    # the record the ingredient checklist lists as "Fish caught". Only ever
    # added to - cooking uses the stock above, not this.
    fish_caught: dict = field(default_factory=dict)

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
        """One fish landed: always a sushi fish, logged by species in
        fish_caught, and counted by kind too when it is one of the
        checklist's fish."""
        self.sushi_fish += 1
        if species:
            self.fish_caught[species] = self.fish_caught.get(species, 0) + 1
        kind = self.FISH_KINDS.get(species)
        if kind:
            setattr(self, kind, getattr(self, kind) + 1)

    def add_crop(self, key):
        """Record one harvested crop, including raw paddy."""
        kind = "paddy_rice" if key == "paddy" else key
        if key != "paddy" and key not in self.CROP_KINDS:
            raise ValueError(f"Unknown crop: {key}")
        setattr(self, kind, getattr(self, kind) + 1)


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
    cattle_cared: bool = False      # Brushed both cows for Barn Keeper

    # Full Inventory
    inventory: Inventory = field(default_factory=Inventory)

    # Audio Settings
    music_volume: float = 0.7
    sfx_volume: float = 0.8
