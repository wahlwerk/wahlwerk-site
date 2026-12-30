# Plan of the site

Written on 2026-12-30, step 6b of [the plan of the engine](https://github.com/wahlwerk/wahlwerk/blob/main/docs/plan.md).
Status: waiting for the maintainer to agree. Nothing of it is built, except one sample page for
the design ([`design/example.html`](design/example.html)).

## 1. What it does

It shows how votes become seats, step by step, on real elections. It is mainly for people who
want to understand an election or a law, and also for people who want to use the engine; for
those it leads to the docs. It is in English, with a switch to German.

| Page | What it shows | Done when |
| --- | --- | --- |
| Elections | One election from the votes to the chamber. Each step has its provision, its result and one or two sentences. Any election can be chosen that the engine reproduces: today twelve. | The seats of every election shown equal the published ones, and the steps are those of its trace. |
| Laws | One page per law: its steps, what the law sets in each, its versions side by side, and the elections held under it. | A law that is added to the engine appears after a build, and the steps in which two versions differ are marked. |
| Formulas | Each formula with an example in numbers, its source and the laws that use it. | No formula is typed on the site; all come from `wahlwerk.calc`. |
| Use it | How to install the engine, its first ten lines, and where to read on in the docs and the archive. | Someone who has Python gets the seats of a real election with what stands there. |
| Impressum, tokens | As today. | |

The opening page is an election, not a page about the site.

Not in this version: a page to change a law (step 10a comes after it), votes in a parliament,
accounts, comments, statistics about visitors.

## 2. What it is built on

| Area | Choice | Why |
| --- | --- | --- |
| Kind | A static site. `build.py` runs the engine and writes one file of data per election and law. | Nobody has to log in, and the results do not change between two builds. |
| Interface | Svelte and TypeScript, as today. | It is there and works. The components are written anew, since the data and the design are new. |
| Addresses | A real address for each page and language, `/elections/…` and `/de/elections/…`, written as finished HTML by SvelteKit. | Today everything after `#` is one page to a search engine and to a shared link. With finished HTML the text can be read before the script runs. |
| Texts | One file per language with the same keys, checked by the build. | A missing translation stops the build and does not show up online. |
| Hosting | GitHub Pages, as today. | |

Open: whether SvelteKit is agreed to. Without it the site stays one page with addresses after
`#`, and a shared link always shows the same title and picture.

## 3. How it flows

- A reader opens the site, sees a chamber and the steps that led to it, goes back through
  them, and from a step to the law or to the formula.
- A user goes to "Use it", copies the lines, and goes on in the docs.
- A wrong address leads to a page that names the elections and laws there are.
- Data that does not load is said in words in the place of the result, with a button to try
  again.
- An address of the old site leads to the new page of the same subject.

## 4. How it looks

[`DESIGN.md`](DESIGN.md).

## 5. What it stores

The site stores nothing but the chosen language and theme, in the browser. Its data files are
written by `build.py`:

| Record | Fields | From |
| --- | --- | --- |
| Election | body, day, law, steps with provision, phase, round and the values each one set, the drawings, source and licence | The trace of a run and its bundle |
| Law | id, title, version, dates, source, steps with their settings | `wahlwerk.systems` |
| Formula | name, LaTeX, text, example, literature | `wahlwerk.calc` |
| Text | key, one text per language | Written by hand |

## 6. In which order

| Stage | What it gives | How it is tested |
| --- | --- | --- |
| 1. One election | Landtag of Sachsen-Anhalt 2021 in both languages, with the frame of the site, the tokens and the texts. `build.py` runs on this engine again. | The checks at the end of `DESIGN.md`, and nothing imports the first engine. |
| 2. All elections | The twelve elections. Berlin comes last, because its seats go down to twelve Bezirke and need a table of their own. | A test compares the data files with the published seats. |
| 3. Laws | The pages of the laws, and two versions side by side. | The page of a law has the steps of `draw_protocol`. |
| 4. Formulas and Use it | The rest, then the old pages are taken down. | No link of the site leads nowhere. |

The new site goes online after stage 2 at the earliest, in one go. Until then the old one stays.

The docs are read on GitHub until they are built as pages. Under `wahlwerk.github.io/wahlwerk/`
stands the reference of the first engine, which should be taken down or replaced with stage 4.
