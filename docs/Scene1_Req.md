# Scene 1 Requirements — Adventure Opening

**Project:** Shōtei Sushiya  
**Scene:** Home Restaurant / Adventure Opening  
**Ownership:** Member 1; Edwin
**Status:** Requirements for implementation; this document does not imply the scene is already built.  
**Architecture reference:** [Project Structure & Architecture Guide](project_structure.md)

## 1. Purpose and scope

Scene 1 introduces Shotei, her island restaurant, and the family visit that motivates the adventure. The player learns movement and interaction, receives a family letter, an archipelago map, and an ingredient checklist, then prepares to travel to Momoshima Fishing Island in Scene 2.

The experience should feel peaceful, warm, and lightly humorous. Progression is driven by interaction rather than a countdown. This scene covers the opening story and travel preparation; fishing, farming, and cooking mechanics belong to later scenes.

## 2. Narrative

Far away from the mainland, on a small and peaceful island, lives a girl named Shotei. She owns a little restaurant called **Shōtei Sushiya**, where she serves delicious food to island visitors.

One quiet morning, a small boat arrives at the shore carrying a postman. Shotei walks to the dock and receives a letter from her family:

> Dear Shotei, we're coming to visit you soon! Make sure you prepare plenty of delicious food for us!

The postman also gives her a package containing an archipelago map and a food menu listing the ingredients she needs to collect.

> Well… I guess I'm going on an adventure.

After thanking the postman, Shotei watches his boat sail away. She looks at the map, the ingredient list, and her restaurant.

> Alright… time to go shopping!

Her next objective is to travel to Momoshima and begin collecting ingredients for **Nigiri Sushi, Gyudon, and Golden Fried Rice**.

The quoted family letter and two protagonist lines are supplied narrative. Additional greetings, narration, and travel dialogue may be written during implementation while preserving this sequence.

## 3. Environment and layout

| Area | Required purpose and behavior |
| --- | --- |
| Restaurant frontage | Recognizable home restaurant, morning atmosphere, player starting area, and hanging lanterns. |
| Connecting pathway | A clear walkable route between the restaurant and dock, with lanterns along relevant sections. |
| Dock / shore | Postman's arrival point, safe interaction space, and visible boat approach/departure route. |
| Bridge | A walkable crossing near the waterfall; railings and surrounding terrain must have appropriate collision. |
| Waterfall and pond | Environmental landmark with continuous mist/spray and quiet flowing-water ambience. |
| Travel point | A clearly identifiable location for departure to Scene 2 once opening objectives are complete. Its exact form is pending. |

- Use a top-down view consistent with the other exploration scenes.
- Prevent walking into open water, buildings, rocks, and blocked scenery using the shared collision systems.
- Keep the full restaurant-to-dock route traversable. Interaction areas must not trap the player behind the postman or boat.
- Draw characters and foreground objects in an order that makes their positions understandable.
- Exact coordinates, map artwork, and boat routes must be finalized against the approved background.

## 4. Functional requirements

### 4.1 Entry and orientation

- **S1-F01:** Enter Scene 1 after the opening game flow and retain the existing shared `GameState` instance.
- **S1-F02:** Position the protagonist near the restaurant on a valid walkable location.
- **S1-F03:** Establish the island and restaurant through concise opening narration or dialogue.
- **S1-F04:** Show a short movement/interaction hint without covering important scenery.
- **S1-F05:** Begin the boat arrival after the introductory presentation. Exact timing is an implementation tuning choice.

### 4.2 Exploration and interaction

- **S1-F06:** Support eight-direction WASD movement through shared controls and character animation.
- **S1-F07:** Support Space to hop according to shared movement/collision rules. Hopping must not bypass story gates or allow entry into open water.
- **S1-F08:** Display the shared hold-interaction prompt only when the postman is ready and the player is within interaction range.
- **S1-F09:** Hold E to start the delivery conversation. Opening dialogue or a document suspends movement and clears held movement input.
- **S1-F10:** Use the shared typewriter dialogue and speech blips. E/Enter advances dialogue; revealing unfinished text must not skip an unread document or grant an item twice.
- **S1-F11:** Escape closes a dismissible document or dialogue first; outside those presentations, it opens the shared pause overlay.
- **S1-F12:** Closing an interaction early must leave a way to resume the outstanding delivery objective.

