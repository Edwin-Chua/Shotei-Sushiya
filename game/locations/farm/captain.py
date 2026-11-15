"""Captain Hook's farm-jetty appearance; the fishing quest stays in Scene 2."""

from game.locations.fishing.captain import get_captain_texture
from game.shared.world.npc import NPC

JETTY_SPOT = (1370, 300)
TALK_RADIUS = 115
WELCOME = ("Welcome to the farming island, kid! Gather your carrots, onions and corn, "
           "then mill the paddy into rice. The hens have eggs, and the Barn Keeper "
           "could use a hand brushing his cows. Ready to sail to another island?")
READY = ("That's a fine haul, kid! Ready to sail? Choose an island on the map "
         "and I'll take you there.")
SAIL_OPTION, STAY_OPTION = "Choose an island", "Not now"
REQUIRED = {"carrot": 1, "onion": 1, "corn": 1, "processed_rice": 1,
            "eggs": 2, "beef": 1}


def make_captain():
    return NPC(*JETTY_SPOT, name="Captain Hook", voice="captain", lines=(),
               texture=get_captain_texture(), interact_radius=TALK_RADIUS)


def captain_line(inventory):
    return READY if all(getattr(inventory, field) >= count
                        for field, count in REQUIRED.items()) else WELCOME
