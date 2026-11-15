# Shōtei Sushiya — Project Structure & Architecture Guide

## 1. Project Overview & Objectives

* **Coursework:** CT029-3-2 Imaging and Special Effects Group Assignment (Level 2, APU 2026)
* **Weightage:** 60% of total module grade
* **Framework / Engine:** Python Arcade (Graphics & Engine) + Pillow (Image Processing)
* **Team Structure:** 4 members (Each member is strictly responsible for 1 distinct interactive scene)
* **Theme:** Interactive Dining Experience (*Shōtei Sushiya*)

### Narrative Premise
Far away on a tranquil island, **Shōtei** runs her beloved little restaurant, **"Shōtei Sushiya"**. One morning, a postman arrives by boat delivering a surprise letter from her family announcing an upcoming visit: *"Make sure you prepare plenty of delicious food for us!"* Accompanying the letter is a package containing an archipelago map and a culinary checklist of essential ingredients.

To welcome her parents with an unforgettable feast (**Nigiri Sushi**, **Gyudon**, and **Golden Fried Rice**), Shōtei embarks on an island-hopping adventure across **Momoshima Fishing Island**, the **Farming Island**, and back home to her **Restaurant Kitchen**.

---

## 2. Scene Allocation & Planned Workload

Each member owns one location package. The table below describes the planned coursework scope; it is not a completion checklist. Current implementation status is listed in section 3.

| Scene | Member | Story Beat | Core Gameplay Mechanics | Special Effects (Visual & Audio) |
| :--- | :--- | :--- | :--- | :--- |
| **Scene 1: Home Restaurant (Adventure Opening)** | Member 1 | **The Call to Adventure:** Shōtei is at her restaurant. A postman arrives at the shore by boat, delivers the parents' letter, island map, and ingredient checklist parcel. | • Top-down restaurant & dock navigation<br>• Postman boat arrival animation<br>• Letter opening & parcel unboxing popup UI<br>• Quest journal initialization | • Warm morning restaurant lighting & window sunbeams<br>• Water ripples around postman's docking boat<br>• UI parcel pop/unfold scale animations<br>• Typewriter dialogue audio + Shōtei/Postman Animalese voice blips |
| **Scene 2: Momoshima Island (Fishing & Dock Captain)** | Member 2 | **The Seafood Harvest:** Shōtei arrives at Momoshima Island. Captain Hook demands the rare rainbow "Mythical Fish" in exchange for a travel ticket. | • Shoreline exploration & rod casting<br>• Fishing choice: Manual aiming vs. Random shallows<br>• Hook minigame: Catch or Run (release)<br>• Netting minigame: 5 swing attempts to secure catch<br>• Trade Mythical Fish $\rightarrow$ Boat Ticket with Captain Hook | • Dynamic ocean wave crests, foam, and surf lines<br>• Mythical Fish rainbow shimmering shader/palette effect<br>• Water splashes, bite alert ripples, sand step particles<br>• Reel tension audio, splash sounds & Captain Hook deep voice blips |
| **Scene 3: Farming Island (Agriculture & Livestock)** | Member 3 | **The Land's Bounty:** Shōtei arrives by boat at the farm jetty to collect rice, vegetables, eggs, and fresh beef. | • Farmland seed planting & crop growth timer<br>• Sickle vegetable harvesting<br>• Rice station: input paddy $\rightarrow$ output processed rice<br>• Chicken coop egg gathering<br>• Barn Keeper quest: brush both cows $\rightarrow$ rewarded with Fresh Beef | • Falling leaf / wind breeze environmental particles<br>• Crop growth animation & soil dust puffs<br>• Machine spinning/grinding visual effect for rice station<br>• Chicken clucking, cattle mooing & sickle swish audio FX |
| **Scene 4: Kitchen Preparation & Feast (The Culmination)** | Member 4 | **The Homecoming Feast:** Shōtei returns to her restaurant kitchen to cook 3 signature dishes and serve her visiting parents. | • **Foundation:** Boil rice in traditional Kama pot $\rightarrow$ transfer to Hangiri tub $\rightarrow$ fan cooling minigame<br>• **Dish 1 (Nigiri Sushi):** Cutting board sashimi slicing $\rightarrow$ hand-moulding over rice<br>• **Dish 2 (Gyudon):** Sizzle beef in pan $\rightarrow$ crack egg $\rightarrow$ bowl plating<br>• **Dish 3 (Fried Rice):** Wok toss egg, vegetables & rice<br>• Serve completed dishes to parents | • Cutting board knife slash trails & fluid splatter particles<br>• Realistic steam rising from Kama pot & Hangiri tub<br>• Hot pan sizzling smoke & simmering heat distortion<br>• Sizzling, chopping, fan whoosh audio & victory dining fanfare |

---

## 3. Current implementation status

This guide describes the code that exists in the repository after the feature/location reorganization.