### 4.3 Boat arrival and postman

- **S1-F13:** Animate the postman's boat approaching along a visible water route and settling at the dock.
- **S1-F14:** Trigger water wake, ripples, splashes, and arrival audio in sync with the boat's movement.
- **S1-F15:** Make the postman available for interaction only after docking is complete.
- **S1-F16:** Represent the postman visibly at the dock or aboard the docked boat, with a clear interaction point. Disembarkation details depend on approved assets.
- **S1-F17:** Allow the player to explore while the postman waits. The delivery must not be missed because the player arrives late.

### 4.4 Letter and package

- **S1-F18:** Present the family letter in a readable popup with an opening/unfolding animation.
- **S1-F19:** Display the supplied letter text and allow sufficient time to read it before continuing.
- **S1-F20:** Reveal the package after the letter, then introduce the map and ingredient checklist individually or in a clearly separated combined presentation.
- **S1-F21:** Trigger paper effects when opening documents/package and a soft chime when receiving the map and checklist.
- **S1-F22:** Update `has_letter`, `has_map`, and `has_menu` at their respective delivery milestones, once per item.
- **S1-F23:** Permit reopening the received map and checklist after the initial reveal.
- **S1-F24:** Initialize the quest/checklist presentation using shared state. Receiving the checklist must not grant any food ingredients.

### 4.5 Departure and transition

- **S1-F25:** After delivery and the thank-you exchange, animate the postman returning to/departing in his boat.
- **S1-F26:** Play departure wake, ripple, splash, and water audio; remove the postman's interaction prompt once departure starts.
- **S1-F27:** Present Shotei's adventure reaction and closing shopping line at appropriate story beats.
- **S1-F28:** Show the next objective: travel to Momoshima Fishing Island to collect seafood.
- **S1-F29:** Enable Scene 2 travel only after the delivery is complete and the postman's departure/closing story beat has finished.
- **S1-F30:** Require an explicit player interaction to leave; do not transition merely because the player crosses a decorative shoreline.
- **S1-F31:** Pass the same `GameState` to Scene 2, preserving character choice, story flags, inventory, and audio preferences.
- **S1-F32:** If Scene 2 is unavailable in the current build, display an informative message and keep Scene 1 usable rather than raising an import error.

## 5. Progression sequence

| Phase | Trigger / exit condition | Objective |
| --- | --- | --- |
| Morning introduction | Scene entered; introduction acknowledged | Explore the restaurant surroundings. |
| Boat approaching | Arrival animation finishes | Head toward the dock. |
| Postman waiting | Player holds E within range | Speak to the postman. |
| Letter presentation | Letter delivered and presentation acknowledged | Read the family letter. |
| Package presentation | Map and checklist delivered and acknowledged | Inspect the travel plan and ingredients. |
| Farewell | Thank-you dialogue finishes | Watch the postman leave. |
| Adventure ready | Departure and closing story beat finish | Use the travel point to leave for Momoshima. |

Scene-local phases may track animation/dialogue progress. Persistent milestones must use shared `GameState`; do not substitute a separate inventory or mock quest state. Repeated input must not replay item rewards or start multiple departures/transitions.

## 6. Documents and objectives

### Family letter

- Parchment-style presentation with legible text and a clear continue/close control.
- Opening animation, soft paper rustle, and brief paper sparkle particles.
- Received status stored in `has_letter`.

### Archipelago map

- Clearly mark the home restaurant, Momoshima Fishing Island, and Farming Island.
- Identify Momoshima as the next destination; other destinations may be visible without being selectable.
- Received status stored in `has_map`.
- Map-open binding or HUD button is pending and must be advertised in the on-screen guide.

### Ingredient checklist

| Collection stage | Checklist ingredients / purpose |
| --- | --- |
| Fishing island | Sushi fish for the feast; Mythical Fish as the separate captain trade objective. |
| Farming island | Rice, vegetables, eggs, and beef. Distinguish raw paddy from processed rice where relevant. |
| Kitchen | Prepare Nigiri Sushi, Gyudon, and Golden Fried Rice with gathered ingredients. |

