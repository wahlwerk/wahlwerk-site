# Design and UI guide

Written on 2026-12-30. It replaces the design file of the first site. The first page
built by these rules is in [`web/`](web/), with the numbers of a real run: start it as the
[README](README.md) says, step through it, switch the language, make the window narrow.

The pages online are still those of the first site. They are not changed to this guide; they
are replaced ([`PLAN.md`](PLAN.md)).

## 1. The idea

**A technical drawing that can be read step by step.** The law is a list of steps, the
chamber is a drawing, and behind it a table fills with numbers as the steps go by. The page around them
is quiet: paper, ink, thin lines.

- The chamber is seen first. Its parties are the only strong colours on a page.
- Gold means the law, and nothing else: a provision, and what the chosen step has just set.
- **No brown.** A dark yellow turns brown when it leans to orange, and a brown beside a law reads
  as the brown of the uniforms of the SA. The dark tone of the law is therefore a gold on the
  yellow side (hue 48), and no colour of the site is an orange brown.
- **A mark is a lighter fill in a darker outline of the same colour**, such as the squares of the
  rules of a law: gold inside, dark gold around. The outline carries the contrast, the fill the
  colour.
- Everything else is ink on paper, stronger or fainter.

### What stays and what goes

| From the first site | Now | Why |
| --- | --- | --- |
| Warm paper, near-black ink, thin lines, light and dark | Stays | It is the look of the drawings and suits them. |
| Drawings made in code | Stays, with labels at 14 px instead of 11 | One hand draws the site, the docs and the notebooks. The old labels were too small to read. |
| One gold accent `#b8860b` | Darker, `#7d5806` on light paper | As text the old one had a contrast of 3.0 to 1 on the paper. 4.5 is needed. |
| Faint labels `#a7a49b` | Darker, `#6e6b64` | They had 2.3 to 1 on the paper. The engine draws with the new ink already. |
| Laws and lists at 11 to 14 px | Steps of a law at 16 px, provisions at 15, nothing under 14 | The laws are what the site explains. They were too small to read. |
| Gold for eyebrows, badges, focus and links as well | Gold for the law only | A colour that means five things means nothing. |
| Headings in Literata, text in Plex Sans, labels in Plex Mono | Source Sans 3 for every word (decided by the maintainer on 2026-12-30) | One face. What is more important is larger or heavier, never in another family. |
| A centred opening with statistics, then a row of cards with an icon | A real election on the first screen | The cards could stand on any site. The election could not. |
| Cards that lift with a shadow under the pointer | No card, no shadow | Nothing moves that was not asked to. |
| Small upper-case lines over headings, in four variants | None | The heading says it. |
| Justified text | Left-aligned | Narrow columns of justified text have holes. |
| A middle dot between items | A comma, a colon or space | The dot is the multiplication sign. |

## 2. Tokens

They live in one file, `web/src/lib/tokens.ts`. No component writes a colour, a font or a size of its own.

### Colours

Contrast is calculated after WCAG 2, on the paper, on a surface and on the gold ground.

