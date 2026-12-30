<!-- One election, step by step. The picture fills the page and has two views, the chamber and the
     table. The steps are left, and right is only what the chosen step did. -->
<script lang="ts">
  import { onMount, tick } from 'svelte';
  import { goto } from '$app/navigation';
  import { cite, TEXTS, type Language } from '#lib/language.ts';
  import type { Column, Election } from '#lib/types.ts';
  import {
    getPhase,
    getProvision,
    getStepNumbers,
    getStepText,
    getStepTitle,
    getTitle,
    getUnitWords,
    hasSeatsByVotes
  } from '#lib/words.ts';
  import { toOutcome } from '#lib/outcome.ts';
  import { countGroups, getGroup, type Pick, type Shown } from '#lib/seats.ts';
  import Chamber from './Chamber.svelte';
  import SeatFacts from './SeatFacts.svelte';
  import SeatLook from './SeatLook.svelte';
  import Seats from './Seats.svelte';
  import './screen.css';

  let {
    election,
    language,
    folder,
    change
  }: { election: Election; language: Language; folder: string; change: string } = $props();

  const COLUMNS: Column[] = ['votes', 'share', 'won', 'entitlement', 'seats_list', 'overhang'];

  const texts = $derived(TEXTS[language]);
  const units = $derived(getUnitWords(election.unit, language));
  // a column no step of this law ever sets is left out
  const columns = $derived(
    COLUMNS.filter((column) =>
      election.steps.some((entry) => Object.values(entry.rows).some((row) => column in row))
    )
  );
  function getColumnName(column: Column): string {
    return column === 'votes' || column === 'won' ? units[column] : texts.columns[column];
  }
  const title = $derived(getTitle(election, language));
  const steps = $derived(election.steps);
  const last = $derived(steps.length - 1);
  const lead = $derived(texts.page.lead);

  // null until a step is chosen: the page opens with the result
  let chosen = $state<number | null>(null);
  const at = $derived(chosen ?? last);
  const step = $derived(steps[at]);
  // the views of the same state
  let view = $state<'chamber' | 'numbers' | 'lists'>('chamber');
  let picked = $state<Pick | null>(null);
  let shown = $state<Shown>('party');
  let isTwoTone = $state(false);
  const together = $derived(election.government?.parties ?? []);
  const outcome = $derived(toOutcome(election));
  // seats are told apart by list, overhang and levelling only where the law has them
  const looks = $derived(
    (['party', 'origin', 'win', 'close', 'extra'] as const).filter(
      (name) => hasSeatsByVotes(outcome) || (name !== 'origin' && name !== 'extra')
    )
  );
  const provisions = $derived({
    won: getProvisionOf('ElectOnePerUnit'),
    list: getProvisionOf('DeductUnitSeats')
  });
  let list: HTMLOListElement;
  let panel: HTMLElement;

  const whole = $derived(new Intl.NumberFormat(language));
  const tenth = $derived(
    new Intl.NumberFormat(language, { minimumFractionDigits: 1, maximumFractionDigits: 1 })
  );

  // the shape of the tallest chamber, whose room all of them take
  const shape = $derived.by(() => {
    const boxes = Object.values(election.drawings).map((drawing) =>
      (/viewBox="0 0 ([\d.]+) ([\d.]+)"/.exec(drawing) ?? []).slice(1).map(Number)
    );
    const [width, height] = boxes.reduce((most, box) => (box[1] / box[0] > most[1] / most[0] ? box : most));
    return `${width} / ${height}`;
  });
  const hasRounds = $derived(steps.some((entry) => (entry.round ?? 0) > 1));
  const places = $derived(Object.entries(election.places));
  const table = $derived(step.lists === null ? null : election.lists[step.lists]);
  // a party with one list for the whole has no seats in a single unit
  const withOneList = $derived(
    election.parties.filter((party) => election.lists.some((its) => '' in (its[party.id] ?? {})))
  );
  function getSeats(party: string, unit: string): number | undefined {
    return table?.[party]?.[unit];
  }

  function getProvisionOf(kind: string): string {
    const entry = steps.find((its) => its.kind.startsWith(kind));
    return entry ? getProvision(entry.provision, election.law.short, language) : '';
  }

  /** Choose the step the address names, `#step-8`; any other address keeps what is shown. */
  function follow(): void {
    const match = /^#step-(\d+)$/.exec(location.hash);
    const number = match ? Number(match[1]) : 0;
    if (number < 1 || number > steps.length) return;
    chosen = number - 1;
    show(chosen);
  }
  function choose(place: number): void {
    chosen = Math.max(0, Math.min(last, place));
    void goto(`#step-${chosen + 1}`, { shallow: true, replace: true });
    show(chosen);
  }
  /** Bring a step into sight where the list scrolls by itself. The page never scrolls. */
  function show(place: number): void {
    if (getComputedStyle(panel).overflowY !== 'auto') return;
    const box = panel.getBoundingClientRect();
    const row = list.querySelectorAll('button')[place].getBoundingClientRect();
    if (row.top < box.top) panel.scrollTop -= box.top - row.top + 8;
    if (row.bottom > box.bottom) panel.scrollTop += row.bottom - box.bottom + 8;
  }
  async function move(event: KeyboardEvent): Promise<void> {
    const by = { ArrowDown: 1, ArrowUp: -1 }[event.key];
    if (!by) return;
    event.preventDefault();
    choose(at + by);
    await tick();
    list.querySelectorAll('button')[at].focus({ preventScroll: true });
  }
  onMount(follow);