- Received status stored in `has_menu`.
- Tab/I toggles the checklist, consistent with the architecture guide, once it has been received.
- Display collection progress from `GameState.inventory`.
- Required ingredient quantities and exact recipe costs remain pending; do not invent numerical goals as confirmed requirements.
- Scene 1 starts collection progress at the values already present in shared inventory and does not reset that inventory.

## 7. Visual special effects

| ID | Effect | Trigger/location | Required result |
| --- | --- | --- | --- |
| S1-V01 | Boat wake and ripples | Arrival, docked water, and departure | Expanding/fading water rings and a wake that follows motion. |
| S1-V02 | Water splashes | Boat movement and docking | Short-lived particles localized to water contact; avoid covering dialogue. |
| S1-V03 | Paper-rustling sparkles | Letter/package opening | Brief soft particles synchronized with the reveal; no continuous emission after opening. |
| S1-V04 | Paper/package unfolding | Document and package UI | Smooth scale/unfold reveal that settles into a readable presentation. |
| S1-V05 | Warm lantern glow | Restaurant and pathway lanterns | Gentle flicker through light/alpha variation, subtle enough for a morning scene. |
| S1-V06 | Waterfall mist / spray | Waterfall base near bridge | Continuous light spray with fading particles drifting around the water impact area. |
| S1-V07 | Morning lighting | Restaurant and surroundings | Warm illumination consistent with the architecture guide; sunbeams may reinforce the mood. |

All effects must use elapsed time/delta time, have bounded lifetimes and counts, and pause with gameplay. Effects must not change collision or obscure objective text. Stop emitters and release scene-owned resources when leaving the scene.

## 8. Audio requirements

| ID | Audio | Trigger / behavior |
| --- | --- | --- |
| S1-A01 | Background music | Calm, warm Japanese-inspired village theme with light shamisen/koto tones, looping during the scene. |
| S1-A02 | Waves | Quiet shore ambience; arrival/departure accents synchronized with the boat. |
| S1-A03 | Dock creaking | Brief sounds during docking or boat movement against the dock. |
| S1-A04 | Paper rustling / unfolding | Once per opening action for the letter/package/documents. |
| S1-A05 | Item chime | Once when the map/checklist is received, not on every dialogue update. |
| S1-A06 | Waterfall / pond trickle | Quiet continuous ambience supporting the waterfall and pond. |
| S1-A07 | Footsteps | Play at walking cadence while moving on the ground; wood/stone variants where the surface map supports them. Stop when stationary, paused, or airborne. |
| S1-A08 | Dialogue voice blips | Shared Animalese speech accompanying revealed dialogue letters; Shotei/postman voices follow the shared voice configuration. |

- Use shared audio managers and respect music/SFX preferences, including mute.
- Keep music and ambience below speech blips and item cues; final mixing levels require listening tests.
- Avoid overlapping duplicate loops when returning from Settings or resuming pause.
- Stop or hand off scene audio cleanly during transition. Missing optional audio must not block progression.

## 9. Technical and integration requirements

- Implement scene behavior in `game/locations/restaurant/scene.py` using Arcade's view lifecycle and the shared canvas/rendering helpers.
- Use the fixed **1920×1080 virtual canvas**, scaled by the application into its window/fullscreen display; hit testing must use the existing mouse-coordinate mapping.
- Reuse `game/shared/player/controls.py`, `game/shared/player/character.py` and `game/shared/player/art.py`, `game/shared/world/npc.py`, `game/app/session.py`, `game/shared/audio.py`, `game/shared/dialogue/voice.py`, and `game/shared/dialogue/box.py` where applicable.
- Use shared collision/foreground systems where suitable; scene-specific map coordinates and footprints remain scene data.
- Reuse the shared pause/settings interface. Pause suspends story timers, player movement, boat movement, and effect simulation.
- Keep source media under `assets/`; runtime-derived media belongs under ignored `generated_assets/`.
- Preserve the existing character choice rather than silently changing `state.character`. How the Shotei-specific story adapts to Iketei is pending.
- Target the project's 60 FPS setting with capped particles and cached textures/text where practical. Verify on the team's development machine.
- Update the architecture guide whenever implementation introduces new shared modules or persistent state fields.