| Token | Light | Dark | For | Contrast light | Contrast dark |
| --- | --- | --- | --- | --- | --- |
| `paper` | `#f6f5f1` | `#15161a` | The page | | |
| `surface` | `#ffffff` | `#1d1f24` | What floats over the page: a menu, a dialog, a tooltip | | |
| `ink` | `#1d1f24` | `#e9e7e1` | Text, headings, numbers, the focus ring | 15.1, 16.5, 13.4 | 14.6, 13.3, 10.2 |
| `muted` | `#5d606a` | `#a3a5ad` | Second level: captions, column heads, navigation | 5.8, 6.3, 5.1 | 7.4, 6.7, 5.1 |
| `faint` | `#6e6b64` | `#90929a` | A value that does not count or is not known yet | 4.9, 5.3, never | 5.8, 5.3, never |
| `law` | `#735c00` | `#e0b54a` | A provision, and the outline of a mark of the law | 5.9, 6.4, 5.2 | 9.4, 8.5, 6.6 |
| `law-fill` | `#f0cf66` | `#6b571c` | The fill of a mark of the law, always inside an outline in `law` (4.2 and 3.6 against it) | | |
| `law-soft` | `#f3e7c4` | `#3a3222` | The ground of the chosen step and of what it has set | | |
| `stop` | `#a3261c` | `#f08a7c` | A step or a law that cannot be run, a number that does not fit; always with words | 6.8, 7.4, 6.0 | 7.4, 6.8, 5.2 |
| `gain` | `#0b6b5e` | `#5ccbb6` | A number that is more than in the published result; always with its sign | 5.9, 6.4, never | 9.2, 8.4, never |
| `loss` | `#a8401a` | `#f2a07a` | A number that is less; always with its sign | 5.6, 6.2, never | 8.7, 7.9, never |
| `line` | `#dcd9d0` | `#34363d` | A hairline that only separates | not needed | not needed |
| `land` | `#b5b1a5` | `#585c66` | Land on a map that can be chosen. Ink stands on it. | ink 7.7 | ink 5.4 |
| `control` | `#85888f` | `#7e818a` | The border of a button or a field | 3.3, 3.5, never | 4.6, 4.2, 3.3 |

- 4.5 to 1 is needed for text, and 3 to 1 for the border of a control. "Never" means that the
  colour is not used on that ground.
- Party colours come from the engine (`PARTY_COLORS`) through `build.py` and are not copied
  by hand. They stand for a party in data and for nothing else. The name of the party always
  stands beside its colour.
- A drawing gets its inks from `wahlwerk.draw`. The two lists hold the same values.

### Type

| Size and weight | For |
| --- | --- |
| 40 px, 600 | The one number of a page, such as the size of the chamber |
| 28 px, 600 (24 on a phone) | The title of a page of text |
| 22 px, 600 | A section, and the title in the left panel |
| 17 px | Text |
| 16 px | The steps of a law, tables, the panels, the navigation |
| 15 px | Provisions |
| 14 px | Captions, column heads, step numbers, names of facts, labels in a drawing, the foot of the page |

**Nothing is smaller than 14 px, also not in a drawing.** A drawing is never scaled down below
the size at which its labels are 14 px; on a phone it gets a drawing of its own width.

- The face is Source Sans 3 (OFL). Weight is 400 or 600. No text is lighter than 400.
- Text is at most 680 px wide and left-aligned.
- Only code and the names of facts are set in the monospaced face of the reader's system,
  where a zero has a mark.
- The engine draws its labels in the same face. Where the page shows the same number beside the
  drawing it hides them.
- The font files are served from the site itself, never from another host.

### Space and lines

- Steps of space: 4, 8, 16, 24, 40 and 48 px. 8 inside a group, 16 to 24 between groups, 40
  between columns, 48 between sections.
- What separates two things is, in this order: space, a hairline, a different ground. Only one
  of them at an edge.
- A hairline is 1 px in `line`. It stands between things, never around them, and not after
  the last.
- A corner is round by 4 px, and only on buttons, fields and what floats.

## 3. The page

**One picture fills the page, and everything else serves it.** It works like a map: what can be
chosen is left, the picture is in the middle, and right is only what the chosen thing is.

```
+--------------------------------------------------------------------+
| wahlwerk  Elections  Laws  Concepts  ...             Dark  Deutsch |  52 px
+-----------------+------------------------------+-------------------+
| Title           | how the chamber is drawn     | [Back] [Next]     |
| One sentence.   |                              | [Step|Major.|Seat]|
| [votes] [law]   |        (the picture)         | 18. Name          |
|                 |                              | What happened     |
| steps           |    party 40   party 23       | Provision         |
|  1 ...          |                              |                   |
|  2 ...          | the numbers after this step  | More (folded)     |
|  ...            | the seats of each list       |                   |
|                 | Source                       |                   |
+-----------------+------------------------------+-------------------+
   372 px           the rest                       300 px
```

- **The page of an election is general.** The votes and a law are chosen on the left, and only they
  shape what is shown: the steps, the columns, the lists. Under another law than that of the
  election the engine runs in the page, and the page says that this law was not in force.
