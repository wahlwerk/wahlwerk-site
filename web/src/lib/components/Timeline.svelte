<!-- The elections of each body on a line of years, with the law in force and the votes in the chamber. -->
<script lang="ts">
  import { getKey, getYear } from '#lib/archive.ts';
  import { fill, TEXTS, type Language } from '#lib/language.ts';
  import type { Country } from '#lib/regions.ts';
  import type { ArchiveEntry, LawSpan } from '#lib/types.ts';
  import { getDay, getPeriod, getTitle } from '#lib/words.ts';

  let {
    countries,
    getElections,
    laws,
    since,
    last,
    describe,
    pointed = $bindable(),
    language,
    electionAddress,
    lawAddress
  }: {
    /** The bodies shown, by country and region. */
    countries: Country<string>[];
    /** The chosen elections of a body. */
    getElections: (body: string) => ArchiveEntry[];
    laws: LawSpan[];
    /** The first and the last year of the line. */
    since: number;
    last: number;
    /** An election in one sentence. */
    describe: (entry: ArchiveEntry) => string;
    /** The key of the election that is pointed at, here or in the table. */
    pointed: string | null;
    language: Language;
    electionAddress: (slug: string) => string;
    lawAddress: (page: string) => string;
  } = $props();

  /** The narrowest the line gets in pixels. A name is shown where it has room at this width. */
  const WIDTH_LEAST = 640;
  const WIDTH_LETTER = 8;
  const DAY = 86_400_000;

  const texts = $derived(TEXTS[language]);
  const start = $derived(Date.UTC(since, 0, 1));
  const end = $derived(Date.UTC(last + 1, 0, 1));

  /** Where a moment stands on the line, in percent of its width. */
  function place(time: number): number {
    return (Math.min(Math.max(time, start), end) - start) / (end - start) * 100;
  }

  const years = $derived.by(() => {
    const span = last + 1 - since;
    const step = span > 20 ? 5 : span > 8 ? 2 : 1;
    const found: { year: number; left: number }[] = [];
    for (let year = since; year <= last; year += 1) {
      if (year === since || year % step === 0) found.push({ year, left: place(Date.UTC(year, 0, 1)) });
    }
    // the first year gives way to a round one that stands close to it
    return found.filter(({ year }, at) => at !== 0 || !found[1] || found[1].year - year >= step / 2);
  });

  /** The laws of a body as bars. One that ended before the first year shown has none. */
  function getBars(body: string): (LawSpan & { left: number; width: number; hasName: boolean })[] {
    return laws
      .filter((law) => law.body === body)
      .map((law) => {
        const left = place(law.from ? Date.parse(law.from) : start);
        const width = place(law.until ? Date.parse(law.until) + DAY : end) - left;
        const hasName = law.short.length * WIDTH_LETTER <= (width / 100) * WIDTH_LEAST;
        return { ...law, left, width, hasName };
      })
      .filter(({ width }) => width > 0);
  }

  // a mark that is pointed at says what it is; a click on a vote in the chamber keeps it
  let hovered = $state<string | null>(null);
  let kept = $state<string | null>(null);
  const entries = $derived(
    countries.flatMap(({ regions }) => regions.flatMap(({ items }) => items.flatMap(getElections)))
  );
  const status = $derived.by(() => {
    const entry = entries.find((its) => getKey(its) === pointed);
    return hovered ?? (entry ? describe(entry) : (kept ?? texts.archive.point));
  });

  function getLawText(law: LawSpan): string {
    return `${law.short}, ${getPeriod(law, language)}`;
  }
  function getDivisionText(division: ArchiveEntry['divisions'][number]): string {
    return fill(texts.archive.division, {
      day: getDay(division.day, language),
      matter: (texts.matters as Record<string, string>)[division.matter],
      subject: division.subject
    });
  }
  /** Say what a mark is while the pointer or the keyboard is on it. */
  function say(text: string): Record<'onpointerenter' | 'onpointerleave' | 'onfocus' | 'onblur', () => void> {
    const begin = (): void => void (hovered = text);
    const stop = (): void => void (hovered = null);
    return { onpointerenter: begin, onpointerleave: stop, onfocus: begin, onblur: stop };
  }
  function point(entry: ArchiveEntry): ReturnType<typeof say> {
    const begin = (): void => void (pointed = getKey(entry));
    const stop = (): void => void (pointed = null);
    return { onpointerenter: begin, onpointerleave: stop, onfocus: begin, onblur: stop };
  }
</script>