### Existing persistent fields

| Field | Scene 1 meaning |
| --- | --- |
| `GameState.character` | Selected protagonist; retain through travel. |
| `GameState.day` | Retain the current day; opening does not automatically advance it. |
| `GameState.has_letter` | Family letter has been received. |
| `GameState.has_map` | Archipelago map has been received. |
| `GameState.has_menu` | Ingredient checklist has been received. |
| `GameState.inventory` | Shared food/progression inventory; do not grant ingredients during delivery. |

The existing three delivery flags do not represent the full farewell/scene-completion lifecycle. If persistent revisit/save support requires an additional completion flag, define it explicitly in `game/app/session.py` and document it before integration. Do not treat receipt of the map alone as scene completion.

## 10. Asset requirements

| Category | Needed assets |
| --- | --- |
| Environment | Approved restaurant island background, dock, bridge, waterfall/pond, lanterns, foreground overlays, and collision data. |
| Characters | Shotei's shared movement sprites; Iketei equivalents if the story supports that choice; postman idle/delivery sprites or a clearly readable static prototype. |
| Boat | Postman boat art suitable for approach, docking, and departure. |
| UI | Letter parchment, package, map, ingredient checklist, item icons, and travel prompt. |
| Effects | Water ripple/splash, soft paper sparkle, lantern glow, and waterfall mist textures or procedural equivalents. |
| Audio | Village BGM, waves, dock creak, paper rustle, item chime, waterfall/pond ambience, wood/stone footsteps, and shared voices. |

Prototype substitutes are permitted during development but must be identified as temporary. Track asset sources and usage permissions for coursework documentation.

## 11. Acceptance criteria

1. Entering Scene 1 places the selected character near the restaurant and starts the peaceful morning presentation.
2. The restaurant, dock, bridge, and waterfall are recognizable, and the intended route is walkable without crossing blocked terrain.
3. The postman's boat arrives with visible water effects and appropriate sound, then waits for the player.
4. Hold E starts delivery only when the postman is ready and within range.
5. The family letter is readable and contains the supplied message; the map and checklist are revealed afterward.
6. Delivery sets the three shared flags once, with no food inventory reward or reset.
7. Closing and reopening an interaction does not lose the remaining objective or duplicate receipt effects/rewards.
8. The player can reopen the received map and checklist using advertised controls.
9. Lantern flicker and waterfall mist remain visible, and paper effects occur only during the relevant reveals.
10. The postman's departure completes visibly before travel unlocks; the final shopping line establishes the next objective.
11. Explicit travel passes the same shared state to Scene 2; unavailable Scene 2 produces a usable fallback message.
12. Pausing freezes gameplay/story animations. Returning from Settings resumes without duplicate audio or repeated delivery.
13. Music and SFX settings are respected; footsteps stop appropriately and ambience does not overpower dialogue.
14. UI remains readable and clickable in windowed and fullscreen modes.
15. Particle counts remain bounded during extended play, and scene-owned effects/audio are cleaned up on exit.

## 12. Decisions still to confirm

- **Protagonist policy:** Always follow Shotei, or adapt the opening for Iketei while respecting character selection?
- **Final map:** Restaurant/dock/bridge/waterfall positions, collision boundaries, spawn point, and boat paths.
- **Travel method:** A separate player boat, another transport service, or an interactive departure marker. The departing postman's boat is not automatically available for player travel.
- **Recipes:** Required quantities and item costs across the later scenes.
- **Map access:** Keyboard binding and/or HUD button; checklist uses the planned Tab/I controls.
- **Revisits/save behavior:** Whether completed Scene 1 can be revisited, and whether additional shared completion state is needed.
- **Final media and dialogue:** Approved art, audio clips, extra postman lines, and animation timings.

These are open design decisions, not blockers to developing the opening flow with clearly marked prototype assets.
