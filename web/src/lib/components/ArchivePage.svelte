<!-- What is on record for every election of the archive: a timeline on top, the same as a table below. -->
<script lang="ts">
  import {
    ASPECTS,
    chooseBodies,
    chooseElections,
    getCountry,
    getKey,
    getYear,
    hasAspect,
    LEVELS,
    type Aspect,
    type Chosen,
    type Level
  } from '#lib/archive.ts';
  import { fill, TEXTS, type Language } from '#lib/language.ts';
  import type { Archive, ArchiveEntry } from '#lib/types.ts';
  import { getDay, getTitle } from '#lib/words.ts';
  import Timeline from './Timeline.svelte';

  let {
    archive,
    language,
    electionAddress,
    lawAddress
  }: {
    archive: Archive;
    language: Language;
    electionAddress: (slug: string) => string;
    lawAddress: (page: string) => string;
  } = $props();

  const texts = $derived(TEXTS[language]);
  const words = $derived(texts.archive);
  const lead = $derived(
    fill(words.lead, {
      count: String(archive.elections.length),
      worked: String(archive.elections.filter(({ slug }) => slug !== null).length)
    })
  );

  // ------------------------------------------------------------------
  // What can be chosen
  // ------------------------------------------------------------------
  const allCountries = $derived(
    [...new Set(archive.elections.map(({ body }) => getCountry(body)))]
      .map((key) => ({ key, name: (texts.countries as Record<string, string>)[key] }))
      .sort((one, other) => one.name.localeCompare(other.name, language))
  );
  const days = $derived(
    archive.elections.flatMap(({ day, divisions }) => [day, ...divisions.map((its) => its.day)])
  );
  const first = $derived(Math.min(...days.map(getYear)));
  const last = $derived(Math.max(...days.map(getYear)));
  /** The years a reader can begin with: the first one, then every tenth that is not close to it. */
  const starts = $derived.by(() => {
    const found = [first];
    for (let year = Math.ceil((first + 5) / 10) * 10; year < last; year += 10) found.push(year);
    return found;
  });

  let hidden = $state<string[]>([]);
  let levels = $state<Level[]>([...LEVELS]);
  let aspects = $state<Aspect[]>([]);
  let since = $state<number | null>(null);
  const chosen = $derived<Chosen>({
    countries: allCountries.map(({ key }) => key).filter((key) => !hidden.includes(key)),
    levels,
    aspects,
    since: since ?? first
  });

  /** Take a name out of a list, or put it in. */
  function toggle<Name>(names: Name[], name: Name): Name[] {
    return names.includes(name) ? names.filter((its) => its !== name) : [...names, name];
  }

  // ------------------------------------------------------------------
  // What is shown
  // ------------------------------------------------------------------
  const countries = $derived(chooseBodies(archive.elections, chosen, language));
  const getElections = $derived(
    (body: string): ArchiveEntry[] => chooseElections(archive.elections, body, chosen)
  );
  const bodies = $derived(
    countries.flatMap((country) =>
      country.regions.flatMap(({ items }) =>
        items.map((body) => ({ body, country: country.name, elections: getElections(body) }))
      )
    )
  );
  const isEmpty = $derived(bodies.every(({ elections }) => elections.length === 0));

  /** An election in one sentence: which it is, and what is on record for it. */
  function describe(entry: ArchiveEntry): string {
    const list = [
      words.votes,
      ...ASPECTS.filter((aspect) => hasAspect(entry, aspect)).map((aspect) => words.aspects[aspect])
    ];
    return fill(words.election, { title: getTitle(entry, language), list: list.join(', ') });
  }

  /** The election that is pointed at, in the timeline or in the table. */
  let pointed = $state<string | null>(null);
</script>

<svelte:head>
  <title>{words.title} | wahlwerk</title>
  <meta name="description" content={lead} />
  <meta property="og:title" content={words.title} />
  <meta property="og:description" content={lead} />
</svelte:head>

