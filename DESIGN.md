# Design

Mode: **Operate**. A working tool used at a desk, in short sittings, in daylight or in the evening.

## Look
White work surface, a slightly cooler sidebar, dark ink, one blue accent: `#12477A`, the blue of the user's own
resumes. Accent is for the primary action, the current page and selection only. Hairline borders, small shadows.

## Type
Source Sans 3 (self-hosted), one family. Base 15px; scale 13 / 15 / 18 / 22. Tabular figures for numbers.

## Color tokens
Defined once in `web/src/index.css` as shadcn variables, light and dark. No raw colors in components.
Charts: categorical blue, orange, aqua (dataviz reference palette); ordinal priority A/B/C is one blue, dark to light.

## Layout
Sidebar plus one content column, max 1200px. Lists and tables over card grids. No cards inside cards, no eyebrow
labels, no big-number hero tiles. Each page opens with a title and one sentence on what to do.

## Motion
150-200 ms, `cubic-bezier(0.23, 1, 0.32, 1)`. Buttons press to `scale(0.97)`. Nothing animates on actions done many
times a day. Reduced motion removes movement.

## States
Every list has loading (skeleton), empty (says what to do) and error (says what to try) states.