| Area | Current state |
| --- | --- |
| Front screens | Title, character selection, settings, guide, and About are implemented. |
| Restaurant / Scene 1 | Opening story, postman delivery, documents, player exploration, effects, and departure interaction are implemented. Scene 1 remains in progress. |
| Fishing / Scene 2 | `FishIslandScene` is implemented, ported from the fishing prototype (`run.py`): island walking on the painted shoreline mask, fishing blind from the shore or hooking a visible fish with the rod out, both only as far out as the line reaches (`CAST_REACH`, 280 px from the boots; further out, or away from the shore, the player is told it is too far, and inland the float hangs off the rod) - the fish sheet's nine species and a white tuna drawn on its own (`items/fish/white_tuna.png`), all ten kinds and at least one mythical (rainbow) fish always in the water (hooking the last of any of them puts another in), the iris into the `CatchingScene` encounter (Punch / Catch / Run, the player drawn there at twice the island's size; Punch, or X mashed, lands a hit - a flash and a big X drawn in code (`punch.py`), a screen shake, the fish knocked back, `Punch Sound Effect.mp3` - and, like the net's swings, each punch stuns it by chance (`STUN_CHANCE` 0.3, a mythical fish's `MYTHICAL_STUN_CHANCE` 0.2) and the fifth always does (`MAX_PUNCHES`): it wobbles under circling stars and the net cannot miss it; a miss on a fish not yet stunned starts the punching over; stunning is optional, and `stun.mp3` plays at the stun once it is added), sixteen fish in the sea, and the rod's sound as it comes out (`fishing_rod_taking_out.mp3`). The sea washes in under the island's music (`Sea Waves - Sound Effect.mp3`, looped about 6.5 dB under it and on the Music slider with it), the swell's crests are solid white and only ever over open water (never the jetty, the pier or the sand), and the wind (`wind.py`) sways the palms' crowns and the beach grass - cut out of the painting, the picture patched underneath, and bent strip by strip by whole pixels - with a gust every few seconds that bends them further and blows leaves off the palms; F5 stills it with the other effects. Landed fish go to the shared inventory: a rainbow one to `mythical_fish`, any other through `Inventory.add_fish()` to `sushi_fish`, and the checklist's three by kind too (`salmon`, `red_tuna` for the sheet's tuna, `white_tuna`). The restaurant's travel map sails here. Captain Hook stands on the jetty in front of the boat shed (`captain.py`, cut from his sprite sheet: standing and walking each way, turning to the player, and sailing his boat): holding E by him plays the proposal's storyboard (Enter or a left click moves each line on) - his request for a Mythical Fish, the narration once one is landed, and the trade for the boat ticket (`state.inventory.boat_ticket`, `state.captain_met` / `captain_unlocked`). After the trade, holding E by him opens his chart - the shared travel map, as at the restaurant's dock - and once an island is picked and "Set sail" said, the two of them walk down the gangplank into his boat moored below the jetty (whichever stands nearer goes first), and his own boat sails the player from his jetty to that island (`ferry.py`). Catching is the netting minigame (`net.py`): each Catch swings the net, which can miss, and after five misses the fish gets away; the player is not shown how many swings are left. An objective card (`objective.py`, the restaurant's design) leads through the trade, then the three fish the kitchen slices (a salmon, a red tuna and a white tuna), then his boat. Shift with WASD runs (as in every walking scene), footsteps sound of wood on the pier and the jetty (`walking_on_wood.mp3`, over the backdrop's `PLANKS`, which also cover the gangplank and the boat's deck) and of sand on the beach (`walking_on_sand.mp3`), and M / Tab/I open the map (view only) and the ingredient checklist. A fish storage button under the objective card (`storage.py`, showing the crate of fish cut out of the jetty in the painting) opens the record of every fish landed, by kind and number (`Inventory.fish_caught`) - mythical catches listed apart, by kind, in their rainbow sheen, and kept after the trade; any click or Escape puts it away. Every boat to or from the island ties up at the captain's jetty (`sailing.DOCKS["fishing"]`), and the player lands at the head of its gangplank (`ferry.LANDING`). The island's name, "Momoshima Island" (`ISLAND_TITLE` in `shapes.py`), is drawn across the top of it and of the catching scene, the way the farm draws its own (`draw_location_title`). The palms block the boots, trunk and leaves alike: the leaves are read off the painting in `backdrop.py`. The island uses the shared keycap hint bar and has developer keys F1-F6. Its painting (`island.jpeg`) also backs the front screens and is copied onto the archipelago map; after repainting it, `python tools/map_fishing_island.py` redraws the map's copy. |
| Farm / Scene 3 | Exploration, poultry/egg collection, crops, rice mill, and barn interior are implemented and accessible with the developer launcher. The Barn Keeper offers a brushing minigame (`cow_care.py`): brush both cows to earn one beef. This is not yet connected through Scene 2. |
| Kitchen / Scene 4 | Phases 01–12 and 15 are built and reachable with `python -m dev.run_kitchen` (`--stage` starts part-way through, `--station` opens a station panel directly). The walkable painted kitchen has floor and furniture collision, the player at 1.5x and depth pieces. Its stations zoom into close-up panels that score 1–3 stars. They are played in cooking order (rice, then the three dishes in any order, then dusk) with an objective and a dish tracker; Tab opens the ingredient checklist. Ingredients come from and go back to the shared inventory (the kitchen never tops it up; only the developer launcher does); Tab opens the checklist. Pixel particles and juice (F5) and a shader layer (F6: heat haze, bloom, grade, panel blur) are in. The kama is the first real station: pour rice and water, follow the "choro-choro, pappa" heat rhyme, then resist lifting the lid. The hangiri follows: carry the rice into the hangiri and the ohitsu without spilling, season it, and fan it to skin-warm while the steam blows sideways; "Rice ready!" then opens the dishes. At the cutting counter each fish is cut from whole to block to slices by swiping the knife along dashed lines, then pressed onto rice on the beat of approach rings into nigiri; the platter waits at the pass. At the gyudon stove three slices of beef brown in the pan and are flipped before they char, the sauce hits the pan in a burst of steam, an egg is cracked on a sweeping needle and sets from clear to white, and the pan is tipped into a bowl of rice; the gyudon waits steaming at the pass. At the fried-rice stove the ingredients go in by the recipe card (the vegetables burst into dice), then the pan is tossed to a taiko beat played on the game's own clock: good tosses turn the rice golden and Perfect ones throw up a flare of flame. Mum and Dad sit at the dining table: they react to the kitchen through its event bus (hearts, notes, the kama temptations, a cough at charred beef) and give the stage's hint when E is held near them; once cooking has started they call the player back from the door, so the evening is not lost by walking out. With all three dishes done the player picks the feast up from the pass on a tray and serves it at the table: the meal plays by itself ("Itadakimasu!", the parents taste each dish and react to its stars, the Happiness meter fills), then a scorecard stamps the Feast Rank, turns over the four badges and ends with Finish, back to the title (the game is played once through, with no replaying the kitchen on its own); the intro, the dusk lighting and lanterns, the music crossfades, the credits and phases 19–20 were dropped. The approved design, asset and audio request lists, and the build plan are in [`docs/kitchen/`](kitchen/README.md). |
| Persistence | One in-memory `GameState` carries inventory and flags between views. Disk saves and restoration of local crop/story progress are not implemented. |

