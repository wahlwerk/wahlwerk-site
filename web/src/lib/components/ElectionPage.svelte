<!-- One election, step by step. The picture fills the page and has two views, the chamber and the
     table. The steps are left, and right is only what the chosen step did. -->
<script lang="ts">
  import { onMount, tick } from 'svelte';
  import { cite, fill, TEXTS, type Language } from '#lib/language.ts';
  import type { Column, Election, StepEntry } from '#lib/types.ts';

  let { election, language }: { election: Election; language: Language } = $props();

  const COLUMNS: Column[] = ['votes', 'share', 'won', 'entitlement', 'seats_list', 'overhang'];

  const texts = $derived(TEXTS[language]);
  const own = $derived(texts.elections[election.slug as keyof typeof texts.elections]);
  const steps = $derived(election.steps);
  const last = $derived(steps.length - 1);
  const lead = $derived(fill(own.lead, { steps: String(steps.length) }));

  // null until a step is chosen: the page opens with the result
  let chosen = $state<number | null>(null);
  const at = $derived(chosen ?? last);
  const step = $derived(steps[at]);
  // the two views of the same state
  let view = $state<'chamber' | 'numbers'>('chamber');
  let list: HTMLOListElement;
  let panel: HTMLElement;

  const whole = $derived(new Intl.NumberFormat(language));
  const tenth = $derived(
    new Intl.NumberFormat(language, { minimumFractionDigits: 1, maximumFractionDigits: 1 })
  );

  function getTitle(entry: StepEntry): string {
    return texts.steps[entry.text as keyof typeof texts.steps].title;
  }
  function getText(entry: StepEntry): string {
    const values = Object.fromEntries(
      Object.entries(entry.values).map(([name, value]) => [
        name,
        typeof value === 'number' ? whole.format(value) : value
      ])
    );
    return fill(texts.steps[entry.text as keyof typeof texts.steps].text, values);
  }
  function getPhase(entry: StepEntry): string {
    return texts.phases[entry.phase as keyof typeof texts.phases];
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
    history.replaceState(history.state, '', `#step-${chosen + 1}`);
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
  <title>{own.title} | wahlwerk</title>
  <meta name="description" content={lead} />
  <meta property="og:title" content={own.title} />
  <meta property="og:description" content={lead} />
</svelte:head>

<main>
  <section class="list" bind:this={panel}>
  <h1>{own.title}</h1>
  <p class="lead">{lead}</p>
    <h2>{texts.page.steps}</h2>
    <!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
    <ol bind:this={list} onkeydown={move}>
      {#each steps as entry, place (place)}
        {const before = $derived(steps[place - 1])}
        <li class={{ phase: entry.phase !== before?.phase, in: entry.round !== null }}>
          {#if entry.phase !== before?.phase}<span class="name">{getPhase(entry)}</span>{/if}
          {#if entry.round !== null && entry.round !== before?.round}
            <span class="round">{texts.page.round} {entry.round}</span>
          {/if}
          <button onclick={() => choose(place)} aria-current={place === at ? 'step' : undefined}>
            <span class="number">{place + 1}</span><span class="title">{getTitle(entry)}</span>
            <span class="provision">{cite(entry.provision, language)}</span>
          </button>
        </li>
      {/each}
    </ol>
  </section>

  <section class="state">
    <div class="top">
      <p class="size"><output>{step.size}</output> {texts.page.seats}</p>
      <div class="views" role="group" aria-label={texts.page.views}>
        <button onclick={() => (view = 'chamber')} aria-pressed={view === 'chamber'}>
          {texts.page.chamber}
        </button>
        <button onclick={() => (view = 'numbers')} aria-pressed={view === 'numbers'}>
          {texts.page.numbers}
        </button>
      </div>
    </div>

    <div class={{ view: true, off: view !== 'chamber' }}>
      <!-- eslint-disable-next-line svelte/no-at-html-tags -- drawn by the engine -->
      <div class="drawing">{@html election.drawings[at === last ? 'formed' : step.size]}</div>
      <div class="stack key">
        <p class={{ hidden: at === last }} aria-hidden={at === last}>{texts.page.open}</p>
        <ul class={{ hidden: at !== last }} aria-hidden={at !== last}>
          {#each election.parties as party (party.id)}
            <li>
              <span class="dot" style={`background:light-dark(${party.colors[0]},${party.colors[1]})`}
              ></span>{party.name} {party.seats}
            </li>
          {/each}
        </ul>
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
            {#each COLUMNS as column (column)}<th scope="col">{texts.columns[column]}</th>{/each}
          </tr>
        </thead>
        <tbody>
          {#each [...election.parties, null] as party (party?.id)}
            {const row = $derived(step.rows[party?.id ?? 'other'])}
            <tr class={{ out: !party && at >= election.threshold }}>
              <th scope="row">
                <span
                  class="dot"
                  style={party && `background:light-dark(${party.colors[0]},${party.colors[1]})`}
                ></span>{party?.name ?? texts.page.others}
              </th>
              {#each COLUMNS as column (column)}
                {const value = $derived(row[column])}
                {#if value === undefined}
                  <td class="none">–</td>
                {:else}
                  <td class={{ new: step.changed.includes(column) }}>
                    {(column === 'share' ? tenth : whole).format(value)}
                  </td>
                {/if}
              {/each}
            </tr>
          {/each}
        </tbody>
      </table>
    </div>

    <p class="source">
      {texts.page.source}: <a href={election.source.url}>{election.source.publisher}</a>,
      {election.source.licence}, {texts.page.own}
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
          <h2>{place + 1}. {getTitle(entry)}</h2>
          <!-- eslint-disable-next-line svelte/no-at-html-tags -- our own texts -->
          <p>{@html getText(entry)}</p>
          <p class="law">{cite(entry.provision, language)} {election.law.short}</p>
        </div>
      {/each}
    </div>
    <details>
      <summary>{texts.page.details}</summary>
      <p><a href={election.law.docs}>{texts.page.docs}</a></p>
      <p class="label">{texts.page.writes}</p>
      <p class="facts">{step.writes.join(', ')}</p>
    </details>
  </aside>
</main>
<style>
  /* One screen: the picture in the middle, a panel on each side that scrolls by itself. */
  main {
    display: grid;
    grid-template-columns: 372px minmax(0, 1fr) 300px;
    height: calc(100svh - 53px);
  }
  .list,
  .state,
  aside {
    overflow-y: auto;
    padding: 24px;
  }
  .list {
    border-right: 1px solid var(--line);
  }
  aside {
    border-left: 1px solid var(--line);
    font-size: var(--size-list);
  }
  h1 {
    font-size: var(--size-section);
    margin: 0 0 8px;
  }
  .lead {
    margin: 0 0 24px;
    font-size: var(--size-list);
    color: var(--muted);
  }

  /* the steps */
  ol {
    list-style: none;
    margin: 0;
    padding: 0;
    font-size: var(--size-list);
  }
  li.phase:not(:first-child) {
    border-top: 1px solid var(--line);
    margin-top: 8px;
    padding-top: 8px;
  }
  .name,
  .round {
    display: block;
    font-size: var(--size-small);
    line-height: 22px;
  }
  .name {
    font-weight: 600;
  }
  .round {
    color: var(--faint);
    padding-left: 48px;
  }
  li button {
    display: grid;
    grid-template-columns: 24px 1fr auto;
    gap: 8px;
    width: 100%;
    padding: 3px 8px 3px 0;
    align-items: baseline;
  }
  li.in button {
    padding-left: 16px;
  }
  .number {
    font-size: var(--size-small);
    color: var(--muted);
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  .provision {
    font-size: var(--size-law);
    color: var(--law);
    white-space: nowrap;
  }
  li button:hover .title {
    text-decoration: underline;
    text-underline-offset: 3px;
    text-decoration-thickness: 1px;
  }
  li button[aria-current] {
    background: var(--law-soft);
  }
  li button[aria-current] .title {
    font-weight: 600;
  }

  /* the picture and its two views */
  .state {
    display: grid;
    grid-template-rows: auto 1fr auto;
    row-gap: 16px;
  }
  .top {
    display: flex;
    justify-content: space-between;
    align-items: end;
  }
  .size {
    margin: 0;
  }
  output {
    font-size: var(--size-number);
    line-height: 1;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }
  .views {
    display: flex;
    border: 1px solid var(--control);
    border-radius: 4px;
  }
  .views button {
    min-width: 88px;
    height: 42px;
    padding: 0 12px;
    text-align: center;
    white-space: nowrap;
    font-size: var(--size-list);
  }
  .views button[aria-pressed='true'] {
    background: var(--ink);
    color: var(--paper);
  }
  /* both views lie in the same place */
  .view {
    grid-area: 2 / 1;
    min-width: 0;
    align-self: center;
  }
  .off {
    visibility: hidden;
  }
  .drawing {
    display: flex;
    justify-content: center;
  }
  /* as large as the window allows, in the shape of the drawing */
  .drawing :global(svg) {
    width: min(100%, 860px, (100svh - 330px) * 1.88);
    height: auto;
  }
  /* the number above says it, in the language of the page */
  .drawing :global(.label) {
    display: none;
  }
  .key {
    margin-top: 16px;
    justify-items: center;
    font-size: var(--size-list);
  }
  .key p {
    margin: 0;
    color: var(--muted);
  }
  .key ul {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 4px 24px;
    font-variant-numeric: tabular-nums;
  }
  .source {
    margin: 0;
    font-size: var(--size-small);
    color: var(--muted);
  }
  .box {
    width: 100%;
    max-width: 860px;
    justify-self: center;
    overflow-x: auto;
    /* a shadow only at the edge where more follows */
    background:
      linear-gradient(90deg, var(--paper) 30%, transparent) 0 0 / 32px 100% no-repeat local,
      linear-gradient(270deg, var(--paper) 30%, transparent) 100% 0 / 32px 100% no-repeat local,
      linear-gradient(90deg, var(--line), transparent) 0 0 / 12px 100% no-repeat scroll,
      linear-gradient(270deg, var(--line), transparent) 100% 0 / 12px 100% no-repeat scroll;
  }
  table {
    border-collapse: collapse;
    width: 100%;
    font-size: var(--size-list);
    font-variant-numeric: tabular-nums;
  }
  caption {
    caption-side: bottom;
    text-align: left;
    font-size: var(--size-small);
    color: var(--muted);
    padding-top: 8px;
  }
  thead th {
    font-weight: 400;
    font-size: var(--size-small);
    color: var(--muted);
    text-align: right;
    vertical-align: bottom;
    padding: 0 8px 8px;
    line-height: 1.3;
  }
  thead th:nth-child(2) {
    min-width: 80px;
  }
  td {
    text-align: right;
    padding: 7px 8px;
  }
  tbody th {
    font-weight: 400;
    white-space: nowrap;
  }
  thead th:first-child,
  tbody th {
    text-align: left;
    padding-left: 0;
  }
  tbody tr {
    border-top: 1px solid var(--line);
  }
  td.new {
    background: var(--law-soft);
  }
  td.none,
  tr.out > * {
    color: var(--faint);
  }
  .dot {
    display: inline-block;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    margin-right: 8px;
    border: 1px solid var(--muted);
  }

  /* the chosen step */
  .move {
    display: flex;
    gap: 8px;
    margin: 0 0 24px;
  }
  .move button {
    flex: 1;
    height: 44px;
    border: 1px solid var(--control);
    border-radius: 4px;
    text-align: center;
    white-space: nowrap;
  }
  .move button:disabled {
    color: var(--faint);
    border-color: var(--line);
    cursor: default;
  }
  .stack {
    display: grid;
  }
  .stack > * {
    grid-area: 1 / 1;
  }
  .hidden {
    visibility: hidden;
  }
  .stack h2 {
    font-size: var(--size-text);
    margin: 0;
  }
  aside .stack p {
    margin: 8px 0 0;
  }
  .stack .law {
    color: var(--law);
  }
  details {
    margin-top: 24px;
    border-top: 1px solid var(--line);
  }
  summary {
    line-height: 44px;
    cursor: pointer;
  }
  details p {
    margin: 0 0 8px;
  }
  .label {
    font-size: var(--size-small);
    color: var(--muted);
  }
  details .label {
    margin: 0;
  }
  .facts {
    font: var(--size-small) / 1.5 var(--font-mono);
    overflow-wrap: anywhere;
  }

  /* Too narrow or too low for one screen: the page scrolls, the right panel goes under the
     picture. */
  @media (max-width: 1160px), (max-height: 640px) {
    main {
      grid-template-columns: 372px minmax(0, 1fr);
      height: auto;
    }
    .list,
    .state,
    aside {
      overflow: visible;
    }
    .list {
      grid-row: span 2;
    }
    .drawing :global(svg) {
      width: min(100%, 640px);
    }
    aside {
      border-left: 0;
      border-top: 1px solid var(--line);
    }
  }
  @media (max-width: 820px) {
    main {
      display: flex;
      flex-direction: column;
      padding: 0 16px 76px;
    }
    .list,
    .state,
    aside {
      display: contents;
    }
    h1 {
      margin-top: 16px;
    }
    .lead {
      margin-bottom: 16px;
    }
    .view {
      align-self: stretch;
      margin-top: 16px;
    }
    .off {
      display: none;
    }
    aside .stack {
      margin-top: 24px;
    }
    .list h2,
    ol {
      order: 1;
    }
    .list h2 {
      margin-top: 32px;
    }
    .source {
      order: 2;
      margin-top: 24px;
    }
    li button {
      min-height: 44px;
      align-items: center;
    }
    .key ul {
      gap: 4px 16px;
    }
    .move {
      position: fixed;
      left: 0;
      right: 0;
      bottom: 0;
      margin: 0;
      padding: 8px 16px;
      background: var(--paper);
      border-top: 1px solid var(--line);
    }
    details a {
      line-height: 44px;
    }
  }
</style>