{#snippet mark(isThere: boolean)}
  <span class={['mark', { there: isThere }]} aria-hidden="true">{isThere ? '' : '–'}</span><span
    class="spoken">{isThere ? words.yes : words.no}</span
  >
{/snippet}

<main class="frame">
  <h1>{words.title}</h1>
  <p class="lead">{lead}</p>

  <section class="filters" aria-label={words.filters}>
    <div role="group" aria-labelledby="pick-countries">
      <span id="pick-countries">{words.countries}</span>
      {#each allCountries as { key, name } (key)}
        <button aria-pressed={!hidden.includes(key)} onclick={() => (hidden = toggle(hidden, key))}
          >{name}</button
        >
      {/each}
    </div>
    <div role="group" aria-labelledby="pick-levels">
      <span id="pick-levels">{words.levels}</span>
      {#each LEVELS as level (level)}
        <button aria-pressed={levels.includes(level)} onclick={() => (levels = toggle(levels, level))}
          >{words.level[level]}</button
        >
      {/each}
    </div>
    <div role="group" aria-labelledby="pick-years">
      <span id="pick-years">{words.since}</span>
      {#each starts as year (year)}
        <button aria-pressed={chosen.since === year} onclick={() => (since = year)}>{year}</button>
      {/each}
    </div>
    <div role="group" aria-labelledby="pick-aspects">
      <span id="pick-aspects">{words.with}</span>
      {#each ASPECTS as aspect (aspect)}
        <button
          aria-pressed={aspects.includes(aspect)}
          onclick={() => (aspects = toggle(aspects, aspect))}>{words.aspects[aspect]}</button
        >
      {/each}
    </div>
  </section>

  <section>
    <h2>{words.timeline}</h2>
    <Timeline
      {countries}
      {getElections}
      laws={archive.laws}
      since={chosen.since}
      {last}
      {describe}
      bind:pointed
      {language}
      {electionAddress}
      {lawAddress}
    />
  </section>

  <section>
    <h2>{words.table}</h2>
    <div class="wide">
      <table>
        <caption>{words.notes}</caption>
        <thead>
          <tr>
            <th scope="col">{words.election_head}</th>
            <th scope="col">{words.votes}</th>
            {#each ASPECTS as aspect (aspect)}
              <th scope="col" class={{ count: aspect === 'divisions' }}>{words.aspects[aspect]}</th>
            {/each}
          </tr>
        </thead>
        {#each bodies.filter(({ elections }) => elections.length) as { body, country, elections } (body)}
          <tbody>
            <tr class="body">
              <th scope="rowgroup" colspan={ASPECTS.length + 2}
                >{country}, {(texts.bodies as Record<string, string>)[body]}</th
              >
            </tr>
            {#each elections as entry (entry.day)}
              <tr
                id={getKey(entry)}
                class={{ pointed: pointed === getKey(entry) }}
                onpointerenter={() => (pointed = getKey(entry))}
                onpointerleave={() => (pointed = null)}
              >
                <th scope="row">
                  {#if entry.slug}
                    <a href={electionAddress(entry.slug)}>{getDay(entry.day, language)}</a>
                  {:else}
                    {getDay(entry.day, language)}
                  {/if}
                </th>
                <td>
                  <a class="source" href={entry.source.url} title={entry.source.publisher}
                    >{@render mark(true)}</a
                  >
                </td>
                <td class="law">
                  {#if entry.law}{entry.law.short}{:else}{@render mark(false)}{/if}
                </td>
                {#each ['published', 'worked', 'members', 'head'] as const as aspect (aspect)}
                  <td>{@render mark(hasAspect(entry, aspect))}</td>
                {/each}
                <td class="count">
                  {#if entry.divisions.length}{entry.divisions.length}{:else}{@render mark(false)}{/if}
                </td>
              </tr>
            {/each}
          </tbody>
        {/each}
        {#if isEmpty}
          <tbody>
            <tr><td colspan={ASPECTS.length + 2}>{words.none}</td></tr>
          </tbody>
        {/if}
      </table>
    </div>
  </section>
</main>

<style>
  main {
    padding-bottom: 48px;
  }
  .lead {
    max-width: 680px;
  }
  section {
    margin-top: 48px;
  }
  h2 {
    font-size: var(--size-section);
    margin-bottom: 16px;
  }

  /* what is chosen: one line per kind of choice */
  .filters {
    margin-top: 24px;
    display: grid;
    gap: 8px;
  }
  .filters div {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }
  .filters span {
    width: 184px;
    font-size: var(--size-small);
    color: var(--muted);
  }
  .filters button {
    height: 34px;
    padding: 0 10px;
    border: 1px solid var(--line);
    border-radius: 4px;
    white-space: nowrap;
    font-size: var(--size-list);
    font-variant-numeric: tabular-nums;
    color: var(--muted);
  }
  .filters button[aria-pressed='true'] {
    border-color: var(--ink);
    color: var(--ink);
    background: var(--surface);
  }

  .wide {
    overflow-x: auto;
  }
  table {
    border-collapse: collapse;
    min-width: 100%;
    font-size: var(--size-list);
    font-variant-numeric: tabular-nums;
  }
  caption {
    caption-side: bottom;
    text-align: left;
    max-width: 680px;
    padding-top: 16px;
    font-size: var(--size-small);
    color: var(--muted);
  }
  th,
  td {
    padding: 8px 24px 8px 0;
    text-align: left;
    font-weight: 400;
    white-space: nowrap;
  }
  thead th {
    font-size: var(--size-small);
    color: var(--muted);
    vertical-align: bottom;
  }
  /* a law that goes by its title may take two lines */
  td.law {
    max-width: 320px;
    white-space: normal;
  }
  .count {
    text-align: right;
    padding-right: 0;
  }
  tr.body th {
    padding-top: 24px;
    font-weight: 600;
  }
  thead tr,
  tbody tr:not(:last-child) {
    border-bottom: 1px solid var(--line);
  }
  tr.pointed {
    background: var(--surface);
  }

  /* on record is a dot, not on record a dash; the word stands beside it for a reader that speaks */
  .mark {
    display: inline-block;
    width: 10px;
    color: var(--faint);
    text-align: center;
  }
  .mark.there {
    height: 10px;
    border-radius: 50%;
    background: var(--ink);
  }
  .spoken {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }
  td {
    position: relative;
  }
  .source {
    display: inline-block;
    text-decoration: none;
  }
  @media (max-width: 820px) {
    .filters span {
      width: 100%;
    }
  }
</style>
