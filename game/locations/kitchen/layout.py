"""Where everything is in the painted kitchen.

These positions are read off assets/backgrounds/kitchen.jpg as it lands on
the 1920x1080 canvas. The picture is cover-cropped:
    canvas_x = image_x * 0.703125 - 7
    canvas_y = image_y * 0.703125
"""

import os

from game.app.constants import DATA_DIR

# The walkable floor and its furniture (Backdrop outline format), and the
# small props edited in game with F4 (ColliderLayer format).
OUTLINE_JSON = os.path.join(str(DATA_DIR), "kitchen_outline.json")
OBSTACLES_JSON = os.path.join(str(DATA_DIR), "kitchen_obstacles.json")

# -- the player's boots at 1.5x ----------------------------------------------
# The restaurant's 15 / 9 / 4 box, scaled with the sprite.
FOOT_HALF_WIDTH = 22
FOOT_AHEAD = 13
FOOT_BEHIND = 6

# -- arriving ----------------------------------------------------------------
ENTRANCE_OUTSIDE = (170, 310)    # on the entrance landing, by the stone step
ENTRANCE_INSIDE = (470, 440)     # just past the lantern post, facing the room

# -- stations ----------------------------------------------------------------
# anchor: the prop the camera zooms into. stand: where the boots go to use it.
STATION_ANCHORS = {
    "kama": (852, 754),           # the front kama on the low bench
    "hangiri": (742, 666),        # the front hangiri tub on the rice platform
    "counter": (1200, 573),       # the cutting board on the counter
    "stove_gyudon": (1345, 790),  # second burner from the left
    "stove_fried": (1512, 790),   # fourth burner
}
# The opening of the front hangiri tub, inside its rim, where the seasoned
# rice shows once the hangiri visit is done: (middle x, middle y, half width,
# half height), and how far below the rim the rice lies.
HANGIRI_OPENING = (743, 686, 41, 25)
HANGIRI_RICE_DEPTH = 7
STAND_SPOTS = {
    "kama": (875, 585),
    "hangiri": (650, 575),        # on the grey mat in front of the platform
    "counter": (1200, 620),       # behind the counter, between stove and counter
    "stove_gyudon": (1340, 680),  # on the stove mats
    "stove_fried": (1505, 680),
}

# -- serving -----------------------------------------------------------------
PASS_ANCHOR = (1365, 455)         # the plates at the counter's right-hand end
# Where each finished dish waits at the pass: the nigiri on the clear stretch
# of counter between the knife and the plates, the gyudon and the fried rice
# on the clear end of the counter left of the cutting board. The platter is
# drawn this wide, the bowl and the plate this tall.
PASS_DISHES = {"nigiri": (1320, 516), "gyudon": (1084, 650), "fried_rice": (1036, 674)}
PASS_PLATTER_WIDTH = 78
PASS_BOWL_HEIGHT = 46
PASS_PLATE_HEIGHT = 38
PASS_STAND = (1310, 300)
TABLE_CENTRE = (913, 375)
SERVE_STAND = (760, 518)          # north-west of the table, facing it
DISH_SPOTS = ((821, 435), (913, 375), (1005, 315))   # along the long axis
PARENT_SEATS = {"mum": (999, 446), "dad": (1089, 386)}   # the two cushions

# -- light -------------------------------------------------------------------
LANTERNS = (
    (342, 387),                           # entrance post, lit by hand at dusk
    (57, 657),                            # left wall, by the railing
    (711, 952), (1022, 952), (1128, 952), # back wall
    (511, 990), (1755, 948),              # the neighbours' houses
)
ENTRANCE_LANTERN = LANTERNS[0]
SHOJI_WINDOW = (120, 580, 245, 750)  # left-wall shoji (left, bottom, right, top): sunbeam source

