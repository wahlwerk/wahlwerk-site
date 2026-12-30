# AGENTS.md

This repository is the website of wahlwerk. It explains concepts and shows examples;
the full reference is in `../wahlwerk/docs`.

- A page shows what a trace of the engine holds. It computes nothing of its own, except
  sums of chosen seats and differences between two results. Where a reader
  changes a law, the engine itself runs in the page; no rule is written again in TypeScript.
- `PLAN.md` says what the new site is, and `DESIGN.md` how it looks and behaves. For a new
  page they win over the notes on the current build below. `PLAN.md` was agreed
  to on 2026-12-30; its stages are built in order, in `web/`.
- Every visible text exists in English and in German.
- Generic concepts are set in the normal font, the kinds of one system are marked.
- Commits carry the project identity (`wahlwerk`), no personal name, no co-author
  trailer, no session link and no "generated with" line.

## The new site, `web/`

```
web/
  build.py                  runs the engine, writes src/data/ and static/, checks the texts
  python/workbench.py       a law as a draft that can be changed and run; used by build.py and,
                            the same file, by the page in the browser
  outlines.py               the map of the page of all elections, from places/outlines of the archive
  official.py               the published seats of an election, from its bundle
  archive.py                what is on record for each election of the archive; runs nothing
  governments.toml          the first government after each election, by hand, with its source
  test_data.py              the data against the published seats, and changed laws
  scripts/copy-python.mjs   copies Pyodide from node_modules to static/python/ (ignored by git)
  static/python/            worker.js by hand; wahlwerk.zip (engine and workbench) by build.py
  static/chambers/          the published chamber of each election, as it is and with its government on
                            the left; written by build.py only
  static/votes/             one small file of votes per election; written by build.py only
  static/districts/         the first votes of every Wahlkreis, read when a seat is chosen; by build.py only
  src/data/elections/       one file per election; written by build.py only, committed
  src/data/archive.json     every election of the archive and what is on record for it; by build.py
  src/texts/en.json, de.json  every visible text, same keys and same {places} in both
  src/lib/tokens.ts         every colour, size and face
  src/lib/language.ts       languages, {places} of a text, the form of a provision
  src/lib/elections.ts      reads the data while the pages are written
  src/data/laws.json        every rule of every law, for the page to change a law; by build.py
  src/data/first.json       the election of the main page under four laws; by build.py
  src/lib/types.ts          the shape of the data
  src/lib/words.ts          titles, dates, and the texts of steps and settings
  src/lib/draft.ts          changes to a law, and the law in the address
  src/lib/study.svelte.ts   what is chosen on the page to try laws: runs, drawings, undo, address
  src/lib/walk.svelte.ts    what is chosen on the page of an election: law, step, and the drawing after it
  src/lib/seats.ts          how a seat was won, by what seats are told apart, how many a majority needs
  src/data/map.json         that map, one drawing in km; by build.py only
  src/lib/regions.ts        elections and laws by country, then the whole country and its parts
  src/lib/archive.ts        what the page of the archive chooses by: country, level, years, what is on record
  src/lib/point.ts          pointing at a party leaves only that party strong, on the whole page;
                            a part takes part by data-party (one) or data-names (several)
  src/lib/motion.ts         seats that go to their new places
  src/lib/outcome.ts        what several runs are compared by, and the columns picture and table share
  src/lib/engine.ts         asks the worker, and stops a run that does not end
  src/lib/operator.ts       who runs the site, for the Impressum; an empty value is not shown
  src/lib/components/       pages: HomePage, IndexPage (all elections), ElectionPage (one, step by step, under
                            any law that runs on its votes),
                            TryPage, LawsPage, LawPage, ArchivePage (what is on record, as a timeline and a
                            table), ImpressumPage. Parts: Timeline (elections, laws and votes in the chamber on a line of years), Flow (votes, laws, chambers in one
                            picture), Chamber (seats to choose), Rules, Comparison, Builder (majorities),
                            SeatFacts, StepData (what the engine holds after a step), SeatLook (by what seats are told apart), Swatch, Seats (a legend). screen.css: the frame of one screen
                            Places (choose a country on a map, then a part of it)
  src/routes/               the addresses; English at the root, German under de/
```

