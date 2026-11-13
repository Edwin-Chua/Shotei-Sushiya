"""Every kind of kitchen particle. Tune the numbers here."""

from game.locations.kitchen.fx.particles import Preset

STEAM_FRAMES = ("steam_0", "steam_1", "steam_2", "steam_3")
SMOKE_FRAMES = ("smoke_0", "smoke_1", "smoke_2", "smoke_3")

STEAM = Preset(STEAM_FRAMES, life=(1.0, 1.6), speed=(25, 55), spread=18, drag=0.6,
               wind=1.0, fade="inout", opacity=0.75, count=8, jitter=10)
STEAM_JET = Preset(STEAM_FRAMES, life=(0.5, 0.9), speed=(120, 220), spread=12, drag=1.8,
                   wind=1.0, fade="inout", opacity=0.85, count=40, jitter=6)
SMOKE = Preset(SMOKE_FRAMES, life=(1.2, 2.0), speed=(20, 45), spread=25, drag=0.5,
               wind=1.0, fade="inout", opacity=0.7, tint=(170, 160, 150), count=6)
BLACK_SMOKE = Preset(SMOKE_FRAMES, life=(1.2, 2.0), speed=(25, 55), spread=25, drag=0.5,
                     wind=1.0, fade="inout", opacity=0.85, tint=(60, 52, 48), count=6)
OIL_SPLATTER = Preset(("droplet_1",), life=(0.3, 0.5), speed=(140, 260), spread=70,
                      gravity=700, tint=(255, 214, 120), count=10)
JUICE = Preset(("droplet_0", "droplet_1"), animate=False, life=(0.35, 0.6),
               speed=(90, 200), spread=80, gravity=600, tint=(240, 120, 90), count=10)
GRAINS = Preset(("grain_0", "grain_1"), animate=False, life=(0.8, 1.2), speed=(60, 160),
                spread=60, gravity=900, bounce=0.35, count=30)
DICE = Preset(("cube_0",), life=(0.9, 1.3), speed=(80, 180), spread=70, gravity=900,
              bounce=0.3, count=14)
SPARKS = Preset(("spark_0", "spark_1", "spark_2"), animate=False, life=(0.3, 0.6),
                speed=(120, 300), spread=180, gravity=200, drag=1.0,
                tint=(255, 220, 120), additive=True, count=16)
FLAME = Preset(("steam_2", "steam_1", "steam_0"), life=(0.25, 0.45), speed=(60, 140),
               spread=20, tint=(255, 150, 60), additive=True, count=18, jitter=10)
PETALS = Preset(("petal_0", "petal_1"), animate=False, life=(1.5, 2.5), speed=(60, 180),
                spread=180, gravity=60, drag=0.6, wind=0.6, fade="inout", count=24)
HEARTS = Preset(("heart_0",), life=(1.0, 1.5), speed=(40, 90), spread=35, gravity=-20,
                drag=0.5, fade="inout", count=6, jitter=20)
GLINTS = Preset(("glint_0", "glint_1"), animate=False, life=(0.5, 0.9), speed=(5, 20),
                spread=180, additive=True, fade="inout", count=6, jitter=30)
DUST_MOTES = Preset(("mote_0",), life=(2.0, 3.5), speed=(4, 12), spread=180, wind=0.3,
                    fade="inout", opacity=0.6, count=1, jitter=40)
FOAM = Preset(("foam_0", "foam_1"), animate=False, life=(0.5, 0.9), speed=(10, 40),
              spread=60, gravity=120, count=8)

ALL = {
    "steam": STEAM, "steam_jet": STEAM_JET, "smoke": SMOKE, "black_smoke": BLACK_SMOKE,
    "oil_splatter": OIL_SPLATTER, "juice": JUICE, "grains": GRAINS, "dice": DICE,
    "sparks": SPARKS, "flame": FLAME, "petals": PETALS, "hearts": HEARTS,
    "glints": GLINTS, "dust_motes": DUST_MOTES, "foam": FOAM,
}
