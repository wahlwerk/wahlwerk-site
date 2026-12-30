<!-- One election: its votes and a law, chosen left, and what they lead to step by step. In the
     middle is the chamber as it fills, and under it the numbers known after the chosen step. Right
     is what the step did, who has a majority, and what the chosen seat is. -->
<script lang="ts">
  import { onMount, tick } from 'svelte';
  import { goto } from '$app/navigation';
  import { cite, fill, TEXTS, type Language } from '#lib/language.ts';
  import type { Choice, Column, Election, MajorityKind, Outcome, Plan } from '#lib/types.ts';
  import {
    getAssumed,
    getDay,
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
  import {
    countGroups,
    getGroup,
    SHOWN,
    type Group,
    type Pick,
    type Shown
  } from '#lib/seats.ts';
  import { Walk } from '#lib/walk.svelte.ts';
  import Builder from './Builder.svelte';
  import { pointAtParty } from '#lib/point.ts';
  import { groupByRegion } from '#lib/regions.ts';
  import Chamber from './Chamber.svelte';
  import SeatFacts from './SeatFacts.svelte';
  import SeatLook from './SeatLook.svelte';
  import StepData from './StepData.svelte';
  import Seats from './Seats.svelte';
  import './screen.css';

  let {
    election,
    elections,
    laws,
    language,
    folder,
    all,
    change
  }: {
    election: Election;
    elections: Choice[];
    /** The laws that can be run on these votes, the one in force first. */
    laws: { id: string; short: string; docs: string }[];
    language: Language;
    folder: string;
    /** The address of the list of all elections, and of the page on which this one is changed. */
    all: string;
    change: string;
  } = $props();

  const COLUMNS: Column[] = [
    'votes',
    'share',
    'won',
    'entitlement',
    'seats_list',
    'overhang',
    'given',
    'part'
  ];
  /** Width by height of the room a seating plan takes. */
  const RATIOS: Record<Plan, number> = {
    semicircle: 1.85,
    horseshoe: 0.93,
    circle: 1,
    opposing_benches: 1.85,
    classroom: 1.05
  };

  // svelte-ignore state_referenced_locally -- the route makes a new page for every election
  const walk = new Walk(
    election,
    laws.map((law) => law.id),
    folder
  );
  const { result, steps, at, last, step, isLast, picture } = $derived({
    result: walk.result,
    steps: walk.result.steps,
    at: walk.at,
    last: walk.last,
    step: walk.step,
    isLast: walk.isLast,
    picture: walk.picture
  });

  const texts = $derived(TEXTS[language]);
  const units = $derived(getUnitWords(election.unit, language));
  const law = $derived(laws.find(({ id }) => id === walk.lawShown) ?? laws[0]);
  const title = $derived(getTitle(election, language));
  const lead = $derived(texts.page.lead);
  const regions = $derived(
    groupByRegion(elections, ({ body }) => body, language).flatMap(({ regions }) => regions)
  );
  const lawRegions = $derived(
    groupByRegion(laws, ({ id }) => id, language).flatMap(({ regions }) => regions)
  );

  // a column no step of this law ever sets is left out; without seats by votes, the seats given
  // are those won
  const hasLists = $derived(steps.some((entry) => entry.changed.includes('entitlement')));
  const columns = $derived(
    COLUMNS.filter(
      (column) =>
        steps.some((entry) => Object.values(entry.rows).some((row) => column in row)) &&
        (column !== 'given' || hasLists)
    )
  );
  function write(column: Column, value: number): string {
    return (column === 'share' || column === 'part' ? tenth : whole).format(value);
  }
  /** The longest number of each column in any step. Its room is kept, so that no column moves. */
  const rooms = $derived(
    Object.fromEntries(
      columns.map((column) => {
        const values = steps.flatMap((entry) =>
          Object.values(entry.rows).map((row) => row[column])
        );
        const lengths = values.map((its) =>
          its === undefined ? 1 : write(column, its).length
        );
        return [column, Math.max(...lengths)];
      })
    )
  );
  function getColumnName(column: Column): string {
    return column === 'votes' || column === 'won' ? units[column] : texts.columns[column];
  }

  // ------------------------------------------------------------------
  // The chamber
  // ------------------------------------------------------------------
  // svelte-ignore state_referenced_locally
  let plan = $state<Plan>(election.plan);
  let hasSeats = $state(true);
  let shown = $state<Shown>('party');
  let isTwoTone = $state(false);
  let majority = $state<MajorityKind | number>('half');
  // svelte-ignore state_referenced_locally -- the government, until the reader chooses parties
  let together = $state<string[]>(election.government?.parties ?? []);
  let picked = $state<Pick | null>(null);
  let side = $state<'step' | 'majority' | 'seat'>('step');
  let isMounted = $state(false);

  const outcome = $derived(toOutcome(result));
  // seats are told apart by list, overhang and levelling only where the law has them
  const looks = $derived(
    SHOWN.filter((name) => hasSeatsByVotes(outcome) || (name !== 'origin' && name !== 'extra'))
  );
  /** The seats of the chamber that is drawn: given, owed to a party, and still open. */
  const filled = $derived.by(() => {
    if (picture.isLast) return null;
    const counts = { given: 0, owed: 0, open: 0 };
    for (const [party, seats, given] of picture.seats) {
      counts.given += given;
      counts[party === null ? 'open' : 'owed'] += seats - given;
    }
    return counts;
  });
  function getLook(pick: Pick, seats: number): Group {
    if (picture.isLast) return getGroup(shown, outcome, together, pick, seats);
    const its = picture.seats.find(([party]) => party === pick.party);
    return its && pick.number <= its[2] ? 'first' : 'second';
  }
  /** The chosen seat, where the chamber that is drawn has it. */
  const chosen = $derived(
    picked && picture.seats.some(([party, seats]) => party === picked?.party && picked.number <= seats)
      ? picked
      : null
  );
  /** On the way a seat is known as soon as it is won in a unit, and in the end every seat. Every
   *  seat can be chosen; of one that is not known the page says so. */
  function isKnown(pick: Pick): boolean {
    if (picture.isLast) return true;
    const won = pick.party === null ? 0 : (result.seats[pick.party]?.won.length ?? 0);
    return pick.number <= won && getLook(pick, 0) === 'first';
  }
  /** The chamber as it stands after the step, to be asked for majorities like the result. */
  const now = $derived.by((): Outcome => {
    const needed = step.needed ?? { half: 0, three_fifths: 0, two_thirds: 0 };
    const get = (kind: MajorityKind) => ({ needed: needed[kind], groups: [] });
    const given = new Map(step.seats.map(([party, , its]) => [party, its]));
    return {
      size: step.seats.reduce((sum, [, seats]) => sum + seats, 0),
      parties: result.parties.map((party) => ({ ...party, seats: given.get(party.id) ?? 0 })),
      independent: given.get(null) ?? 0,
      assumed: [],
      seats: {},
      shares: {},
      majorities: {
        half: get('half'),
        three_fifths: get('three_fifths'),
        two_thirds: get('two_thirds')
      }
    };
  });
  const provisions = $derived({
    won: getProvisionOf('ElectOnePerUnit'),
    list: getProvisionOf('DeductUnitSeats')
  });

  // ------------------------------------------------------------------
  // The numbers
  // ------------------------------------------------------------------
  const whole = $derived(new Intl.NumberFormat(language));
  const tenth = $derived(
    new Intl.NumberFormat(language, { minimumFractionDigits: 1, maximumFractionDigits: 1 })
  );
  const hasRounds = $derived(steps.some((entry) => (entry.round ?? 0) > 1));
  /** The rounds of a loop, each from its first step to its last, with the size it divides. The
   *  chamber can have more seats than that, by the overhang that is left. */
  const rounds = $derived.by(() => {
    const found: { first: number; last: number; size: number | null }[] = [];
    if (!hasRounds) return found;
    steps.forEach((entry, place) => {
      if (entry.round === null) return;
      const before = steps[place - 1];
      if (before?.round === entry.round && before.phase === entry.phase) {
        Object.assign(found[found.length - 1], { last: place, size: entry.size });
      } else {
        found.push({ first: place, last: place, size: entry.size });
      }
    });
    return found;
  });
  /** The round a step belongs to. Only that of the chosen step lists its steps. */
  function getRound(place: number): (typeof rounds)[number] | undefined {
    return rounds.find(({ first, last }) => first <= place && place <= last);
  }
  const open = $derived(getRound(at));
  const places = $derived(
    result.lists.some((its) => Object.values(its).some((units) => Object.keys(units).some(Boolean)))
      ? Object.entries(election.places)
      : []
  );
  const table = $derived(step.lists === null ? null : result.lists[step.lists]);
  // what the step has changed in the seats of the lists is marked as well
  const tableBefore = $derived.by(() => {
    const before = steps[at - 1]?.lists ?? null;
    return before === null ? null : result.lists[before];
  });
  // a party with one list for the whole has no seats in a single unit
  const withOneList = $derived(
    result.parties.filter((party) => result.lists.some((its) => '' in (its[party.id] ?? {})))
  );

  function getProvisionOf(kind: string): string {
    const entry = steps.find((its) => its.kind.startsWith(kind));
    return entry ? getProvision(entry.provision, law.short, language) : '';
  }

  // ------------------------------------------------------------------
  // Choosing
  // ------------------------------------------------------------------
  let list: HTMLOListElement;
  let panel: HTMLElement;

  function follow(): void {
    walk.follow(location.hash.slice(1));
    void tick().then(show);
  }
  function choose(place: number): void {
    walk.setStep(place);
    void goto(`#${walk.address}`, { shallow: true, replace: true });
    // its round opens first
    void tick().then(show);
  }
  function setLaw(id: string): void {
    picked = null;
    void walk.setLaw(id).then(() => goto(`#${walk.address}`, { shallow: true, replace: true }));
  }
  /** Go to another election, and take the law along where it can be run there too. */
  function setElection(slug: string): void {
    const its = elections.find((other) => other.slug === slug);
    const isKept = !walk.isOwn && its?.offered.includes(walk.law);
    void goto(`${all}/${slug}/${isKept ? `#${walk.law}` : ''}`);
  }
  /** Bring the chosen step into sight where the list scrolls by itself. The page never scrolls. */
  function show(): void {
    const chosen = list.querySelector('button[aria-current]');
    if (!chosen || getComputedStyle(panel).overflowY !== 'auto') return;
    const box = panel.getBoundingClientRect();
    const row = chosen.getBoundingClientRect();
    if (row.top < box.top) panel.scrollTop -= box.top - row.top + 8;
    if (row.bottom > box.bottom) panel.scrollTop += row.bottom - box.bottom + 8;
  }
  async function move(event: KeyboardEvent): Promise<void> {
    const by = { ArrowDown: 1, ArrowUp: -1 }[event.key];
    if (!by) return;
    event.preventDefault();
    choose(at + by);
    await tick();
    list.querySelector<HTMLElement>('button[aria-current]')?.focus({ preventScroll: true });
  }
  onMount(() => {
    follow();
    isMounted = true;
  });
  $effect(() => {
    if (isMounted) walk.draw({ plan, left: together, majority, hasSeats });
  });
  $effect(() => {
    if (isMounted) walk.askGroups(majority);
  });
</script>

<svelte:window onhashchange={follow} />

<svelte:head>
  <title>{title} | wahlwerk</title>
  <meta name="description" content={lead} />
  <meta property="og:title" content={title} />
  <meta property="og:description" content={lead} />
</svelte:head>

<main class="screen walk" {@attach pointAtParty}>
  <section class="list" bind:this={panel}>
    <h1>{title}</h1>
    <p class="lead">{lead}</p>
    <div class="choose">
      <label
        >{texts.try.votes}
        <select value={election.slug} onchange={(event) => setElection(event.currentTarget.value)}>
          {#each regions as region (region.key)}
            <optgroup label={region.label}>
              {#each region.items as its (its.slug)}
                <option value={its.slug}
                  >{texts.lands[its.land as keyof typeof texts.lands]}, {getDay(its.day, language)}</option>
              {/each}
            </optgroup>
          {/each}
        </select></label
      >
      <label
        >{texts.try.law}
        <select bind:value={() => walk.law, setLaw}>
          {#each lawRegions as region (region.key)}
            <optgroup label={region.label}>
              {#each region.items as { id, short } (id)}
                <option value={id}
                  >{short}{id === election.law.id ? ` (${texts.try.in_force})` : ''}</option
                >
              {/each}
            </optgroup>
          {/each}
        </select></label
      >
      <p class={{ status: true, bad: walk.notice }} role="status">
        {#if walk.notice}
          {texts.page[walk.notice]}
          {#if walk.notice === 'failed'}
            <button class="link" onclick={() => walk.retry()}>{texts.try.again}</button>
          {/if}
        {:else if walk.state !== 'done'}
          {texts.try[walk.state]}
        {:else if !walk.isOwn}
          {texts.page.law_other} {getAssumed(result.assumed, language)}
        {/if}
      </p>
    </div>
    <h2>{texts.page.steps}</h2>
    <!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
    <ol bind:this={list} onkeydown={move}>
      {#each steps as entry, place (place)}
        {const before = $derived(steps[place - 1])}
        {const round = $derived(getRound(place))}
        {const isListed = $derived(!round || round === open)}
        {#if isListed || round?.first === place || entry.phase !== before?.phase}
          <li class={{ phase: entry.phase !== before?.phase, in: entry.round !== null }}>
            {#if entry.phase !== before?.phase}<span class="name">{getPhase(entry.phase, language)}</span>{/if}
            {#if entry.left_out && round?.first === place}
              <span class="round"
                >{fill(texts.page.left_out, { number: whole.format(entry.left_out) })}</span
              >
            {/if}
            {#if round?.first === place}
              <!-- a round is one line; it leads to the chamber after it -->
              <button class="fold" aria-expanded={round === open} onclick={() => choose(round.last)}>
                <span class="number" aria-hidden="true">{round === open ? '−' : '+'}</span><span
                  class="title">{texts.page.round} {entry.round}</span
                >
                {#if round.size !== null}
                  <span class="total"
                    >{fill(texts.page.round_size, { size: whole.format(round.size) })}</span
                  >
                {/if}
              </button>
            {/if}
            {#if isListed}
              <button onclick={() => choose(place)} aria-current={place === at ? 'step' : undefined}>
                <span class="number">{place + 1}</span><span class="title"
                  >{getStepTitle(entry.text, language)}</span
                >
                <span class="provision">{cite(entry.provision ?? '', language)}</span>
              </button>
            {/if}
          </li>
        {/if}
      {/each}
    </ol>
  </section>

  <section class={{ state: true, old: walk.isOld }}>
    <div class="look">
      <SeatLook
        bind:shown
        bind:isTwoTone
        bind:plan
        bind:hasSeats
        options={looks}
        {filled}
        unit={election.unit}
        count={(name) => countGroups(name, outcome, together)}
        {language}
      >
        <div class="drawing" style:--ratio={RATIOS[picture.plan]}>
          <Chamber
            drawing={picture.svg}
            label={fill(texts.page.after, { number: String(at + 1), all: String(steps.length) })}
            election={election.slug}
            group={getLook}
            isTwoTone={isTwoTone && shown !== 'party' && picture.isLast}
            isSecondSmall={shown === 'together' && picture.isLast}
            raised={together}
            picked={chosen}
            pick={hasSeats
              ? (seat) => {
                  picked = seat;
                  if (seat) side = 'seat';
                }
              : undefined}
          />
        </div>
        <div class="legend">
          <Seats
            result={now}
            {language}
            digits={String(result.size).length}
            hasIndependent={result.independent > 0}
          />
        </div>
      </SeatLook>
    </div>

    <div class="numbers">
      <h2>{texts.page.result}</h2>
      <p class="after">
        {fill(texts.page.after, { number: String(at + 1), all: String(steps.length) })}:
        {getStepTitle(step.text, language)}
      </p>
      <!-- svelte-ignore a11y_no_noninteractive_tabindex -- a box that scrolls needs the keyboard -->
      <div class="box" role="region" aria-label={texts.page.table} tabindex="0">
        <table>
          <caption>{texts.page.caption}</caption>
          <thead>
            <tr>
              <th scope="col">{texts.columns.party}</th>
              {#each columns as column (column)}
                <th scope="col"
                  ><span class="room" style:width={`${rooms[column]}ch`}></span>{getColumnName(
                    column
                  )}</th
                >
              {/each}
              <th scope="col">{texts.page.official}</th>
            </tr>
          </thead>
          <tbody>
            {#each [...result.parties, null] as party (party?.id)}
              {const row = $derived(step.rows[party?.id ?? 'other'])}
              <tr class={{ out: !party && result.threshold !== null && at >= result.threshold }} data-party={party?.id ?? ''}>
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
                      {write(column, value)}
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
        <h2>{texts.page.list_table}</h2>
        <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
        <div class="box" role="region" aria-label={texts.page.list_table} tabindex="0">
          <table class="lists">
            <caption>
              <span class="stack">
                <span class={{ hidden: !table }} aria-hidden={!table}>{texts.page.list_caption}</span>
                <span class={{ hidden: table }} aria-hidden={!!table}>{texts.page.list_none}</span>
              </span>
            </caption>
            <thead>
              <tr>
                <th scope="col">{texts.page.list_unit}</th>
                {#each result.parties as party (party.id)}<th scope="col" data-party={party.id}>{party.name}</th>{/each}
              </tr>
            </thead>
            <tbody>
              {#each withOneList.length ? [...places, ['', texts.page.whole]] : places as [unit, name] (unit)}
                <tr>
                  <th scope="row">{name}</th>
                  {#each result.parties as party (party.id)}
                    {const seats = $derived(table?.[party.id]?.[unit])}
                    {const isNew = $derived(
                      seats !== undefined &&
                        table !== tableBefore &&
                        seats !== tableBefore?.[party.id]?.[unit]
                    )}
                    <td class={{ none: seats === undefined, new: isNew }}>{seats ?? '–'}</td>
                  {/each}
                </tr>
              {/each}
            </tbody>
          </table>
        </div>
      {/if}

      <StepData {steps} {at} unit={election.unit} {language} />
    </div>

    <p class="source">
      {texts.page.source}: <a href={election.source.url}>{election.source.publisher}</a>,
      {election.source.licence === 'keine Lizenz angegeben'
        ? texts.page.no_licence
        : election.source.licence}, {texts.page.own}
      {#if walk.isOwn}{texts.page.equal}{/if}
      {#if election.winners === 'given'}{texts.page.given}{/if}
      {texts.page.built}
      {election.built}.
    </p>
  </section>

  <aside>
    <div class="move">
      <button onclick={() => choose(at - 1)} disabled={at === 0}>{texts.page.back}</button>
      <button onclick={() => choose(at + 1)} disabled={isLast}>{texts.page.next}</button>
    </div>
    <div class="views" role="group" aria-label={texts.side.title}>
      {#each ['step', 'majority', 'seat'] as const as name (name)}
        <button aria-pressed={side === name} onclick={() => (side = name)}>{texts.side[name]}</button>
      {/each}
    </div>
    {#if side === 'majority'}
      <Builder
        chambers={[
          { key: 'now', name: texts.page.now, outcome: now, isOld: walk.isOld },
          { key: 'end', name: texts.page.end, outcome, isOld: walk.isOld }
        ]}
        bind:together
        bind:majority
        government={election.government}
        groups={walk.getGroups(majority)}
        {language}
      />
    {:else if side === 'seat'}
      <SeatFacts
        pick={chosen}
        isKnown={!chosen || isKnown(chosen)}
        {outcome}
        name={texts.page.final}
        slug={election.slug}
        {folder}
        unit={election.unit}
        places={election.places}
        {provisions}
        {language}
      />
    {:else}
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
            <table class="values">
              <tbody>
                {#each numbers as { name, value } (name)}
                  <tr><th scope="row">{name}</th><td>{value}</td></tr>
                {/each}
              </tbody>
            </table>
          {/if}
          <p class="law">{getProvision(entry.provision, law.short, language)}</p>
        </div>
      {/each}
    </div>
    <p class="more"><a href={walk.isOwn ? change : `${change}/${law.id}`}>{texts.page.change}</a></p>
    <details>
      <summary>{texts.page.details}</summary>
      <p><a href={law.docs}>{texts.page.docs}</a></p>
    </details>
    {/if}
  </aside>
</main>

<style>
  /* as wide as the longest number of its column, and not seen */
  .room {
    display: block;
    height: 0;
    font-size: var(--size-list);
  }
  .choose {
    margin-bottom: 24px;
  }
  /* two lines are kept free, so that a message moves nothing */
  .status {
    min-height: 2.7em;
    margin-top: 8px;
  }
  .state.old :is(.drawing, .numbers) {
    opacity: 0.45;
  }
  .drawing {
    margin: 16px 0;
  }
  .legend {
    margin-bottom: 16px;
    font-size: var(--size-list);
  }
  .numbers {
    max-width: 860px;
    margin: 24px auto 0;
  }
  .numbers h2 {
    margin: 0;
  }
  .numbers .box + h2 {
    margin: 40px 0 8px;
  }
  .after {
    margin: 0 0 12px;
    font-size: var(--size-list);
    color: var(--muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .source {
    max-width: 860px;
    margin: 24px auto 0;
  }
  aside .views {
    margin-bottom: 20px;
  }
  .values {
    margin-top: 12px;
  }
  .values th {
    white-space: normal;
    line-height: 1.3;
    padding-block: 4px;
  }
  .values td {
    padding: 4px 0 4px 8px;
  }
  @media (max-width: 1160px), (max-height: 640px) {
    .walk {
      padding-bottom: 76px;
    }
  }
  @media (max-width: 820px) {
    /* the numbers after what the step did, and before the list of all steps */
    .numbers {
      order: 1;
      max-width: none;
      margin-inline: 0;
    }
    .views {
      margin-top: 24px;
    }
  }
</style>
