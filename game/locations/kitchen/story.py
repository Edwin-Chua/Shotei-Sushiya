"""Everything the family says in the kitchen.

Lines that name the player use {name}; fields() fills them in for whichever
of the two fishers is playing. Pure Python, no arcade import.
"""

from game.app.constants import DEFAULT_FISHERMAN, FISHERMEN

MUM, DAD = "Mum", "Dad"
# Each parent's Animalese pitch: Mum a little higher than the default
# parent voice, Dad a little lower.
VOICE_PITCHES = {MUM: 1.15, DAD: 0.95}

# -- hints, by stage (hold E at the table) -------------------------------------
HINTS = {
    "rice_kama": (MUM, "Rice first! Grandma always said: start gently, then let it roar... "
                       "and never peek!"),
    "rice_hangiri": (DAD, "Sushi rice wants vinegar and a good fanning - skin-warm, not cold. "
                          "The plain rice goes in the ohitsu to stay warm."),
    "serve": (MUM, "Bring it over! We can't wait!"),
}
# The dishes stage names only the dishes still to cook, and where.
DISH_PLACES = {"nigiri": ("nigiri", "the counter"), "gyudon": ("gyudon", "the stove"),
               "fried_rice": ("fried rice", "the stove")}

# -- reactions while cooking ---------------------------------------------------
LID_BAIT = {1: (MUM, "Just a little peek?"), 2: (DAD, "Is it ready yet? It smells ready!")}
LID_LIFTED = (MUM, "Oops! Grandma would be shaking her head~")
CHARRED = (DAD, "*cough* ...smoky!")

# -- trying to go out once cooking has started (one line per try, in turn) ----
LEAVING = (
    (MUM, "{name}! Where are you going? The rice won't cook itself!"),
    (DAD, "Don't leave us! I've been smelling rice for an hour. I can taste it in my dreams."),
    (MUM, "We're SO hungry~ My tummy is rumbling louder than Dad's snoring!"),
    (DAD, "If you go out now, I'm eating the soy sauce. Straight from the bottle."),
    (MUM, "Nobody leaves this kitchen until we eat! ...Please? Pretty please?"),
    (DAD, "I've started looking at the cushions. They look a bit like mochi..."),
)
# The same, with the feast cooked and waiting.
LEAVING_WITH_FOOD_READY = (
    (DAD, "The feast is RIGHT THERE! Bring it over before I faint!"),
    (MUM, "Food first, adventures later! We're wasting away over here~"),
)

# -- the feast (used when the food is served) -----------------------------------
ITADAKIMASU = ("Itadakimasu!", "Let's eat!")
GOCHISOSAMA = ("Gochisōsama deshita!", "Thank you for the meal!")
# dish -> stars -> (speaker, line)
FEAST_REACTIONS = {
    "nigiri": {3: (MUM, "The rice is perfect - just like Grandma's!"),
               2: (DAD, "Fresh fish, good rice. You've been practising."),
               1: (MUM, "A little lopsided... but made with love. Delicious!")},
    "gyudon": {3: (DAD, "Now THAT is a gyudon. Look at that egg!"),
               2: (MUM, "Sweet, savoury... I could eat two bowls."),
               1: (DAD, "Crispy edges! I, uh, like it crispy.")},
    "fried_rice": {3: (MUM, "Golden and fluffy - I can taste the fire in it!"),
                   2: (DAD, "Smoky and warm. Just what I needed."),
                   1: (MUM, "Rustic! It's the thought that counts.")},
}
# feast rank key -> (speaker, line)
RANK_LINES = {
    "legendary": (DAD, "Legendary. Our {name} is a real chef now."),
    "delicious": (MUM, "What a delicious feast. We're so proud of you."),
    "hearty": (DAD, "A hearty dinner with family - the best kind."),
    "humble": (MUM, "Every meal together is a feast to us."),
}


# -- the player ------------------------------------------------------------------
def player_name(state):
    """Shōtei or Iketei, as in the rest of the game."""
    return FISHERMEN.get(state.character, FISHERMEN[DEFAULT_FISHERMAN])[0]


def player_voice_key(state):
    """The player's voice, chosen as the restaurant chooses it."""
    return "shotei" if state.character == "female" else "player_male"


def pronouns(state):
    """(subject, object, possessive) for the player."""
    return ("she", "her", "her") if state.character == "female" else ("he", "him", "his")


def fields(state):
    """What a line may name: {name}, {they}, {them}, {their}."""
    they, them, their = pronouns(state)
    return {"name": player_name(state), "they": they, "them": them, "their": their}


def say(line, state):
    """A line with the player's details filled in."""
    return line.format(**fields(state))


def dishes_hint(missing):
    """Mum's hint while dishes are left: only the ones still to cook, and
    where they are cooked."""
    if not missing:
        return HINTS["serve"]
    if len(missing) == 1:
        dish, place = DISH_PLACES[missing[0]]
        return MUM, f"Only the {dish} left - it's at {place}!"
    by_place = {}
    for key in missing:
        dish, place = DISH_PLACES[key]
        by_place.setdefault(place, []).append(dish)
    parts = [f"{' and '.join(dishes)} at {place}" for place, dishes in by_place.items()]
    text = ", ".join(parts)
    return MUM, f"{text[0].upper()}{text[1:]} - any order you like!"


def leaving_line(stage, tries):
    """(speaker, line) when the player tries to go out for the `tries`-th
    time (from 0) once cooking has started."""
    lines = LEAVING_WITH_FOOD_READY if stage == "serve" else LEAVING
    return lines[tries % len(lines)]


def hint(stage, missing_dishes=()):
    """(speaker, line) for holding E at the table in this stage, or None."""
    if stage == "dishes":
        return dishes_hint(list(missing_dishes))
    return HINTS.get(stage)