## 4. Directory layout

Code is organized by reusable feature and location. Package directories contain `__init__.py`; these are omitted below for readability.

```text
Shotei-Sushiya/
├── main.py                         # Normal game launcher
├── pyproject.toml                  # Project dependencies / uv configuration
├── uv.lock
├── requirements.txt
├── game/
│   ├── gameplay.py                 # Shared interactive-view setup
│   ├── app/
│   │   ├── window.py               # GameWindow, fullscreen, mouse conversion
│   │   ├── render.py               # Virtual canvas camera helpers
│   │   ├── navigation.py           # Settings/guide/title navigation
│   │   ├── travel.py               # Islands, their scenes and arrival spots; travel_to()
│   │   ├── session.py              # GameState and Inventory
│   │   └── constants.py            # Project paths, display, palette, assets
│   ├── shared/
│   │   ├── player/
│   │   │   ├── character.py        # DirectionalCharacter movement/animation
│   │   │   ├── controls.py         # WASD, actions, held-E bookkeeping
│   │   │   └── art.py              # Sheet extraction, poses, texture cache
│   │   ├── dialogue/
│   │   │   ├── box.py              # Typewriter, speaker, choice presentation
│   │   │   └── voice.py            # Character voices and WAV cache
│   │   ├── pause/menu.py           # PauseOverlay with navigation callbacks
│   │   ├── journal/documents.py    # Letter, map, ingredient checklist
│   │   ├── journal/letter_art.py   # Pixel-art letter paper built with Pillow
│   │   ├── journal/hotkeys.py      # M map / Tab-I checklist for any location (Journal)
│   │   ├── world/
│   │   │   ├── backdrop.py         # Generic map masks and animated surf
│   │   │   ├── collision.py        # Collider types and JSON obstacle layers
│   │   │   ├── overlays.py         # Foreground artwork and depth ordering
│   │   │   └── npc.py              # Generic NPC entity
│   │   ├── widgets/
│   │   │   ├── menu.py             # Menu buttons, labels, plain footer, farm sky/ground
│   │   │   ├── collection.py       # Item collection banner
│   │   │   ├── panel.py            # Rounded panels, pills and keycaps (UI style)
│   │   │   ├── hints.py            # In-game control hints drawn as keycaps
│   │   │   └── sparkle.py
│   │   ├── text.py                 # Game font (Fredoka), outlined text, location titles
│   │   ├── interaction.py          # HoldPrompt, shared by NPCs/doors/stations
│   │   ├── art.py                  # Generic textures and image-mask helpers
│   │   ├── audio.py                # Music, one-shot and looping effects
│   │   ├── animation.py            # Clip and ActionSet
│   │   └── particles.py            # ParticleField and RippleField
│   ├── screens/
│   │   ├── base.py                 # FrontScene
│   │   ├── background.py           # Front-screen island background
│   │   ├── title.py
│   │   ├── character_select.py
│   │   ├── settings.py
│   │   ├── settings_art.py         # Runtime settings-sprite preparation
│   │   ├── guide.py
│   │   ├── about.py
│   │   ├── sailing.py           # Sailing cutscene between islands
│   │   ├── doorway.py           # Circle transition through a door (restaurant <-> kitchen)
│   │   ├── card_art.py          # Pre-painted About and character-select cards (Pillow)
│   │   ├── showcase.py          # Wood-and-brass frame art, used by the kitchen panels
│   └── locations/
│       ├── restaurant/
│       │   ├── scene.py            # Restaurant lifecycle, story orchestration,
│       │   │                       # delivery movement, effects, interactions
│       │   ├── story.py            # Dialogue and document beat definitions
│       │   ├── art.py              # Postman, boat, waterfall sheet slicing
│       │   ├── lighting.py         # Morning wash and moving sunbeams
│       │   └── backdrop.py         # Restaurant terrain configuration and wave settings
│       ├── fishing/
│       │   ├── scene.py            # FishIslandScene: walking, casting, shoal,
│       │   │                       # inventory and catch log on landing a fish
│       │   ├── catching.py         # CatchingScene: Punch (stun) / Catch (up to 5 net swings) / Run
│       │   ├── punch.py            # A punch's flash and X mark, a stunned fish's stars
│       │   ├── captain.py          # Captain Hook: sprite sheet cut-out, lines, ticket
│       │   ├── ferry.py            # His chart, the walk aboard, and his boat sailing
│       │   ├── fish.py             # Fish sheet cutting, the white tuna, the sheen
│       │   ├── net.py              # Catching net: swing drawings cut from their sheet
│       │   ├── objective.py        # Objective card, top-left, as in the restaurant
│       │   ├── waves.py            # Wave crests drifting over the sea
│       │   ├── wind.py             # Palms and grass swaying, gusts, blown leaves
│       │   ├── storage.py          # Fish storage button and the catch record
│       │   ├── shapes.py           # Island title; fallback sky's sun and cloud
│       │   ├── transitions.py      # Fade and Iris screen hand-overs
│       │   └── backdrop.py         # Island map, obstacles and start point
│       ├── farm/
│       │   ├── scene.py            # Farm lifecycle and interaction coordination
│       │   ├── barn.py             # Barn interior view
│       │   ├── farming.py          # Crop state, growth, planting and harvest
│       │   ├── animals.py          # Wandering poultry and egg cooldowns
│       │   ├── barn_keeper.py       # Barn Keeper NPC: cattle-care quest, one-shot brushing reward
│       │   ├── colliders.py        # Farm-specific footprints/interaction zones
│       │   ├── backdrop.py         # Farm terrain configuration
│       │   └── art.py              # Egg collection artwork
│       └── kitchen/                # Scene 4 - plan in docs/kitchen/
│           ├── scene.py            # KitchenScene: walking, collision, depth, F1/F4, pause
│           ├── layout.py           # Map points and depth-piece outlines (pure data)
│           ├── geometry.py         # y-up/y-down flips, polygons, front lines (pure)
│           ├── backdrop.py         # KitchenBackdrop: kitchen.jpg + floor outline
│           ├── depth.py            # Furniture pieces cut from the painting, line-sorted
│           ├── character.py        # KitchenCharacter: the shared player at 1.5x
│           ├── art.py              # Image manifest with stand-ins (props, close-up backdrops)
│           ├── camera.py           # World camera that zooms in on an open station
│           ├── panel.py            # Station panel drawing: frame, bands, ghost hand, stars
│           ├── events.py           # Small event bus (stations announce, others listen)
│           ├── scoring.py          # StepResult, dish stars, feast rank, badges
│           ├── progress.py         # Cooking order (stages) and the Pantry on the shared inventory
│           ├── story.py            # Everything the family says, for either player (pure)
│           ├── parents.py          # Mum and Dad at the table: frames, reactions to events, hints
│           ├── bubbles.py          # Speech bubbles and emotes over the parents
│           ├── feast.py            # The tray, the meal at the table and the Happiness meter
│           ├── scorecard.py        # Dish stars, Happiness, the rank stamp, badges, Finish
│           ├── rhythm.py           # The beat clock for the fried rice's toss: drums and judging (pure)
│           ├── hud.py              # Objective, dish tracker, rice left, pantry strip
│           ├── banner.py           # "Gyudon complete!" banner (subclass of CollectionPopup)
│           ├── presenter.py        # F5 effects, F6 shaders, F7 next station, F8 finish step
│           ├── post.py             # Shaders: heat shimmer, glow, colour grade, panel blur
│           ├── particle_art.py     # Particle pixel art drawn in code (pure)
│           ├── fire.py             # Gas-flame fire simulation, a "Doom fire" automaton (pure)
│           ├── sounds.py           # Kitchen sounds and music by name, with stand-ins for missing files
│           ├── fx/                 # Effects: particles, pixel fire, slash trail, shake/freeze/pop text, F5 switch
│           └── stations/
│               ├── base.py         # Step and StationPanel timing (no drawing)
│               ├── kama.py         # Kama: pour, the heat rhyme, the rest and the reveal
│               ├── kama_rules.py   # Kama water, heat and rest scoring (pure)
│               ├── hangiri.py      # Hangiri: split the rice, season it and fan it
│               ├── hangiri_rules.py  # Hangiri split, vinegar and fan scoring (pure)
│               ├── counter.py      # Cutting counter: slicing the fish, moulding the nigiri
│               ├── counter_rules.py  # Swipe judging, cut lines, approach rings and scoring (pure)
│               ├── gyudon.py       # Gyudon stove: sear and flip the beef, crack the egg, tip it into the bowl
│               ├── gyudon_rules.py # Beef doneness, the egg needle and the pan tilt (pure)
│               ├── fried_rice.py   # Fried-rice stove: add the ingredients in order, toss on the beat
│               └── fried_rice_rules.py  # Adding order, toss scoring and golden progress (pure)
├── dev/
│   ├── collider_editor.py          # F4 editor used by restaurant and farm
│   ├── run_farm.py                 # Direct farm launcher
│   ├── run_fishing.py              # Direct fishing island launcher
│   ├── run_travel.py               # Sailing cutscene test (default Scene 1 -> farm)
│   ├── scene1_lab.py               # Scene 1 with every visual effect on a switch
│   └── run_kitchen.py              # Direct kitchen launcher (seeded pantry, --stage, --station, --male)
├── tools/
│   ├── slice_settings_sheet.py     # CLI wrapper around settings_art
│   ├── farm_grid.py                # Map reference grid
│   ├── match_overlays.py           # Overlay matching utility
│   ├── check_overlay.py            # Overlay alignment previews
│   ├── map_fishing_island.py       # Redraws Momoshima on the archipelago map
│   ├── check_scene1_cleanup.py     # Before/after Scene 1 regression snapshot
│   ├── check_about.py              # About navigation and render checks
│   ├── check_gameplay.py           # Cross-screen/location navigation checks
│   ├── check_kitchen.py            # Kitchen checks and previews, one function per phase
│   ├── kitchen_practice.py         # Practice station the checks use to test the station framework
│   └── make_kitchen_fx_textures.py # Writes assets/effects/kitchen/particles.png (stdlib only)
├── tests/
│   ├── test_architecture.py        # Imports, boundaries, paths, session isolation
│   ├── test_kitchen_layout.py      # Kitchen floor, reachability and depth data (no window)
│   ├── test_kitchen_stations.py    # Station timing, step results, event bus (no window)
│   ├── test_kitchen_steps.py       # Every station's rules and scoring (no window)
│   ├── test_kitchen_fire.py        # Gas-flame fire simulation (no window)
│   ├── test_kitchen_sounds.py      # Every kitchen sound played has an entry in sounds.py
│   ├── test_kitchen_rhythm.py      # Beat times, judging windows, misses, combo, pausing (no window)
│   ├── test_kitchen_story.py       # Every line formats for both players; hints by stage (no window)
│   └── test_kitchen_progress.py    # Kitchen scoring, cooking order, pantry (no window)
├── assets/                        # Authored media and saved level data
│   ├── audio/
│   ├── sound_effect/
│   ├── backgrounds/
│   ├── characters/
│   ├── effects/
│   ├── items/
│   ├── fonts/
│   └── data/
├── generated_assets/              # Ignored runtime caches and check previews
└── docs/
    ├── project_structure.md        # This architecture/ownership guide
    ├── gameplay_mechanics.md       # Detailed rendering and gameplay notes
    ├── kitchen/                    # Scene 4 design: proposal, asset/audio lists, build phases
    └── Scene1_Req.md               # Restaurant requirements
```

