# Plan of the site

Written on 2026-12-30, step 6b of [the plan of the engine](https://github.com/wahlwerk/wahlwerk/blob/main/docs/plan.md).
Status: agreed on 2026-12-30, with three changes: the site has parts, one of them explains single
concepts with demos; it is built with SvelteKit; and it is set in Source Sans 3. Stages 1, 2 and 3 are
built in [`web/`](web/). Stage 3, the page on which a law is changed, was asked for by the
maintainer on 2026-12-30 and moved the later stages down by one.

## 1. What it does

It shows how votes become seats, step by step, on real elections. It is mainly for people who
want to understand an election or a law, and also for people who want to use the engine; for
those it leads to the docs. It is in English, with a switch to German.

It has three parts. A reader can start in any of them, and each links to the other two where
it uses them.

1. **Elections and laws** show what happened: real votes, a real law, the published result.
2. **Concepts** explain how one thing works, with a small demo: something can be changed, and
   the drawing answers.
3. **How wahlwerk works** shows the tool itself: what a record, a law, a step and a trace are,
   and how to use them.

| Page | What it shows | Done when |
| --- | --- | --- |
| Elections | One election from the votes to the chamber. Each step has its provision, its result and one or two sentences. Any election can be chosen that the engine reproduces: today sixteen. | The seats of every election shown equal the published ones, and the steps are those of its trace. |
| Main page | One election under four laws in one picture, votes on top, laws in the middle, chambers below. Then the ways on: the elections, the page to try laws, the laws. | A reader who has seen only this picture can say that the law decides about the seats too. |
| Try a law | Votes and a law are chosen apart or together. Three ways to compare: a changed law beside the published result, several laws on the same votes, one law on several elections. Every seat can be chosen and says how it was won. Parties can be put together to see whether they have a majority; the government that was formed is chosen at first. | A change gives the seats the same change gives in Python, and a law that cannot be run says which step lacks what, and why. |
| Laws | One page per law: its steps, what the law sets in each, its versions side by side, and the elections held under it. | A law that is added to the engine appears after a build, and the steps in which two versions differ are marked. |
| Archive | Every election of the archive and what is on record for it: the votes, the law, the published seats, the seats worked out, the members, the votes in the chamber. Once as a timeline and once as a table, with the same switches for country, level, years and what is on record. | An election that is added to the archive appears after a build, and the timeline and the table show the same elections. |
| Concepts | One page per concept, listed below: the question, one demo, a short text, and the elections and laws in which it matters. | Someone who has never read an electoral law can say, after the page, what the concept does to a result. |
| Formulas | Each formula with an example in numbers, its source and the laws that use it. | No formula is typed on the site; all come from `wahlwerk.calc`. |
| How wahlwerk works | The way from the published file to the chamber in one drawing, then each part of it: the record of an election, a law as a list of steps, the trace. | Each part links to the page where it can be seen at work. |
| Use it | The last page of that part. How to install the engine, its first ten lines, and where to read on in the docs and the archive. | Someone who has Python gets the seats of a real election with what stands there. |
| Impressum, tokens | As today. | |

The opening page is the way of one election through four laws, not a page about the site.

### The concepts

Each demo shows the idea with the smallest numbers that make the point, then a real election.
The order is the one in which a law meets them.

| Concept | What the reader changes | What answers |
| --- | --- | --- |
| Votes and units | Which level the votes are added up to: Wahlbezirk, Wahlkreis, Land | The same votes, grouped another way |
| One seat per unit | The votes of two candidates in one Wahlkreis | Who wins, and how many votes count for nothing |
| Threshold | The share a party needs, and where it is reached | Who takes part. Berlin 1990 is the example: 5 % in one half of the city was enough |
| Dividing seats | The number of seats, and the method | The whole numbers and fractions as bars, and the seats of each method side by side |
| More seats, fewer for one | The number of seats, one by one | A party loses a seat although the chamber grows (the Alabama paradox) |
| Overhang and levelling | How many Wahlkreise a party wins | The chamber grows until every party has its share again |
| Lists per place | One list or one per Bezirk | Which list gets the seat, and where overhang appears |
| A tie and a lot | Two parties with the same claim | The run stops until a lot is recorded |
| Majority | Which parties vote together, and which majority is asked for | The seats against the line, in the chamber |
| How proportional it is | The votes against the seats | The gap per party and what the indices make of it |

A demo has at most three settings and one drawing. Its settings are always there. What it shows
for each setting is worked out by `build.py` with the engine and stored. A demo that needs free
numbers runs the engine in the page, as the page to change a law does.

Not in this version: votes of one's own (step 10 of the engine's plan), votes in a parliament,
accounts, comments, statistics about visitors.

## 2. What it is built on