</script>

<svelte:window onhashchange={follow} />

<svelte:head>
  <title>{title} | wahlwerk</title>
  <meta name="description" content={lead} />
  <meta property="og:title" content={title} />
  <meta property="og:description" content={lead} />
</svelte:head>

<main class="screen">
  <section class="list" bind:this={panel}>
    <h1>{title}</h1>
    <p class="lead">{lead}</p>
    <h2>{texts.page.steps}</h2>
    <!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
    <ol bind:this={list} onkeydown={move}>
      {#each steps as entry, place (place)}
        {const before = $derived(steps[place - 1])}
        <li class={{ phase: entry.phase !== before?.phase, in: entry.round !== null }}>
          {#if entry.phase !== before?.phase}<span class="name">{getPhase(entry.phase, language)}</span>{/if}
          {#if entry.round !== null && entry.round !== before?.round && hasRounds}
            <span class="round">{texts.page.round} {entry.round}</span>
          {/if}
          <button onclick={() => choose(place)} aria-current={place === at ? 'step' : undefined}>
            <span class="number">{place + 1}</span><span class="title"
              >{getStepTitle(entry.text, language)}</span
            >
            <span class="provision">{cite(entry.provision ?? '', language)}</span>
          </button>
        </li>
      {/each}
    </ol>
  </section>

  <section class="state">
    <div class="top">
      <!-- in the chamber the number stands in the drawing -->
      <p class={{ size: true, hidden: view === 'chamber' }}>
        <output>{at === last ? election.size : (step.size ?? '')}</output>
        {texts.page.seats}
      </p>
      <div class="views" role="group" aria-label={texts.page.views}>
        <button onclick={() => (view = 'chamber')} aria-pressed={view === 'chamber'}>
          {texts.page.chamber}
        </button>
        <button onclick={() => (view = 'numbers')} aria-pressed={view === 'numbers'}>
          {texts.page.numbers}
        </button>
        {#if places.length}
          <button onclick={() => (view = 'lists')} aria-pressed={view === 'lists'}>
            {texts.page.lists}
          </button>
        {/if}
      </div>
    </div>

    <div class={{ view: true, off: view !== 'chamber' }}>
      <div class="drawing" style:--shape={shape}>
        <Chamber
          drawing={election.drawings[at === last ? 'formed' : (step.size ?? '')]}
          label={texts.page.chamber}
          group={(seat, all) =>
            at === last ? getGroup(shown, outcome, together, seat, all) : 'first'}
          isTwoTone={isTwoTone && shown !== 'party' && at === last}
          isFaint={shown === 'together'}
          picked={at === last ? picked : null}
          pick={at === last ? (seat) => (picked = seat) : undefined}
        />
      </div>
      <div class="stack key">
        <p class={{ hidden: at === last }} aria-hidden={at === last}>{texts.page.open}</p>
        <div class={{ hidden: at !== last }} aria-hidden={at !== last}>
          <Seats result={election} {language} />
          <div class="tell">
            <SeatLook
              bind:shown
              bind:isTwoTone
              options={looks}
              unit={election.unit}
              count={(name) => countGroups(name, outcome, together)}
              {language}
            />
          </div>
        </div>
      </div>
    </div>

    <!-- svelte-ignore a11y_no_noninteractive_tabindex -- a box that scrolls needs the keyboard -->
    <div
      class={{ view: true, box: true, off: view !== 'numbers' }}
      role="region"
      aria-label={texts.page.table}
      tabindex={view === 'numbers' ? 0 : -1}
    >
      <table>
        <caption>{texts.page.caption}</caption>
        <thead>
          <tr>
            <th scope="col">{texts.columns.party}</th>
            {#each columns as column (column)}<th scope="col">{getColumnName(column)}</th>{/each}
            <th scope="col">{texts.page.official}</th>
          </tr>
        </thead>
        <tbody>
          {#each [...election.parties, null] as party (party?.id)}
            {const row = $derived(step.rows[party?.id ?? 'other'])}
            <tr class={{ out: !party && election.threshold !== null && at >= election.threshold }}>
              <th scope="row">
                <span
                  class="dot"
                  style={party && `background:light-dark(${party.colors[0]},${party.colors[1]})`}
                ></span>{party?.name ?? texts.page.others}
              </th>
              {#each columns as column (column)}
                {const value = $derived(row[column])}
                {#if value === undefined}
                  <td class="none">–</td>
                {:else}
                  <td class={{ new: step.changed.includes(column) }}>
                    {(column === 'share' ? tenth : whole).format(value)}
                  </td>
                {/if}
              {/each}
              <td>{party ? (election.official[party.id] ?? 0) : election.independent}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>

    {#if places.length}
      <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
      <div
        class={{ view: true, box: true, off: view !== 'lists' }}
        role="region"
        aria-label={texts.page.list_table}
        tabindex={view === 'lists' ? 0 : -1}
      >
        <table class="lists">
          <caption>
            <span class="stack">
              <span class={{ hidden: !table }} aria-hidden={!table}>{texts.page.list_caption}</span>
              <span class={{ hidden: table }} aria-hidden={!!table}>{texts.page.list_none}</span>
            </span>
          </caption>
          <thead>
            <tr>
              <th scope="col">Bezirk</th>
              {#each election.parties as party (party.id)}<th scope="col">{party.name}</th>{/each}
            </tr>
          </thead>
          <tbody>
            {#each places as [unit, name] (unit)}
              <tr>
                <th scope="row">{name}</th>
                {#each election.parties as party (party.id)}
                  {const seats = $derived(getSeats(party.id, unit))}
                  <td class={{ none: seats === undefined }}>{seats ?? '–'}</td>
                {/each}
              </tr>
            {/each}
            {#if withOneList.length}
              <tr>
                <th scope="row">{texts.page.whole}</th>
                {#each election.parties as party (party.id)}
                  {const seats = $derived(getSeats(party.id, ''))}
                  <td class={{ none: seats === undefined }}>{seats ?? '–'}</td>
                {/each}
              </tr>
            {/if}
          </tbody>
        </table>
      </div>
    {/if}

    <p class="source">
      {texts.page.source}: <a href={election.source.url}>{election.source.publisher}</a>,
      {election.source.licence === 'keine Lizenz angegeben'
        ? texts.page.no_licence
        : election.source.licence}, {texts.page.own}
      {#if election.winners === 'given'}{texts.page.given}{/if}
      {texts.page.built}
      {election.built}.
    </p>
  </section>

  <aside>
    <div class="move">
      <button onclick={() => choose(at - 1)} disabled={at === 0}>{texts.page.back}</button>
      <button onclick={() => choose(at + 1)} disabled={at === last}>{texts.page.next}</button>
    </div>
    <!-- All steps lie in one place and only the chosen one is seen, so the longest one keeps the
         room and nothing below moves. -->
    <div class="stack" aria-live="polite">
      {#each steps as entry, place (place)}
        <div class={{ hidden: place !== at }} aria-hidden={place !== at}>
          <h2>{place + 1}. {getStepTitle(entry.text, language)}</h2>
          <!-- eslint-disable-next-line svelte/no-at-html-tags -- our own texts -->
          <p>{@html getStepText(entry.text, language)}</p>
          {const numbers = $derived(getStepNumbers(entry, language))}
          {#if numbers.length}
            <table class="numbers">
              <tbody>
                {#each numbers as { name, value } (name)}
                  <tr><th scope="row">{name}</th><td>{value}</td></tr>
                {/each}
              </tbody>
            </table>
          {/if}
          <p class="law">{getProvision(entry.provision, election.law.short, language)}</p>
        </div>
      {/each}
    </div>
    <p class="more"><a href={change}>{texts.page.change}</a></p>
    <details>
      <summary>{texts.page.details}</summary>
      <p><a href={election.law.docs}>{texts.page.docs}</a></p>
      <p class="label">{texts.page.writes}</p>
      <p class="facts">{step.writes.join(', ')}</p>
    </details>
    <div class="fact">
      <SeatFacts
        pick={picked}
        {outcome}
        name={texts.page.final}
        slug={election.slug}
        {folder}
        unit={election.unit}
        places={election.places}
        {provisions}
        {language}
      />
    </div>
  </aside>
</main>

<style>
  .tell {
    margin-top: 16px;
    text-align: center;
  }
  .tell :global(.groups) {
    justify-content: center;
  }
  .tell :global(.fields),
  .tell :global(.signs) {
    justify-content: center;
  }
  .numbers {
    margin-top: 12px;
  }
  .numbers th {
    white-space: normal;
    line-height: 1.3;
    padding-block: 4px;
  }
  .numbers td {
    padding: 4px 0 4px 8px;
  }
  .fact {
    margin-top: 16px;
    padding-top: 16px;
    border-top: 1px solid var(--line);
  }
</style>