- **The middle scrolls**: the chamber on top, under it the votes and seats of each party, and the
  seats of each list where the law has lists. The panels stay, so a step can be chosen while the
  numbers are in view.
- **Only what is needed now is on the screen.** What is needed now and then (what a step writes,
  the way to the docs) is folded under "More".
- The picture is as large as the window allows, up to 860 px. The page does not scroll. A part
  that is longer than the window scrolls by itself and keeps the chosen step in sight.
- Under 1160 px, or in a window lower than 640 px, the right panel moves under the picture and
  the page scrolls. Back and Next then lie at the bottom of the screen. Under 820 px
  all stands in one column: votes and law, picture, what the step did, the steps, the numbers.
- **The page to try laws** shows the way from votes to seats as one picture: votes on top, laws in
  the middle, chambers below, joined by lines. One of a row is joined to all of the next. Above it
  a switch says what is compared.
- **The numbers of a chamber stand under that chamber**, in one table whose columns are those of the
  picture: seats and share, and behind each in brackets its change against the published result, in
  seats and in percentage points. More is `gain`, less is `loss`, and the sign says it too. The
  brackets stand in line. Seats and share stand close together; between two chambers the gap is wider
  and the lines of the rows stop. Two chambers stand left and right, and between them are the parties and
  their votes. With three or four the parties come first.
- **At most four stand beside each other.** Each has the same two columns, however many there are.
- On this page the left has votes and law, with a selector on top that sets both, then
  changes in one click, then every rule with its numbers. The right has who has a majority, or the
  chosen seat.
- **The published result is what everything is compared with**, and it is called that.
- On a phone the order is: votes and law, the picture with its table, the rules, the chosen seat
  and the majority. The picture scrolls in its own box.
- The main page uses the same picture. The page of a law is a table, one column per version.
- **The page of the archive** has its switches on top, then a timeline, then the same elections as a
  table. A row of the timeline is a parliament: a filled dot is an election whose seats are worked out,
  a ring one with its votes only, the gold bar under the line the law in force, a short line above a
  vote in the chamber. In the table a dot says on record and a dash not on record. An election that is
  pointed at in one of the two is marked in the other.
- A concept page has the same frame: its settings left, its drawing in the middle.
- A page of text only is one column of 680 px.
- The first screen shows the result. The steps lead back to how it came about.

## 4. How it behaves

- **Nothing jumps.** A step changes what is in the places, never the places. The drawing, the
  text and the table keep room for their largest content. This is measured: the first page was
  stepped through in both languages and both views at 1920, 1440, 1300, 1100 and 390 px, and no
  element changed its position.
- **Under the tables stands the data itself**: every object the engine holds after the chosen step,
  with its type, its size and the step that set it, and the chosen one written as Python. All are listed
  from the start, and the one that is chosen stays chosen from step to step.
- **A step is chosen** by a click, with the arrow keys in the list, or with Back and Next. The
  address follows (`#step-8`), so a step can be sent to someone.
- **The rounds of a loop are folded.** Each round is one line with its number and the size it
  shares out, and only the round of the chosen step lists its steps. A click on a round goes to
  its last step.
- **What the chosen step has set is marked** in the list and in the table with the same
  ground, and is bold in the list. It can be read without seeing the colour, because the text
  on the right says it as well.
- **Pointing at a party anywhere shows it everywhere.** Over its votes, a seat, its row, its name or a
  button of a coalition, all that belongs to other parties turns faint in every picture and table of the
  page. Nothing moves, and it ends when the pointer leaves. On a touch screen a tap does it.
- **Elections and laws are ordered by country, then by the level in it**: the whole country first, then
  its parts by name. This holds for the lists of pages and for every selector.
- **A place is chosen in steps on one map**: first a country, then the map comes closer and a part of it is
  chosen. The list beside the map offers the same steps. A click beside the land or Esc goes one step
  back, and the choice stands in the address (`#de.be`). The frame of the map keeps its size.