Existing media filenames and collision JSON paths are retained. Code packages and media directories do not need identical layouts: assets are already grouped by media type and referenced by path constants. Generated files remain outside source packages.

The fishing backdrop's obstacles and start point were measured on the prototype's 960x620 window and are converted onto the 1920x1080 canvas (see the note in `game/locations/fishing/backdrop.py`); the same painting also serves as the front screens' artwork. Distances measured against the painting (shore reach, swell drift, fish speed) are the prototype's values times 1.74, the painting's zoom between the two; sprite sizes are unchanged, matching the shared character.

Some of the fishing prototype's media is in `assets/` although nothing loads it yet, ready for the parts of Scene 2 still to be built: a welcome and credits poster (`backgrounds/banner.png`), the prototype's `audio/lobby.mp3`, and a sound effect in `sound_effect/` (`banner_transition`).

## 5. Ownership and dependency rules

- **`app/`** owns application setup, navigation, settings/path constants, and the shared session.
- **`shared/`** owns mechanics or interface components that can serve multiple locations. It may use `app.constants` and session data, but must not import a particular location, screen, tool, or development module.
- **`screens/`** owns title/settings/guide/About and character selection. `FrontScene` supplies their common backdrop, music, canvas, and menu behavior.
- **`locations/<name>/`** owns that location's rules, story, map configuration, and artwork preparation. A farm feature belongs here even if its implementation is generic enough to be reused later.
- **`dev/`** contains the direct farm launcher and collider editor. The restaurant and farm explicitly import the editor to preserve F4 functionality.
- **`tools/`** contains command-line utilities and graphics checks. Runtime code does not import these scripts; settings artwork generation lives in `screens/settings_art.py` and has a CLI wrapper.

