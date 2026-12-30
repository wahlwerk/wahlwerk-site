# Design: wahlwerk-site

The locked system. This site already has a design system; every Hallmark run reads this file first and works inside it. Change it on purpose; the file is the rule.

## System
- Genre: custom, the house system of wahlwerk. An explanatory reference site (laws, protocols, chambers), not a landing page.
- Theme: none. Do not deal a theme, pick fonts or propose a direction.
- Shape: one column at `--page-width`, as `AGENTS.md` describes. A new page follows the existing pages.

## Tokens
`frontend/src/lib/tokens.ts` is the single source of truth for every colour (light and dark), party colour, font and radius. `installTokens()` writes them into one stylesheet; `StyleGuide.svelte` renders them.
- No component hard-codes a colour, font or radius. A new value is a token in `tokens.ts` with a `usage` note.
- Both themes: every colour token has a light and a dark value; check both.
- Party colours encode parties in data and nothing else. They are copied from wahlwerk-ui's `parties.py`; change them there first.
- Drawings (chambers, protocols, sketches) come from wahlwerk-ui and follow its `STYLE.md`. They are not restyled on the page.

## Writing
- Formulas and laws are read from the engine, never typed. Full rules: `AGENTS.md`.

## Hallmark in this repo
- Tokens stay in `tokens.ts`. No `tokens.css`, no second `:root` block, no parallel token file.
- No Hallmark stamp or critique line in any CSS, no `.hallmark/` folder in the repository.
- Existing pages change only as asked, in this system. `redesign` and `audit` only when the maintainer names them; an audit reports and changes nothing.
- Where a Hallmark gate and this system disagree, this system wins; waive the gate on the record as "house system".