- **A value that is not known yet is a dash**, never a 0.
- **The chamber fills with the steps.** A seat is filled in the colour of its party once it is won
  or given from a list. A ring in that colour is owed to the party by its votes and not filled
  yet, a grey ring is still open. A seat that a larger chamber adds is open from the step that
  adds it until it is shared out, under every law; the page reads this from the size and the
  seats owed, not from the kind of step. Overhang that is not levelled yet stands beyond the size
  of the chamber. Every seat can be chosen at every step. Of a seat won in a Wahlkreis all is
  shown from the step on in which it is won; of any other seat the page says, until the end, that
  only its party is known, or that it is given to no party yet.
- **Only seats move.** When the same seats get another place (another majority, seating plan or
  law), they go there in one movement of 0.42 s, by the clock. A pointer that is pressed ends it,
  and so does a page that draws fewer than 24 pictures in a second. With `prefers-reduced-motion`
  the change is at once. Seats of two different elections are not the same seats and do not move
  into each other. Everything else changes at once.
- **Light or dark** follows the system until the reader chooses with the switch at the top right,
  which names the theme it leads to. The choice is remembered in the browser.
- **A page that is not built yet has no entry** in the navigation.
- **The focus ring** is 2 px of ink around every control and is never taken away.
- **A finger gets 44 px.**
- **The page never scrolls sideways.** A wide table scrolls in its own box, which shows a
  shadow only at the edge where more follows.
- **All text can be marked and copied.** Numbers and provisions are text, also in a drawing.
- **The engine runs in a worker.** The page says in words what is loading or running. The last
  result stays visible and turns pale when it no longer belongs to the law on the left. A new
  change replaces the waiting one. A run is stopped after 20 seconds, and the page says so.
- **A law that cannot be run is a result, not an error.** Each step that lacks something says
  "cannot run" in the list, and under its name which fact is missing and which step would give it.
- **A rule is its own switch.** One click on it switches it off, another one on. What is off stays
  in its place, grey and struck through. There are no tick boxes, here or in the lists of laws and
  elections.
- **A rule is dragged by its six dots**, which show with a thin box when the pointer or the keyboard
  is on it, and always on a touch screen. The arrow keys move it too. It stays inside its phase
  or its loop, because a rule of another phase has not the numbers it needs.
- **A seat can be chosen** with a click or the arrow keys. Only a seat shows the hand of a link and
  only a seat takes the click of a mouse; a finger takes the nearest one. A click beside it, on a
  free place of the page, or Esc lets go of it. A seat won in a Wahlkreis
  shows its votes, share and lead there, and below them everyone else who stood.
- **Seats are told apart** by party, by majority or minority, by Wahlkreis or list, by absolute or
  relative win, by close wins (a lead under 5 points) and by overhang. The groups are filled, hollow
  and pale in the colours of the parties, or have three colours of their own (`seat-first`,
  `seat-second`, `seat-third`). The key names each group, and its seats are counted. It stands at
  the top right, beside the fields that say how the chamber is drawn, and under them where the
  two do not fit side by side.
- **The parties put together stand on one ground**, as soon as one is chosen for a majority and
  whatever the seats are told apart by. The ground is a little off the paper in both themes, has a
  shadow and one smooth outline that follows the seats closely, also around the bend of a
  semicircle. Where each party is one shape, the shapes of these parties are lifted by a shadow
  and stand a little apart from the others, as one block, with their numbers.
- **By majority or minority, the parties keep their colours** and the seats of the minority are
  only smaller (0.7). The two colours of their own for majority and minority stay a choice.
- **A majority is half, 3/5, 2/3 or a number that is typed in.** The parties put together sit on the
  left in every plan, and a line crosses the chamber behind the last seat that is needed. It runs through the gaps and is thinner
  than they are, so of every seat it is plain on which side it is. It is 2 px of ink, as the line
  under the chosen page, and thinner where the seats are small. It reaches a little beyond the
  outermost seats, and its corners and ends are round. With no
  party chosen, the parties sit as they are and there is no line.
- **A chamber is drawn as seats or as shapes**, one shape per party with its number. A shape has no
  seats, so none can be chosen or told apart there. A number that has no room is left out; it
  stands in the table.
