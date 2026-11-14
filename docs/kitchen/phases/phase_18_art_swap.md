# Phase 18 — Art swap and tuning

**Goal:** Replace every stand-in with the delivered art. Slice the sheets, normalise sizes and anchors, keep the pixel density consistent, adjust the panel layouts, and mark the deliveries in the asset list.

**Depends on:** Phases 01–17. **Run this phase when most of `assets_needed.md` has been delivered.** It can be re-run later for late arrivals.
**Requirement IDs:** S4-T02 (and visual quality across all S4-V items).

## Read first

- `docs/kitchen/README.md`
- `docs/kitchen/assets_needed.md` (paths, layouts, what each asset is for)
- `docs/kitchen/proposal.md` §7 (panel layouts), §10.2 (parent sheets), §14
- Code:
  - `game/locations/kitchen/art.py` (manifest, `prop_texture`)
  - `parents.py`, `bubbles.py`, every station module
  - `game/shared/art.py` (`key_checkerboard` for files with a baked checkerboard)
  - `game/locations/restaurant/art.py` — how the team slices sheets with alpha bounds and `Image.NEAREST`

## Tasks

1. **Inventory:** list which `assets_needed.md` files exist. For each, check:
   - the path
   - real alpha (or a baked checkerboard → apply `key_checkerboard`)
   - the expected grid for sheets
   - obvious problems (text in the image, wrong orientation, wrong view)

   Report problems under "Open questions" with a suggested prompt fix, instead of hacking around bad art.
2. **Sheets:**
   - slice the parents (3×2), emotes (3×2), eggshell halves (2×1), flame strip (4×1), stars (3×1) and badges (2×2)
   - trim each cell to its alpha bounds
   - align the parent cells on the seat baseline and the flame cells on the base
   - cache the slices
3. **Sizes and anchors:** for each prop, set the display height in the manifest (one table in `art.py`), plus anchors where they matter:
   - the knife tip
   - the pan handle grab point
   - the kama mouth ellipse
   - the bowl rim
   - the shamoji head
4. **Pixel density.** Inside one panel, the art pixels of different sprites should be about the same size on screen, usually 3–4 screen pixels per art pixel.
   - Prefer scale factors that keep the sources' pixel grid even.
   - If a source is drawn at a very different density (e.g. `beef.png`'s chunky pixels), note it and choose the closest consistent scale.
   - Write the chosen factors as constants.
5. **Layouts:** adjust the station positions in proposal §7 to the real proportions. Keep the gameplay numbers (thresholds, timings) unchanged.
6. **Backdrops:** check the cover-crop of each close-up backdrop in the panel. Nothing important may be cut off, and the props must sit on the painted surfaces: the kama on the burner, the fish on the board, the pan on the grate.
7. **Remove stand-in visuals** for every delivered asset, keeping the fallback code paths. Make sure nothing draws both the stand-in and the real art.
8. **Docs:**
   - tick the Status column and the delivery checklist in `assets_needed.md` (and `audio_needed.md` if audio arrived)
   - add a short `assets/items/kitchen/README.md` recording generation notes, as the team README does: tool, date, prompt source = `assets_needed.md` ID
9. **Check tool:** regenerate every phase's previews into `generated_assets/kitchen-preview/`, and build `18_gallery.png`, a contact sheet of every delivered asset at its in-game size.

## Acceptance checks

- [ ] Every delivered asset shows in game at a sensible size, aligned with its surfaces, with no stand-in visible.
- [ ] The parents sit exactly on the cushions without drifting between animation frames.
- [ ] The pixel density looks consistent inside each panel.
- [ ] The gallery and all previews are regenerated. The asset checklist is updated.

## Human steps (you)

Review `18_gallery.png` and the previews. Regenerate any asset flagged under "Open questions" with the suggested prompt fix.

## Report notes

Cover:
- the asset pipeline (generation prompts → manifest → slicing and trimming → normalisation)
- pixel-density consistency
- examples of before (stand-in) and after (final art)