| Area | Choice | Why |
| --- | --- | --- |
| Kind | A static site. `build.py` runs the engine and writes one file of data per election and law. | Nobody has to log in, and the results do not change between two builds. |
| Engine in the page | The page to change a law loads Python (Pyodide, 6.5 MB compressed) and the engine itself, and runs them in a worker. Only this page loads them. | The page must not contain a second version of a rule. One run takes less than a tenth of a second, and no server is needed. |
| Interface | Svelte and TypeScript, as today, with SvelteKit (agreed on 2026-12-30). | It is there and works. The components are written anew, since the data and the design are new. |
| Place | The new site is in `web/`, with its own `build.py`. The first site stays in `frontend/` and `docs/` until stage 6. | The first site is online and can no longer be built. Nothing of it is lost while the new one grows. |
| Addresses | A real address for each page and language, `/elections/…` and `/de/elections/…`, written as finished HTML by SvelteKit. | Today everything after `#` is one page to a search engine and to a shared link. With finished HTML the text can be read before the script runs. |
| Texts | One file per language with the same keys, checked by the build. | A missing translation stops the build and does not show up online. |
| Hosting | GitHub Pages, as today. | |

## 3. How it flows

- A reader opens the site, sees a chamber and the steps that led to it, goes back through
  them, and from a step to the law or to the formula.
- A reader asks "what if": they go from an election to the page to try laws, change a rule, and
  compare. The address holds what is chosen, so it can be sent to someone.
- A changed law that cannot be run keeps the last result on the page, pale, and marks each step
  that lacks something. Undo and "Back to the law" are always there.
- A reader who does not know a word in an election opens its concept, changes the demo, and
  goes back to the step they came from.
- A user goes to "Use it", copies the lines, and goes on in the docs.
- A wrong address leads to a page that names the elections and laws there are.
- Data that does not load is said in words in the place of the result, with a button to try
  again.
- An address of the old site leads to the new page of the same subject.

## 4. How it looks

[`DESIGN.md`](DESIGN.md).

## 5. What it stores

The site stores nothing but the chosen language and theme, in the browser. A changed law stands
in the address and nowhere else. Its data files are
written by `build.py`:

| Record | Fields | From |
| --- | --- | --- |
| Election | body, day, law, steps with provision, phase, round and the values each one set, the drawings, source and licence | The trace of a run and its bundle |
| Votes for the page to change a law | The votes added up as far as the laws need them, the lists, the winners where a source gives them | The bundle. The build checks that they give the same result as the archive |
| Law | id, title, version, dates, source, steps with their settings, and the versions of one law step beside step | `wahlwerk.systems` |
| Government | The parties of the first government after an election, publisher and address | Written by hand in `web/governments.toml`. The build checks that each party has seats |
| Published seats | The official seats of each party | The bundle, beside the seats of the run |
| On record | Per election of the archive: body, day, its page, the law in force, the source of the votes, whether the published seats and the members are there, and the votes in the chamber it formed. Per law of an election: the first and the last day in force | The folders of the archive and the laws of the engine, read by `web/archive.py` |
| Concept | id, the settings of its demo, and for each of them the values and the drawing | The engine, run once per setting |
| Formula | name, LaTeX, text, example, literature | `wahlwerk.calc` |
| Text | key, one text per language | Written by hand |

## 6. In which order

| Stage | What it gives | How it is tested |
| --- | --- | --- |
| 1. One election | Landtag of Sachsen-Anhalt 2021 in both languages, with the frame of the site, the tokens and the texts. Built on 2026-12-30. | The checks at the end of `DESIGN.md`, and nothing imports the first engine. |
| 2. All elections | The sixteen elections. Berlin comes last, because its seats go down to the Bezirke, 23 or 12 of them, and need a table of their own. Built on 2026-12-30. | A test compares the data files with the published seats (`web/test_data.py`). |
| 3. Try a law | The page described above, for all sixteen elections and every law that can be run on their votes, and the main page. Built on 2026-12-30. | The unchanged law gives the published seats in the browser. The tests switch off, move and change steps and compare the result or the reason given. |
| 4. Laws | The pages of the laws, with their versions side by side. Built on 2026-12-30. | The page of a law has every step of its protocol, and marks what differs from the version before. |
| 5. Concepts | Threshold, dividing seats, and overhang first, because every election page needs them. Then the others, one at a time. | Each value a demo shows equals a run of the engine with that setting. |
| 6. Formulas and How wahlwerk works | The rest, then the old pages are taken down, with `frontend/` and the old `build.py`. | No link of the site leads nowhere. |

The new site goes online after stage 2 at the earliest, in one go, with an Impressum and a
preview picture for shared links. Until then the old one stays.

The docs are read on GitHub until they are built as pages. Under `wahlwerk.github.io/wahlwerk/`
stands the reference of the first engine, which should be taken down or replaced with stage 6.