- An election is added in `SHOWN` in `build.py` with its title in both text files, and its
  government in `governments.toml` once there is one. A new kind
  of step needs its text in both; the build names what is missing.
- The text of a step has no number in it. Its numbers are named under `numbers` in the text files, by
  the name of the value in the trace, and stand in rows. `PLANS` in `build.py` names the seating plan
  of a parliament that is not a semicircle.
- A text that names the kind of unit in which one person is elected (Wahlkreis, constituency)
  stands in `units` of the text files, once per kind. The build writes the kind of each election.
  A column or a fact of a seat that a law does not have (list, overhang, levelling) is left out.
- Every law is offered on the votes of every place. What the votes lack is filled by `fit_inputs` of the
  engine and named on the page (`assumed`); a switched-off step that others need has a stand-in of the
  engine (`get_stand_in`). An election on which a law cannot run says why, and `test_data.py` knows
  these reasons.
- After a change to the engine run `build.py`, or the browser keeps the old one; a test says so.
- Commands are in the README. Before a commit: `build.py`, `test_data.py`, ruff, mypy, `npm run check`, `npm run build`,
  and for a changed page the list at the end of `DESIGN.md`.
- SvelteKit is configured in `vite.config.ts`. A visible text is never written in a component.
- `.github/workflows/pages.yml` builds `web/` on a push to `main` and puts it online, with the old
  site of `docs/` under `old/`. It works once GitHub Pages of the repository is set to GitHub Actions.

## The site as it stands

The pages still show the engine as it was on 2026-10-26 (`../old/wahlwerk`). They are
rebuilt on the trace in stage 6 of `../wahlwerk/docs/plan.md`. Until then the notes
below describe the current build and hold only for it.

## What this repo is

`wahlwerk-site` is the website of the wahlwerk project: it explains each component of the
engine (vote, law as protocol, allocation, chamber, and the formulas under them) so anyone can follow it, using real
elections the engine reproduces exactly. It is one of six sibling repositories:

```
CODE/wahlwerk_/
  wahlwerk/                  the engine       GPL-3.0
  wahlwerk-data/             the archive      GPL-3.0; data: its source's licence
  wahlwerk-data-processing/  bundle makers
  wahlwerk-execute/          notebooks
  wahlwerk-ui/               charts (optional extra of the engine)
  wahlwerk-site/             the website      GPL-3.0        <- you are here
```

The dependency runs one way: the site depends on the engine and the archive, never the
reverse. Modelling logic belongs in the engine; the site only calls it and shows the result.

The project is built **step by step**. Do only the step asked for; do not add pages,
sections or features ahead of it.

## Commands

```sh
uv sync                                  # Python env; the engine from ../wahlwerk (editable)
uv run python build.py                   # derive the elections -> docs/data/elections.json
uv run python build.py --data <path>     # wahlwerk-data elsewhere than ../wahlwerk-data
uv run ruff check build.py

cd frontend
npm install
npm run dev                              # serves docs/ as public dir, so data/ resolves
npm run check                            # svelte-check, must report 0 errors and 0 warnings
npm run build                            # docs/index.html + docs/assets/, then prunes them
node scripts/prune-assets.mjs --dry-run  # list the stale bundles without deleting
```

`uv run mypy --strict build.py` fails on the engine's imports until the engine ships a
`py.typed` marker.

`npm run build` does not empty `docs/` (it would delete `docs/data/`), so every build would
leave its old hashed bundles in `docs/assets/`. The `postbuild` script
(`frontend/scripts/prune-assets.mjs`, as in IR-bands) removes them: it keeps the files
`docs/index.html` loads and everything those name in turn (the KaTeX fonts in the CSS),
deletes the rest of `docs/assets/`, and touches nothing else; if `index.html` names no
bundle it deletes nothing and fails.

## Architecture

