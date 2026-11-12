# Developer portrait assets

Original `*-clean.png` modeling sheets are retained as references. The four
`*-poses.png` atlases were created with built-in ImageGen on 2026-10-02 using
`transparent_background=true`. Each has two equal cells: idle, then hover.
The runtime crops them without altering their alpha channels. Fine details may
vary from the modeling references.

## Generation prompt

The following template was used once per developer, with that developer's
`*-clean.png` as its reference image and the substitutions listed below:

> Use case: identity-preserve. Asset: a TWO-POSE developer character sprite sheet for a pixel-art game menu. Reference image: {name}'s modeling sheet; preserve EXACT identity, face, hair, glasses if present, clothing, colors, shoes and original detailed pixel-art style. Create exactly TWO separate full-body depictions of this SAME person, side by side, on a genuinely transparent background. Left half: relaxed front-facing standing pose, arms by sides. Right half: same character making {pose}. Both face the viewer. Both equal head size and body proportions, feet precisely aligned at the same baseline, complete shoes visible. Wide canvas divided into two equally sized cells; person centered in each half, generous transparent margin and clear separation, never overlap halves. No gray background, no floor, no shadows, no labels or text, no UI, no other characters. Crisp pixel-art edges. This is a clean usable RGBA sprite atlas, not a presentation mockup.

| name | pose | File |
| --- | --- | --- |
| edwin | a friendly confident thumbs-up with one hand | edwin-poses.png |
| joanne | a friendly small wave with one hand raised beside shoulder | joanne-poses.png |
| hongyi | a confident relaxed arms-folded pose | hongyi-poses.png |
| jack | a cheerful open-palmed welcoming gesture with one arm | jack-poses.png |

These are permanent workspace copies. The original generated outputs remain
in the Codex generated-images directory.