Keep package `__init__.py` files lightweight. Import from the owning module rather than building large re-export files. Avoid circular imports; navigation uses deferred imports when it opens a destination screen.

### Player, dialogue and pause

All interactive views inherit `GameplayScene`. It creates the session reference, `PlayerControls`, elapsed clock, and `PauseOverlay`, and handles key releases. It connects pause actions to `app/navigation.py` callbacks so the reusable pause widget does not import screens.

The base deliberately does not take over each scene's update loop. Locations still decide when to advance timers, animate the environment, move the player, and stop activity audio. Restaurant, farm, and barn use the same player implementation and texture cache; each creates its own character sprite and provides its own spawn/collision rules.

`DialogueBox` owns presentation, typing, and choices. `voice.py` owns speech playback. Location code owns dialogue sequences, rewards, cancellation and story progression; restaurant story text remains in `restaurant/story.py`. A universal conversation runner has not been introduced.

Input is offered to the active document/dialogue or local mode first, then the editor/pause overlay, then normal gameplay. Escape closes the active modal before it opens pause. Preserve each location's current precedence when adding features. The scene gates simulation while paused; music/UI can continue according to existing behavior. Key releases always reach shared controls, including while a modal is open.

Current controls: WASD walks, Space hops (to the sound of a hop, `hopping.mp3`, played by the shared character's `jump()` in every scene), and holding E drives interaction prompts. Q toggles the rod in views that enable it. Shift held with WASD runs in every walking scene (`PlayerControls.running`, handed to `DirectionalCharacter.walk(..., running=)`). On the fishing island, clicking the sea from the shore offers a blind cast, and clicking a fish with the rod out hooks it - either only within the line's reach of the player (anything further is too far); holding E by Captain Hook on the jetty talks to him. M and Tab/I open the map/checklist after receipt, in Scene 1, on the fishing island, the farm and the barn (the map's pin shows the island the player is on; on the fishing island the map does not sail); once the player can travel (in Scene 1, after the delivery story), the map opens in travel mode: click an island to sail there. F4 edits colliders and F1 shows the terrain mask in restaurant/farm/kitchen and on the fishing island, which also has F2 (a mythical fish nearby), F3 (colliders), F5 (effects off) and F6 (object labels); its F4 edits save to `assets/data/fishing_obstacles.json`. F11 or Alt+Enter toggles fullscreen globally. The Controls guide (Guide in the pause menu) lists only the controls of the scene it was opened from - a row shows only if that scene's hint bar (`FOOTER`) lists its key, so the fishing rod appears on the fishing island alone - and everything when opened from the title screen.

### State ownership

Pass the same `GameState` object to the next view. It holds character choice, day, delivery flags, quest flags, inventory, and preference fields. Current Settings sliders update the shared audio managers; the preference fields are not a disk-save system.

Keep sprites, active dialogue, boat timers, particles and held keys local to their owning scene/component. The existing farm-to-barn return creates a new farm view: inventory survives through `GameState`, but crop/local animation state is not restored. Persistent revisits need explicit location-state data as a separate feature; this structural refactor does not introduce it.

## 6. Adding or changing a location

1. Put the view in `game/locations/<name>/scene.py`, inheriting `GameplayScene`.
2. Keep story content and map/art configuration alongside it. Extract a component when it has an independent responsibility; avoid files that merely hold arbitrary chunks of a scene.
3. Use `shared.player` and `shared.dialogue` rather than copying movement or textbox code. Feed key presses to the active modal first, and draw pause last.
4. Use the inherited session and controls. Preserve current freeze/audio behavior in the update loop and stop owned looping effects when leaving the view.
5. Pass `self.state` during travel. Islands are listed in `game/app/travel.py` (`ISLANDS`): `travel_to(scene, key)` plays the sailing cutscene and then constructs the destination's scene with the shared state. An island whose module is missing shows as closed on the travel map.
6. Add a developer launcher if needed, then exercise normal transitions and pause/settings return before integration.

Restaurant delivery/effects and farm station orchestration remain in their scene classes. They can be extracted into owned components incrementally as those mechanics change; the folder migration does not claim those classes are fully decomposed.

## 7. Running and verifying

Run commands from the repository root with the project environment activated (or prefix Python commands with `uv run`). On Windows the existing interpreter is `.venv\Scripts\python.exe`.

```powershell
python main.py
python -m dev.run_fishing
python -m dev.run_farm
python -m dev.run_kitchen          # --stage dishes / --station gyudon / --male
python -m dev.run_travel           # sail to the farm (or: fishing, home, --from)

python -m unittest discover -s tests -v
python tools/check_gameplay.py
python tools/check_about.py
python tools/check_kitchen.py      # previews in generated_assets/kitchen-preview/
```

Before another behavior-preserving refactor, capture a fresh baseline, then compare after editing:

```powershell
python tools/check_scene1_cleanup.py --baseline
# Make the intended changes, then:
python tools/check_scene1_cleanup.py
```

The baseline records restaurant/farm collision arrays, saved Scene 1 collision files, and both character story variants. It also exercises rendering, delivery cancellation/resumption, and idempotent document receipt. Graphics checks require a working desktop/OpenGL context and may play game audio; they do not start the interactive event loop indefinitely.

Generated previews are in `generated_assets/about-preview/` and `generated_assets/architecture-preview/`. A check passing verifies the paths it exercises, not every gameplay outcome or future scene integration.

## 8. Migration reference

| Previous location | Current owner |
| --- | --- |
| `main.py:GameWindow` | `game/app/window.py` |
| `core/state.py` | `game/app/session.py` |
| `core/constants.py`, `core/render.py` | `game/app/constants.py`, `game/app/render.py` |
| `core/player.py` | `game/shared/player/character.py` and `art.py` |
| `core/controls.py` | `game/shared/player/controls.py` |
| `core/voice.py`, `ui/dialogue_box.py` | `game/shared/dialogue/`; HoldPrompt is `game/shared/interaction.py` |
| `core/art.py` | `game/shared/art.py`, `game/shared/world/backdrop.py`, location `backdrop.py` files, farm `art.py` |
| `core/colliders.py`, `core/overlays.py`, `core/npc.py` | `game/shared/world/` |
| `core/audio.py`, `core/animation.py`, `core/particles.py` | Corresponding modules in `game/shared/` |
| `core/farming.py`, `core/animals.py` | `game/locations/farm/` |
| `ui/menu.py` | `game/shared/widgets/menu.py`, `game/shared/pause/menu.py`, `game/screens/background.py` |
| `ui/document_popup.py` | `game/shared/journal/documents.py` |
| `ui/collection_popup.py`, `ui/sparkle.py` | `game/shared/widgets/` |
| `ui/showcase.py` | `game/screens/showcase.py` (now used only by the kitchen panels; About uses `game/shared/widgets/panel.py` and `game/screens/card_art.py`) |
| `ui/collider_editor.py` | `dev/collider_editor.py` |
| `scenes/main_menu.py` | `game/screens/base.py`, `title.py`, `settings.py`, `guide.py` |
| `scenes/character_select.py`, `scenes/about.py` | `game/screens/` |
| `scenes/scene1_*.py` | `game/locations/restaurant/` |
| `scenes/farm_*.py`, `scenes/barn_interior.py` | `game/locations/farm/` |
| Fishing prototype `run.py`: `FishingScene`, `CatchingScene` | `game/locations/fishing/scene.py` (`FishIslandScene`), `catching.py` |
| Fishing prototype `run.py`: fish sheet and sheen, `WaveCrests`, `Fade`/`Iris` | `game/locations/fishing/fish.py`, `waves.py`, `transitions.py` |
| Fishing prototype `run.py`: `components`, `ParticleEmitter`, `player_controls.py` | `game/shared/art.py`, `game/shared/particles.py` (`ParticleField`), `game/shared/player/controls.py` |
| Fishing prototype `asset/` folder | `assets/`: `background/` → `backgrounds/`, `bgm/` → `audio/`, `character/` → `characters/`, `fish/` and `net/` → `items/`; `logo/` and `sound_effect/` keep their names. The sliced `poses/` folders are not kept, since `game/shared/player/art.py` cuts the poses from the sheets at runtime |

Old `core`, `ui`, and `scenes` Python modules are removed; update imports when merging older teammate branches. Class names and the public `main.py` launch command are retained.

## 9. Coursework Assessment Criteria Alignment

| Rubric Component | Max Marks | Targeted Implementation in this Architecture |
| :--- | :---: | :--- |
| **CLO3: Solution (Environment, Mechanics & Scene Integration)** | 20 | • 4 distinct interactive stages with logical narrative continuity.<br>• Clean scene switching passing `GameState`.<br>• Collision masking, obstacle physics, and custom minigames (Netting, Rice station, Cooking). |
| **CLO3: Solution (Audio & Visual Special Effects)** | 20 | • Custom particle systems (splashes, dust, steam, leaves, knife splatter).<br>• Rainbow shimmer shader for Mythical Fish, morning sunbeams, heat distortion.<br>• Dynamic audio, sound effects, and Animalese speech engine for all 5 NPC types. |
| **CLO2: Technical Report & Workflow** | 20 | • Phase 1: Clear workload matrix, storyboards, asset catalog.<br>• Phase 2: Detailed 3-4 page individual reports explaining each member's scene implementation and special effects. |

---

## 10. Git Workflow Guidelines for the Team

1. **Branch-Per-Member:** Each member works on their designated branch (`feat/scene1-intro`, `feat/scene2-fishing`, `feat/scene3-farm`, `feat/scene4-kitchen`).
2. **Never Commit Media via Default Git:** Keep large raw video/heavy binary files out of the main repository, or configure Git LFS properly.
3. **Keep `.venv/` and `generated_assets/` ignored:** Never push local virtual environments or runtime generated caches.
4. **Merge to `main` via PR / Review:** Before merging scene branches into `main`, test scene transitions using the shared `GameState`.

### Barn Keeper and cow care

Accepting Brush the cows opens `game/locations/farm/cow_care.py`.
The modal uses `assets/backgrounds/barn_cow_care.png`, the existing cow
sprites, and `assets/items/animal/brush.png`. Hold and drag on each cow to
brush; moving strokes produce dust and sparkles and loop
`assets/sound_effect/brushing_4x.wav` (4x gain from the original `brushing.mp3`,
with peak limiting). The sound stops on release, idle,
leaving the coat, completion, closing, or hiding the scene. Each completed
cow celebrates with hearts and `cow_moo.mp3`, then fades into the next.
After both cows are brushed, the final celebration closes the popup. The
Barn Keeper thanks the player first; dismissing that dialogue grants the
beef and starts the collection banner. There is no feeding step.
Only full completion grants one beef and sets `GameState.cattle_cared`.
Esc cancels without reward; reopening starts over. Barn movement pauses
while the modal is open. The brushing window has no lower action buttons.

### Farm ingredient inventory

Farm stock uses `carrot`, `onion`, `corn`, `paddy_rice` and `processed_rice`.
There is no combined vegetable counter. `Inventory.add_crop(key)` records
one named harvest; `paddy` increments `paddy_rice`. The rice mill consumes
one `paddy_rice` and produces one `processed_rice`. The kama consumes only
processed rice, leaving raw paddy untouched. Fried rice consumes one carrot,
one onion and one corn. The ingredient checklist reads live stock; the kitchen uses main's updated HUD.

The kitchen consumes the collected stock without topping it up; only the
developer launcher seeds pantry minimums. Main's kitchen cooks from the
individual salmon/red_tuna/white_tuna counters. The fishing island still
records its existing sushi_fish total alongside those counters.

### Farm waterfalls

`game/locations/farm/waterfall.py` animates the two painted waterfalls in the
northeast pond and outlet. Sixteen-frame flowing textures follow traced, colour-masked waterfall shapes;
broken foam arcs and a capped shared ParticleField add stronger impact spray.
Source-image points use the backdrop's cover-crop transform. The scene draws
the effect immediately over the map and freezes it with pause, journal,
dialogue and collider editing. Map art and collision remain unchanged.

### Farm jetty captain

`game/locations/farm/captain.py` adds Captain Hook at `(1370, 300)` on the
walkable dock approach. It reuses the existing fishing captain texture loader
without changing the fishing quest. The shared NPC supplies collision,
breathing and range detection; Hold E opens farm-specific dialogue through
the farm's existing modal. The captain offers gathering guidance until rice,
carrot, onion, corn, two eggs and beef are present, then acknowledges the completed haul. Choose an island opens the existing
Journal travel map; destination selection, confirmation and sailing all use
the shared travel flow, preserving GameState and inventory. Not now leaves
the player on the farm. His dialogue does not grant items or tickets.

### Farm butterflies

`game/locations/farm/butterflies.py` draws six ambient butterflies over
flower patches. Time-based looping flight paths and staggered wing beats
use three warm/pastel colours. The scene draws them above world overlays
and below UI. They have no collision or inventory effects and pause with
the farm simulation, including dialogue, journal and collider editing.

### Farm sun rays

`game/locations/farm/lighting.py` subclasses the existing Sunbeams renderer
without changing Scene 1. Five rays have different intensity multipliers
(1.15, 0.70, 0.95, 0.55, 0.80) and independent slow brightness cycles.
All five remain visible simultaneously, with gentle variation rather than fading away.
Soft pale-yellow shafts have feathered edges, with a warm golden upper-left glow.
The full-screen wash, dust and cloud dimmer are disabled; there are no
drifting cloud shadows. Rays draw over the world and below UI,
and pause with the farm simulation.

### Farm replacement surf

FarmBackdrop disables the shared SURF_BANDS; other locations keep their
existing surf. `game/locations/farm/surf.py` seeds waves from bright painted
foam beside border-connected ocean, so blue background tile lines do not
produce diamond-shaped waves. Eighteen cached half-resolution frames animate
broken, feathered foam shoreward over a 3.6-second cycle. Thirty-six subtle
wavelets drift on open water. A second 48-frame masked layer adds scattered
soft horizontal glints on a 6-second cycle. There are no continuous
diagonal streaks or whole-ocean tint. The surface effect is restricted to ocean pixels. Rendering uses the existing canvas camera;
collision masks stay unchanged and animation pauses with the farm.

### Distant farm birds

`game/locations/farm/birds.py` sends one, two or three birds across
random flight heights (canvas y 340-950), with varied spacing and individual
vertical offsets. The first flock arrives after 1.5 seconds;
subsequent flocks wait 4-8 seconds between crossings and alternate
direction. Optional brown.png, pink.png and white.png under
`assets/items/animal/birds/` supply three evenly spaced animation cells per
sheet. Shared crop bounds keep the body steady, mirrored frames support
both directions, and nearest-neighbour drawing keeps the 34px birds crisp.
Until sheets are provided, the silhouette fallback remains. Staggered wing beats and slight vertical drift keep them from
moving in lockstep. Birds draw above world lighting and below UI, with
no collision; their timers pause with the farm simulation.

### Grounded barn cows and adjustable pens

BarnCow anchors each pose to its opaque hoof pixels (alpha >= 128), ignoring
faint matte remnants, and centres its visible body horizontally. A warm
contact shadow sits directly under the hooves. Shorter, slower walks stay
clear of each gate, side wall and front wall.

Edit `assets/data/barn_cows.json` to adjust each cow's `area` (left, bottom,
right, top), `start` (x, y), and `speed` in canvas pixels per second, then
re-enter the barn. Coordinates use the 1920x1080 canvas, y up, and describe
the visible hoof centre. Values must stay inside COW_SAFE_AREAS in barn.py;
invalid settings fall back to safe defaults rather than crossing a fence.

Bird arrivals play `assets/audio/bird.mp3` once when the first bird enters
the visible canvas, capped at 2.5 seconds and respecting the Sound slider.
The call is per flock, so larger flocks do not stack multiple recordings.

### Barn ambient moos

While exploring inside the barn, the existing cow_moo.mp3 plays quietly
after 6-12 seconds, then at random 14-28-second gaps. Each call lasts at
most 2.5 seconds and respects the Sound slider. Calls stop during pause,
dialogue, journal, brushing and when leaving the barn, so they do not
overlap the cow-care completion moos.

### Farm objectives

`game/locations/farm/objective.py` selects the next gathering objective from
actual stock, and reuses KitchenHud's existing sliding OBJECTIVE card without
changing the kitchen. The farm guides vegetables, paddy harvesting/milling,
eggs, cow brushing and the captain's return trip. Tasks can be completed in
any order; collected ingredients skip their prompts. The barn instead guides
talking to the keeper, brushing, collecting the pending beef and returning
outside. The card sits at top-left and hides during modal activities, pause
and editing, while the shared GameState remains the source of progress.

Waterfall polish: bright downward-moving water textures are clipped to the
painted waterfall shapes and water colours, preserving nearby rocks and
foliage. The two falls use staggered 16-frame loops at 13 frames per second.
White landing arcs and soft spray reinforce the flow, capped at 80 particles.

Ocean water preserves the original painted background lines. Only
transparent localized glints, small ripples and shoreline foam animate
over the map; the water artwork is not blurred or warped.