# Every point the boots must be able to reach. Used by
# tools/check_kitchen.py and tests/test_kitchen_layout.py.
WALK_TARGETS = {
    "entrance_outside": ENTRANCE_OUTSIDE,
    "entrance_inside": ENTRANCE_INSIDE,
    **{f"stand_{name}": spot for name, spot in STAND_SPOTS.items()},
    "pass": PASS_STAND,
    "serve": SERVE_STAND,
}

# -- depth: furniture redrawn over the player when he is behind it -----------
# name -> (outline of the piece's own pixels, front line it sorts against).
# Both are canvas pixels with y DOWN, read off the painting.
#
# The outline must hug the object. Any floor pixels inside it are redrawn
# over the player's legs. The front line follows where the object meets the
# floor nearest the viewer. depth.py cuts each outline out of the picture at
# load time.
DEPTH_PIECES = {
    # The plate stack at the right-hand end sticks up past the counter's top
    # edge, so the outline bulges around it.
    "counter": (
        [(1073, 364), (995, 409), (993, 432), (998, 436), (1000, 500), (1380, 786),
         (1452, 730), (1460, 720), (1463, 636), (1462, 631), (1426, 606), (1426, 584),
         (1416, 573), (1383, 572), (1376, 574), (1372, 569)],
        [(1001, 500), (1380, 784), (1452, 730)]),
    # The table's left end follows its leg (x 684-728), which reaches the
    # floor at about (707, 752).
    "table": (
        [(674, 658), (844, 543), (1153, 745), (1132, 844), (974, 936), (712, 756),
         (707, 753), (684, 740), (684, 684), (675, 678)],
        [(712, 752), (972, 934), (1132, 844)]),
    # The painted top edge steps down at a clean 2:1 slope, so the outline
    # runs along it: floor above it would be pasted over the player's head.
    "screen": (
        [(641, 743), (835, 840), (837, 996), (641, 895)],
        [(641, 896), (837, 996)]),
    # The pole, plus the lantern and the arm it hangs from. The lantern is
    # traced closely so only the lantern itself covers the player.
    "lantern_post": (
        [(360, 550), (406, 550), (406, 912), (360, 912), (360, 731), (356, 731),
         (331, 731), (325, 725), (318, 715), (317, 675), (321, 666), (327, 662),
         (336, 659), (337, 651), (330, 648), (329, 646), (360, 617)],
        [(358, 908), (406, 908)]),
    "corner_post": (
        [(279, 820), (311, 820), (311, 966), (279, 966)],
        [(279, 962), (311, 962)]),
    "tub_left": (
        [(406, 786), (418, 771), (455, 765), (492, 771), (504, 786), (504, 858),
         (486, 872), (424, 872), (406, 858)],
        [(406, 868), (504, 868)]),
    "tub_right": (
        [(510, 790), (522, 776), (555, 771), (588, 776), (600, 790), (600, 858),
         (584, 872), (526, 872), (510, 858)],
        [(510, 868), (600, 868)]),
    "stack_bottom": (
        [(892, 972), (902, 962), (942, 962), (952, 972), (952, 1040), (940, 1048),
         (904, 1048), (892, 1040)],
        [(892, 1044), (952, 1044)]),
    "jar_bottom": (
        [(958, 994), (970, 972), (998, 972), (1010, 994), (1010, 1040), (998, 1048),
         (970, 1048), (958, 1040)],
        [(958, 1044), (1010, 1044)]),
    "jar_right_a": (
        [(1104, 920), (1116, 899), (1142, 899), (1154, 920), (1154, 958), (1142, 966),
         (1116, 966), (1104, 958)],
        [(1104, 962), (1154, 962)]),
    "jar_right_b": (
        [(1154, 880), (1166, 859), (1188, 859), (1200, 880), (1200, 932), (1188, 940),
         (1166, 940), (1154, 932)],
        [(1154, 936), (1200, 936)]),
    "stack_right": (
        [(1198, 838), (1208, 828), (1246, 828), (1256, 838), (1256, 902), (1244, 910),
         (1210, 910), (1198, 902)],
        [(1198, 906), (1256, 906)]),
}