- A law gives numbers of overhang and levelling seats, not single seats, and the page says so where
  it shows them.
- The seats of the chair are not drawn: nobody is elected to them by the law shown.
- **Every change can be taken back**: a number with the ↺ beside it, the last change with Undo,
  all of them with "Back to the law". A step of the law is switched off and never deleted.

## 5. Numbers

- **A number stands in a table, not in a sentence.** The text says what happens, the rows beside or
  under it give the numbers, each with its name.
- Numbers of one column are right-aligned, have the same decimals and digits of one width.
- The unit stands in the head of the column (`share / %`), never in the cell.
- The language of the page sets the marks: 394,810 and 37.1 in English, 394.810 and 37,1 in
  German. A copied number is what is seen; a table to take along is a file with plain numbers.
- Every number is read from the engine, through `build.py` or from its run in the page. The page
  itself only takes the difference of two numbers it shows.

## 6. Languages

- English is the first language, German the second, and others can follow.
- The switch stands at the top right and names the language it leads to (`Deutsch`, `English`).
  It keeps the page and the step. The choice is remembered in the browser.
- The language of the browser is not asked. A link to a German page opens it in German.
- **All visible text exists in every language**, also errors, captions, tooltips and what a
  screen reader says. The build stops when one is missing.
- Drawings carry numbers, party names and names of the code, and no words that would need a
  translation. What a drawing means is said on the page.
- The terms of a law stay in its language. In English text they are italic and marked as
  German (`<i lang="de">Zweitstimme</i>`), and are explained where they first appear. In
  German text they are set like any other word.
- A provision has the form of the language: `Sec. 35 (7) LWG LSA` and `§ 35 (7) LWG LSA`.
- The docs of the engine are in English. A German page says so at the link.
- German speaks to the reader with "du".

## 7. Writing

- A sentence says what happens, and the numbers follow in rows: "A party that won more Wahlkreise
  than it is owed seats keeps them." Below it: seats owed 34, Wahlkreise won 40, overhang 6.
- The lead of a page has at most 40 words, the text of a step at most 35.
- A caption is made of full sentences.
- The site states facts. It does not judge a law or a result, and gives no advice.
- A changed law is named as one, wherever its result is shown.
- No dash between parts of a sentence, no middle dot as a separator, no exclamation.
- A statement about a law links to its provision, a formula to its source, a result to its
  publisher and licence.

## 8. Drawings

- They come from `wahlwerk.draw` and are written into the page by `build.py`. The page sets
  their width. It may hide their labels, except the number of seats in the middle of the chamber,
  and it may change how a seat looks: filled, hollow, pale or chosen. Where a seat stands is
  decided by the drawing; the page only shows the way there, and sets the shapes of the parties
  put together a little apart.
- **A chamber has five seating plans**: semicircle, horseshoe, circle, opposing benches and
  classroom. They come from the engine. A chamber opens in the plan of its
  parliament: the House of Commons on opposing benches, the others in a semicircle.
- **Every plan has one frame, whatever the number of seats**: the size of the drawing, its floor, and
  the place and size of the number. Between two chambers in one plan, or in a semicircle and on
  opposing benches, only the seats differ. The room on the page follows the drawing that is shown.
- The steps of a law are a list of the page, not a picture, because a list can be tapped, read
  aloud and folded on a phone. Its steps and their order are those of `draw_protocol`. The
  drawing itself is what a reader can take along as a file.
- A chart with axes follows the same inks. Its limits stay when a setting changes.
- There is no picture that only decorates.

## 9. Before a page goes online

1. Open it at 1300 and 390 px, light and dark, in both languages.
2. Go through every step or setting and compare the positions of the controls: equal, not
   similar. Measure the same inside the pictures and tables: the drawing, its floor, its number,
   and the left edge and width of every column. Check that the page is not wider than the window.
3. Go through it with the Tab key and see the ring on each control.
4. Copy a number, a provision and a table.
5. Follow each path to its end, and once through a failure: a wrong address, data that does
   not load.
6. Look at it for five seconds. If the chamber was not seen first, change it.
7. Read the date of the build at the foot of the page.