<figure>
  <div class="box">
    <div class="lines">
      <div class="row axis" aria-hidden="true">
        <span></span>
        <div class="lane">
          {#each years as { year, left } (year)}
            <span class="year" style:left="{left}%">{year}</span>
          {/each}
        </div>
      </div>
      {#each countries as country (country.key)}
        <div class="row country">
          <span class="name">{country.name}</span>
          <div class="lane"></div>
        </div>
        {#each country.regions.flatMap(({ items }) => items) as body (body)}
          <div class="row">
            <span class="name">{(texts.bodies as Record<string, string>)[body]}</span>
            <div class="lane">
              {#each years as { year, left } (year)}
                <span class="grid" style:left="{left}%"></span>
              {/each}
              <span class="base"></span>
              {#each getBars(body) as law (law.id)}
                <svelte:element
                  this={law.page ? 'a' : 'span'}
                  class={['law', { open: law.from === null }]}
                  href={law.page ? lawAddress(law.page) : undefined}
                  style:left="{law.left}%"
                  style:width="{law.width}%"
                  aria-label={getLawText(law)}
                  {...say(getLawText(law))}
                >
                  {#if law.hasName}<span>{law.short}</span>{/if}
                </svelte:element>
              {/each}
              {#each getElections(body) as entry (entry.day)}
                {#each entry.divisions.filter(({ day }) => getYear(day) <= last) as division (division.day + division.subject)}
                  <button
                    class="division"
                    style:left="{place(Date.parse(division.day))}%"
                    aria-label={getDivisionText(division)}
                    onclick={() => (kept = getDivisionText(division))}
                    {...say(getDivisionText(division))}
                  ></button>
                {/each}
                <a
                  class={['election', { worked: entry.slug !== null, pointed: pointed === getKey(entry) }]}
                  href={entry.slug ? electionAddress(entry.slug) : `#${getKey(entry)}`}
                  style:left="{place(Date.parse(entry.day))}%"
                  aria-label={getTitle(entry, language)}
                  {...point(entry)}
                ></a>
              {/each}
            </div>
          </div>
        {/each}
      {/each}
    </div>
  </div>
  <p class="status" aria-live="polite">{status}</p>
  <figcaption>{texts.archive.caption}</figcaption>
</figure>

<style>
  figure {
    margin: 0;
  }
  /* a narrow window moves the line in its own box, and the names stay */
  .box {
    overflow-x: auto;
  }
  /* a mark on the last day keeps its room at the right edge */
  .lines {
    min-width: 840px;
    padding-right: 12px;
  }
  .row {
    display: grid;
    grid-template-columns: 200px minmax(0, 1fr);
    height: 64px;
  }
  .row:not(.axis, .country) + .row:not(.country) {
    border-top: 1px solid var(--line);
  }
  .row.axis {
    height: 24px;
  }
  .row.country {
    height: 40px;
    align-items: end;
  }
  .row.country .name {
    font-weight: 600;
    padding-bottom: 4px;
  }
  .name {
    position: sticky;
    left: 0;
    z-index: 2;
    padding-right: 16px;
    background: var(--paper);
    font-size: var(--size-list);
    line-height: 1.3;
    align-self: center;
  }
  .lane {
    position: relative;
  }
  .year {
    position: absolute;
    top: 0;
    padding-left: 4px;
    font-size: var(--size-small);
    color: var(--muted);
    font-variant-numeric: tabular-nums;
  }
  .grid {
    position: absolute;
    top: 0;
    bottom: 0;
    border-left: 1px solid var(--line);
  }
  .base {
    position: absolute;
    top: 24px;
    left: 0;
    right: 0;
    border-top: 1px solid var(--control);
  }

  /* the law in force: a bar under the line, its name below it */
  .law {
    position: absolute;
    top: 34px;
    height: 26px;
    border-top: 4px solid var(--law);
    color: var(--law);
    font-size: var(--size-small);
    line-height: 20px;
    text-decoration: none;
    white-space: nowrap;
    /* two bars that meet stay two */
    box-shadow: inset -2px 0 0 var(--paper);
  }
  .law.open {
    border-top-style: dashed;
  }
  a.law:hover span {
    text-decoration: underline;
    text-underline-offset: 3px;
  }

  /* a vote in the chamber: a short line above; the finger gets more than is drawn */
  .division {
    position: absolute;
    top: 0;
    width: 16px;
    height: 16px;
    margin-left: -8px;
    background: linear-gradient(var(--ink), var(--ink)) center 3px / 2px 12px no-repeat;
  }

  /* an election: a dot on the line, filled where its seats are worked out. Its room ends where that
     of a vote in the chamber begins, which often follows within weeks */
  .election {
    position: absolute;
    top: 16px;
    width: 24px;
    height: 32px;
    margin-left: -12px;
    z-index: 1;
  }
  .election::before {
    content: '';
    position: absolute;
    top: 2px;
    left: 6px;
    width: 12px;
    height: 12px;
    box-sizing: border-box;
    border: 2px solid var(--ink);
    border-radius: 50%;
    background: var(--paper);
  }
  .election.worked::before {
    background: var(--ink);
  }
  .election.pointed::before {
    box-shadow:
      0 0 0 3px var(--paper),
      0 0 0 5px var(--ink);
  }

  /* room for two lines, so that nothing under it moves */
  .status {
    margin: 16px 0 0;
    min-height: 3em;
    max-width: 680px;
    font-size: var(--size-list);
  }
  figcaption {
    margin-top: 8px;
    max-width: 680px;
    font-size: var(--size-small);
    color: var(--muted);
  }
  @media (max-width: 820px) {
    .lines {
      min-width: 780px;
    }
    .row {
      grid-template-columns: 140px minmax(0, 1fr);
    }
    .name {
      font-size: var(--size-small);
    }
  }
</style>