```
build.py                  <- data build: engine + wahlwerk-data in, docs/data/*.json out
sketches.py               <- the Vote page's sketch plates, the home plate (electorate, tally, allocation,
                             chamber, each box a link) and per law the overhang plate (the engine's rounds of
                             its loop on one election, OVERHANG), drawn with wahlwerk-ui from real bundles
references.py             <- sources from their three homes: references.bib, the law registry, bundles
formulas.py               <- the Formulas page's content, read from wahlwerk.calc's docstrings
laws.py                   <- the Law pages' content: each law's protocol, stages, move ranges, facts and
                             drawing (wahlwerk-ui plot.protocol) in parts, one per top-level step, each with
                             the chamber after it on the law's OVERHANG election (asides), and every kind of
                             step, from the engine
docs/                     <- GitHub Pages root, committed
  data/elections.json     <- written by build.py only
  data/sketches.json      <- written by build.py only: one SVG per panel, plus wahlwerk-ui's style plates
  data/references.json    <- written by build.py only: literature, statutes, data
  data/formulas.json      <- written by build.py only: wahlwerk.calc's symbols, formulas, tables, citations
  data/laws.json          <- written by build.py only: the laws the site shows and the kinds of step
  index.html, assets/     <- written by npm run build only; stale bundles pruned after it
  favicon.svg, .nojekyll  <- hand-written
frontend/scripts/
  prune-assets.mjs        <- postbuild: deletes the hashed bundles in docs/assets that index.html no longer uses
frontend/src/
  main.ts                 <- installs the tokens, mounts App
  app.css                 <- global element styles; colours and fonts via var(--...)
  App.svelte              <- loads the data, follows the hash route (a #place link scrolls and
                             keeps the route), top bar, side panel, footer
  components/
    Sidebar.svelte        <- the side panel, as in IR-bands: the pages on top, the outline of the
                             page shown below (its h2/h3, read from the page, the one being read
                             marked); docked from 1080 px, a drawer behind the menu button below
    Home.svelte           <- hero, live stats, the home plate (the whole path, every box a link), one card
                             per component
    Icon.svelte           <- one symbol per component, in currentColor
    Vote.svelte           <- Vote page: a vote, who votes, what is voted on, what is recorded
    Hierarchies.svelte    <- Vote page, last section: unit ids and the administrative tree
    Plate.svelte          <- a sketch plate: numbered panels that wrap at phone width; a panel's links
                             (from sketches.py) lie over its art as transparent anchors
    CodeRef.svelte        <- "in the code": links into the API reference and the source
    Law.svelte            <- a statute cited inline (Art. 63 GG), linked to its version
    Term.svelte           <- a term of art (Landtag): italic, dotted underline, concept on hover
    Cite.svelte           <- a literature citation, a superscript number
    RefList.svelte        <- a page's sources: literature, statutes, data
    Protocol.svelte       <- Law page: a law is a list of steps; per law (tabs) the drawing, step by step
                             (the step across the column, the chamber after it in the right margin), the stages and
                             move ranges, the facts the allocation holds; sequences, loops, the overhang
                             loop round by round (plate), changing a law
    Steps.svelte          <- Law › Steps (#/law/steps): every kind of step, its docstring, reads, writes,
                             what it computes with down to the formula, uses
    Pieces.svelte         <- Law › Allocation (#/law/allocation): the four roles and the modules
    Formulas.svelte       <- Formulas page: every formula of wahlwerk.calc by layer, the notation, the literature
    Segments.svelte       <- docstring text from formulas.json: inline math, code, citations, terms of art
    Math.svelte           <- one formula in LaTeX, rendered by KaTeX
    Results.svelte        <- Chamber page: election tabs, seat grid, result table, note, source
    SeatGrid.svelte       <- one square per seat: solid Wahlkreis, outlined list
    Impressum.svelte      <- § 5 DDG, sources and licences, privacy, disclaimer
    StyleGuide.svelte     <- every token, read from tokens.ts, and the rules
    ThemeToggle.svelte    <- auto / light / dark
  lib/
    tokens.ts             <- DESIGN TOKENS: every colour (light and dark), party colour, font
    pages.ts              <- the pages, hash routes (#/vote ...), the four components in order, and the
                             sub-pages under them (SUBPAGES: #/law/allocation, #/law/steps), listed under their
                             parent in the side panel; #/allocation still reaches Law › Allocation
    impressum.ts          <- the operator's name, address and contact for the Impressum
    types.ts              <- the shape of elections.json
    elections.ts          <- per-election labels and notes (prose only)
    citations.ts          <- formats literature, statutes and data sources
    glossary.ts           <- every term of art: the concept it instantiates, its system, a gloss
    api.ts                <- links to the API reference (wahlwerk.github.io/wahlwerk) and to the source
```

