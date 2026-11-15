"""Farm objective selection using the same quest-card renderer as Scene 4."""

from game.locations.kitchen.hud import KitchenHud


def farm_objective(state, *, inside_barn=False, beef_pending=False):
    inventory = state.inventory
    if inside_barn:
        if beef_pending:
            return "Talk to the Barn Keeper to collect your beef"
        if not state.cattle_cared:
            return "Talk to the Barn Keeper and brush both cows"
        return "Head outside to continue gathering ingredients"
    missing = [name for name in ("carrot", "onion", "corn")
               if getattr(inventory, name) < 1]
    if missing:
        return "Grow and harvest: " + ", ".join(missing)
    if inventory.processed_rice < 1:
        return ("Grind paddy into rice at the mill" if inventory.paddy_rice > 0
                else "Plant and harvest paddy in the crop plot")
    if inventory.eggs < 2:
        return f"Collect eggs from the hens ({inventory.eggs}/2)"
    if inventory.beef < 1:
        return "Visit the Barn Keeper and brush both cows"
    return "Talk to Captain Hook and sail home"


class FarmObjective:
    def __init__(self):
        self.card = KitchenHud()

    def update(self, dt, state, **context):
        self.card.update(dt, farm_objective(state, **context), state.inventory)

    def draw(self):
        self.card.draw(None)