## Rules

- **Every number on the page comes from the engine.** Seats, votes and shares are derived by
  `build.py` through `wahlwerk`; the frontend never computes seats and never hard-codes a
  result. Prose (`lib/elections.ts`, the sections) may state facts the engine derives, but a
  count that the page can show from `elections.json` is shown from there.
- **Only golden elections.** `ELECTIONS` in `build.py` lists elections whose official result
  the engine's golden tests reproduce. Add one only when its golden test exists.
- **Formulas are written once, in wahlwerk.calc.** The Formulas page shows the LaTeX,
  prose and tables of `wahlwerk.calc`'s docstrings (`formulas.py`), with the symbols of
  `wahlwerk.calc.notation`; it never types a formula itself. A formula wrong on the page is
  fixed in the docstring, which fixes the API reference too.
- **Laws are read, never typed.** The Law pages show the engine's law objects through
  `laws.py` (`laws.json`): steps, settings, cited paragraphs, stages, move ranges and the
  drawing. A step renamed or a paragraph corrected in the engine shows here on the next
  `build.py`; the page holds only the explanation.
- **Tokens only.** No component hard-codes a colour, font or radius; add a token to
  `lib/tokens.ts` with a `usage` note. Party colours encode parties in data and nothing else.
- **Both themes.** Every colour token has a light and a dark value; check both.
- **One column, one measure.** A content page is one column, `--page-width`; text,
  drawings, tables and sources all span it, so every left and right edge is the same.
  Running prose (a section's paragraphs and plain lists, `.prose`) is justified with
  hyphenation, list markers hang outside the column; below 600 px prose is ragged and
  markers sit inside. No component sets its own `max-width` on prose.
  One exception: the Law page sets the chamber after each top-level step in the right
  margin beside the step (176 px, as IR-bands' spread), the step spanning the column, from
  a 1500 px window; narrower, the two share the column (560 and 176), and below a 600 px
  section the chamber follows its step.
- **The side panel** holds the site's pages and the page's outline, nothing else for now.
  The outline is read from the page's headings, so a heading is the outline entry; a
  heading that should not be listed sits inside `data-outline="skip"`.
- **Phone width.** The page works at 390 px with a 16 px gutter and no sideways page scroll;
  wide tables scroll inside `.table-wrap`.
- **Sources are named.** Every result shows its publisher, title, licence and attribution
  from the bundle's `[source]`.
- **Language:** English prose, German terms of art (`Wahlkreis`, `Zweitstimme`, `Überhang`),
  the same policy as the engine's README.
- **Sketches are drawn in code**, by `sketches.py` with wahlwerk-ui, never by hand and never
  in a component: the drawing may be schematic, every number in it comes from the engine.
  The style is wahlwerk-ui's `STYLE.md`.
- **The site explains, the reference documents.** A concept links to its API entry
  (`CodeRef`), it never copies a field list or a signature.
- **Every claim has a source**, from its own home: literature numbered from the engine's
  `docs/references.bib` (Zotero), statutes inline in their own form (`Art. 63 GG`) linked to
  the version in the engine's law registry, data named with publisher, licence and
  attribution. A statute the engine does not implement goes in the engine's
  `docs/statutes.toml`, which the API reference reads too.
- **Concepts first, systems as examples.** Write about what holds in any system, in plain
  words, and use one system as the worked example. Four roles of text: a concept plain
  (bold where defined); a term of art, the name one system gives a concept, through
  `<Term t="Landtag" />` (italic, dotted underline, its concept on hover), every one in
  `lib/glossary.ts`; code in monospace, linked by `CodeRef`; a statute through `<Law>`.
  The style guide's Writing section shows them.
- No em-dashes in any text.
