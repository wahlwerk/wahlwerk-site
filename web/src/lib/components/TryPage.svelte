<!-- Votes and a law, chosen left, and what they lead to in the middle: one law changed, several laws on
     the same votes, or one law on several votes. Right is what the chosen seat is, and who has a
     majority. The engine itself runs in the browser; nothing on this page works out a seat. -->
<script lang="ts">
  import { onMount } from 'svelte';
  import { goto } from '$app/navigation';
  import { fill, TEXTS, type Language } from '#lib/language.ts';
  import { getEntries, getQuickState, isGiven, QUICK, toggleQuick, type Change } from '#lib/draft.ts';
  import {
    countGroups,
    getGroup,
    GROUPS,
    PLANS,
    SHOWN,
    type Group,
    type Pick,
    type Plan,
    type Shown
  } from '#lib/seats.ts';
  import { MINE, MODES, Study, type Column } from '#lib/study.svelte.ts';
  import type { Case, Laws, MajorityKind } from '#lib/types.ts';
  import {
    getDay,
    getProvision,
    getSetting,
    getStepTitle,
    getTitle,
    getValue,
    hasSeatsByVotes
  } from '#lib/words.ts';
  import Builder from './Builder.svelte';
  import Comparison from './Comparison.svelte';
  import Flow from './Flow.svelte';
  import Rules from './Rules.svelte';
  import SeatFacts from './SeatFacts.svelte';
  import SeatLook from './SeatLook.svelte';
  import './screen.css';

  let {
    cases,
    laws,
    language,
    folder
  }: {
    cases: Case[];
    laws: Laws;
    language: Language;
    /** The folder of the host the site stands in. */
    folder: string;
  } = $props();

  const words = $derived(TEXTS[language]);
  const texts = $derived(words.try);

  // svelte-ignore state_referenced_locally -- the elections and laws on record do not change
  const study = new Study(cases, laws, folder);
  let shown = $state<Shown>('party');
  let isTwoTone = $state(false);
  let side = $state<'seat' | 'majority'>('majority');
  let plan = $state<Plan>('semicircle');
  let kind = $state<MajorityKind>('half');
  // the government of the election, until the reader chooses parties
  let together = $derived(study.case.government?.parties ?? []);
  let picked = $state<{ key: string; pick: Pick } | null>(null);
  let isMounted = $state(false);

  const lands = $derived([...new Set(cases.map((its) => its.land))]);
  const { columns } = $derived(study);
  const mine = $derived(columns.find((column) => column.key === MINE) ?? null);
  const pickedColumn = $derived(columns.find((column) => column.key === picked?.key) ?? null);

  // seats are told apart by list, overhang and levelling only where the law has them
  const looks = $derived(
    SHOWN.filter(
      (name) => hasSeatsByVotes(study.case.outcome) || (name !== 'origin' && name !== 'extra')
    )
  );

  const refused = $derived(Object.keys(laws.laws).filter((id) => !study.case.offered.includes(id)));

  function getLand(land: string): string {
    return words.lands[land as keyof typeof words.lands];
  }
  function getLawName(column: Column): string {
    const { short } = laws.laws[column.law];
    const isMine = column.draft === study.draft && study.isChanged;
    return isMine ? fill(texts.changed_law, { law: short }) : short;
  }
  function getName(column: Column): string {
    if (column.key === 'official') return texts.official;
    if (study.mode === 'votes') return getDay(study.getCase(column.slug).day, language);
    if (study.mode === 'laws') return getLawName(column);
    if (study.isChanged) return texts.changed;
    return column.law === study.case.law.id ? texts.unchanged : laws.laws[column.law].short;
  }
  function getNote(column: Column): string {
    const trouble = study.getTrouble(column);
    if (trouble) return texts[`trouble_${trouble}`];
    if (study.mode === 'votes') return getLand(study.getCase(column.slug).land);
    return study.mode === 'laws' && column.isOfficial ? texts.in_force : '';
  }
  /** How many seats each group has, in the order of the key. */
  function getCounts(column: Column): [Group, number][] {
    const { outcome } = study.show(column);
    if (shown === 'party' || !outcome) return [];
    const counts = countGroups(shown, outcome, together);
    return GROUPS[shown].map((group) => [group, counts[group]]);
  }

  // ------------------------------------------------------------------
  // The picture
  // ------------------------------------------------------------------
  const votes = $derived(
    (study.mode === 'votes' ? columns.map((column) => study.getCase(column.slug)) : [study.case]).map(
      (its) => ({
        key: its.slug,
        name: study.mode === 'votes' ? getDay(its.day, language) : getTitle(its, language),
        outcome: its.outcome
      })
    )
  );
  const lawCards = $derived(
    (study.mode === 'votes' ? columns.slice(0, 1) : columns).map((column) => {
      const isMine = column.draft === study.draft;
      const { winners } = study.getCase(column.slug);
      const blocked = new Set(study.getAnswer(column)?.problems.map((problem) => problem.key) ?? []);
      const entries = getEntries(column.draft);
      const marks = entries.map((entry) => {
        if (entry.off || isGiven(laws.nodes[entry.id], winners)) return 'off' as const;
        if (blocked.has(entry.key)) return 'blocked' as const;
        return isMine && study.changedKeys.has(entry.key) ? ('changed' as const) : ('on' as const);
      });
      const number = isMine ? study.changes.length : 0;
      return {
        key: column.key,
        name: getLawName(column),
        note: fill(number ? texts.rules_changed : texts.rules, {
          number: String(entries.length),
          changed: String(number)
        }),
        marks
      };
    })
  );
  const chambers = $derived(
    columns.map((column) => {
      const drawing = study.getDrawing(column);
      const { isOld, outcome } = study.show(column);
      return {
        key: column.key,
        name: getName(column),
        note: getNote(column),
        counts: getCounts(column),
        isTrouble: study.getTrouble(column) !== null,
        isOld,
        svg: drawing?.svg ?? null,
        label: fill(texts.chamber, {
          name: getName(column),
          seats: outcome?.parties.map((its) => `${its.name} ${its.seats}`).join(', ') ?? ''
        }),
        group: (pick: Pick, all: number) =>
          drawing ? getGroup(shown, drawing.outcome, together, pick, all) : ('first' as const),
        picked: picked?.key === column.key ? picked.pick : null
      };
    })
  );

  // ------------------------------------------------------------------
  // The table and the right side
  // ------------------------------------------------------------------
  const compared = $derived.by(() => {
    const rows = columns.map((column) => {
      const { outcome, isOld } = study.show(column);
      const isBase = column.isOfficial && study.mode !== 'votes';
      const official = isBase ? null : study.getCase(column.slug).outcome;
      return { key: column.key, name: getName(column), outcome, isOld, official };
    });
    if (rows.some((row) => row.official === null) || study.mode === 'votes') return rows;
    const { outcome } = study.case;
    return [{ key: 'official', name: texts.official, outcome, isOld: false, official: null }, ...rows];
  });
  const provisions = $derived.by(() => {
    const entries = pickedColumn ? getEntries(pickedColumn.draft) : [];
    const get = (start: string): string => {
      const node = entries.map((its) => laws.nodes[its.id]).find((its) => its.kind.startsWith(start));
      return node?.provision ? getProvision(node.provision, node.law, language) : '';
    };
    // the seats a party did not win in a Wahlkreis are filled from its list
    return { won: get('ElectOnePerUnit'), list: get('DeductUnitSeats') };
  });

  function getWords(change: Change): string {
    const entry = getEntries(study.draft).find((its) => its.key === change.key);
    const step = entry ? getStepTitle(laws.nodes[entry.id].text, language) : '';
    if (change.kind !== 'set') return fill(words.change[`did_${change.kind}`], { step });
    return fill(words.change.did_set, {
      step,
      setting: getSetting(change.name, language),
      value: getValue(change.name, change.value, language),
      before: getValue(change.name, change.before, language)
    });
  }
  const caption = $derived.by(() => {
    if (study.isChanged) return texts.caption_changed;
    return columns.every((column) => column.isOfficial || column.law === study.getCase(column.slug).law.id)
      ? texts.caption_same
      : texts.caption_other;
  });
  // ------------------------------------------------------------------
  // Running, drawing, and the address
  // ------------------------------------------------------------------
  function follow(): void {
    study.follow(location.hash.slice(1));
  }
  onMount(() => {
    if (location.hash) follow();
    isMounted = true;
  });
  $effect(() => {
    if (isMounted) study.run();
  });
  $effect(() => {
    if (isMounted) study.draw(plan, together);
  });
  $effect(() => {
    const { address } = study;
    if (isMounted && study.past.length) void goto(`#${address}`, { shallow: true, replace: true });
  });
  $effect(() => {
    // a seat of another election is not the chosen one
    void study.slug;
    void study.mode;
    picked = null;
  });
</script>

<svelte:window onhashchange={follow} />

<svelte:head>
  <title>{texts.title} | wahlwerk</title>
  <meta name="description" content={texts.lead} />
  <meta property="og:title" content={texts.title} />
  <meta property="og:description" content={texts.lead} />
</svelte:head>

{#snippet elections(value: string, isBoth: boolean)}
  <select
    {value}
    onchange={(event) => {
      const slug = event.currentTarget.value;
      if (isBoth) study.setBoth(slug);
      else study.setVotes(slug);
      event.currentTarget.value = isBoth && study.isChanged ? '' : slug;
    }}
  >
    {#if isBoth}<option value="" disabled>{texts.own_choice}</option>{/if}
    {#each lands as land (land)}
      <optgroup label={getLand(land)}>
        {#each cases.filter((its) => its.land === land) as its (its.slug)}
          <option value={its.slug}>{getLand(land)}, {getDay(its.day, language)}</option>
        {/each}
      </optgroup>
    {/each}
  </select>
{/snippet}

<main class="screen try">
  <section class="list">
    <div class="choose">
      <h1>{texts.title}</h1>
      <label
        >{texts.both}
        {@render elections(
          study.isChanged || study.law !== study.case.law.id ? '' : study.slug,
          true
        )}</label
      >
      {#if study.mode !== 'votes'}
        <label>{texts.votes} {@render elections(study.slug, false)}</label>
      {/if}
      {#if study.mode !== 'laws'}
        <label
          >{texts.law}
          <select value={study.law} onchange={(event) => study.setLaw(event.currentTarget.value)}>
            {#each study.offered as id (id)}
              <option value={id}
                >{laws.laws[id].short}{id === study.case.law.id ? ` (${texts.in_force})` : ''}</option
              >
            {/each}
          </select></label
        >
      {/if}
    </div>

    <div class="rules">
      {#if study.mode === 'laws'}
        <h2>{texts.laws_shown}</h2>
        {#each [...study.offered, ...refused] as id (id)}
          {const isOffered = $derived(study.case.offered.includes(id))}
          <label class={{ check: true, never: !isOffered }}>
            <input
              type="checkbox"
              checked={isOffered && study.lawsShown.includes(id)}
              disabled={!isOffered}
              onclick={(event) => {
                study.toggleLaw(id);
                event.currentTarget.checked = study.lawsShown.includes(id);
              }}
            />
            <span>{laws.laws[id].short}</span>
            <small>
              {id === study.case.law.id ? texts.in_force : isOffered ? '' : texts.not_fitting}
            </small>
          </label>
        {/each}
        <label class={{ check: true, never: !study.isChanged }}>
          <input
            type="checkbox"
            checked={study.isChanged && study.lawsShown.includes(MINE)}
            disabled={!study.isChanged}
            onclick={(event) => {
              study.toggleLaw(MINE);
              event.currentTarget.checked = study.lawsShown.includes(MINE);
            }}
          />
          <span>{texts.changed}</span>
          <small>{study.isChanged ? '' : texts.none_changed}</small>
        </label>
      {:else}
        {#if study.mode === 'votes'}
          <h2>{texts.votes_shown}</h2>
          {#each cases as its (its.slug)}
            {const isFitting = $derived(its.offered.includes(study.law))}
            <label class={{ check: true, never: !isFitting }}>
              <input
                type="checkbox"
                checked={isFitting && study.votesShown.includes(its.slug)}
                disabled={!isFitting}
                onclick={(event) => {
                  study.toggleVotes(its.slug);
                  event.currentTarget.checked = study.votesShown.includes(its.slug);
                }}
              />
              <span>{getLand(its.land)}, {its.day.slice(0, 4)}</span>
              <small>
                {its.law.id === study.law ? texts.in_force : isFitting ? '' : texts.not_fitting}
              </small>
            </label>
          {/each}
        {/if}
        <h2>{texts.quick}</h2>
        <div class="quick">
          {#each QUICK as name (name)}
            {const state = $derived(getQuickState(study.draft, laws.nodes, name))}
            <button
              aria-pressed={state === 'on' || state === 'law'}
              disabled={state === 'law' || state === 'none'}
              title={state === 'law' ? texts.is_law : undefined}
              onclick={() => study.changeLaw('', (draft) => toggleQuick(draft, laws.nodes, name))}
              >{texts.quick_names[name]}</button
            >
          {/each}
        </div>
        <h2>{texts.all_rules}</h2>
        <Rules
          draft={study.draft}
          {laws}
          answer={study.getAnswer(mine ?? columns[0])}
          changed={study.changedKeys}
          winners={study.case.winners}
          {language}
          change={(tag, act) => study.changeLaw(tag, act)}
        />
      {/if}
    </div>
  </section>

  <section class="stage">
    <div class="modes" role="group" aria-label={texts.modes_label}>
      {#each MODES as mode (mode)}
        <button aria-pressed={study.mode === mode} onclick={() => study.setMode(mode)}
          >{texts.modes[mode]}</button
        >
      {/each}
    </div>
    <div class="line">
      <p class={{ status: true, bad: study.state === 'failed' || study.notice }} role="status">
        {#if study.state === 'failed'}
          {texts.failed} <button class="link" onclick={() => study.retry()}>{texts.again}</button>
        {:else if study.notice}
          {texts[study.notice]}
        {:else if study.state !== 'done'}
          {texts[study.state]}
        {/if}
      </p>
      <div class="acts">
        <button disabled={!study.past.length} onclick={() => study.undo()}>{texts.undo}</button>
        <button disabled={!study.isChanged} onclick={() => study.resetLaw()}>{texts.reset}</button>
      </div>
    </div>

    <Flow
      {votes}
      laws={lawCards}
      {chambers}
      {language}
      isTwoTone={isTwoTone && shown !== 'party'}
      isFaint={shown === 'together'}
      pick={(at, pick) => {
        picked = { key: at, pick };
        side = 'seat';
      }}
    />

    <div class="look">
      <SeatLook bind:shown bind:isTwoTone options={looks} unit={study.case.unit} {language} />
      <label class="plan"
        >{texts.plan}
        <select bind:value={plan}>
          {#each PLANS as name (name)}<option value={name}>{texts.plans[name]}</option>{/each}
        </select>
        <span>{plan === 'opposing_benches' ? texts.key_benches : ''}</span></label
      >
    </div>

    <Comparison chambers={compared} form={study.mode} {language} />
    <p class="caption">{caption}</p>
    {#if study.isChanged && study.mode !== 'laws'}
      <h2>{words.change.changes}</h2>
      <ul>
        {#each study.changes as change, at (at)}<li>{getWords(change)}</li>{/each}
      </ul>
    {/if}
    <p class="caption">
      {texts.source}:
      {#each study.mode === 'votes' ? columns.map((column) => study.getCase(column.slug)) : [study.case] as its, at (its.slug)}
        {at ? ', ' : ''}<a href={its.source.url}>{its.source.publisher}, {its.day.slice(0, 4)}</a>
      {/each}. {texts.address}
    </p>
  </section>

  <aside>
    <div class="modes side" role="group" aria-label={words.side.title}>
      <button aria-pressed={side === 'majority'} onclick={() => (side = 'majority')}
        >{words.side.majority}</button
      >
      <button aria-pressed={side === 'seat'} onclick={() => (side = 'seat')}>{words.side.seat}</button>
    </div>
    {#if side === 'seat'}
      <SeatFacts
        pick={picked?.pick ?? null}
        outcome={pickedColumn ? study.show(pickedColumn).outcome : null}
        name={pickedColumn ? getName(pickedColumn) : ''}
        slug={pickedColumn?.slug ?? study.slug}
        {folder}
        unit={(pickedColumn ? study.getCase(pickedColumn.slug) : study.case).unit}
        places={pickedColumn ? study.getCase(pickedColumn.slug).places : {}}
        {provisions}
        {language}
      />
    {:else}
      <Builder
        chambers={compared}
        bind:together
        bind:kind
        government={study.case.government}
        {language}
      />
    {/if}
  </aside>
</main>

<style>
  .try {
    grid-template-columns: 340px minmax(0, 1fr) 300px;
  }
  .stage {
    overflow-y: auto;
    scrollbar-gutter: stable;
    padding: 16px 24px 32px;
  }
  .choose {
    border-bottom: 1px solid var(--line);
    padding-bottom: 16px;
    margin-bottom: 16px;
  }
  .choose label {
    display: block;
    margin-top: 8px;
    font-size: var(--size-small);
    color: var(--muted);
  }
  select {
    display: block;
    width: 100%;
    height: 38px;
    padding: 0 8px;
    font: inherit;
    font-size: var(--size-list);
    color: var(--ink);
    background: var(--surface);
    border: 1px solid var(--control);
    border-radius: 4px;
  }
  .rules h2:not(:first-child) {
    margin-top: 20px;
  }
  .check {
    display: grid;
    grid-template-columns: 16px 1fr auto;
    gap: 10px;
    align-items: center;
    min-height: 32px;
    font-size: var(--size-list);
  }
  .check input {
    width: 16px;
    height: 16px;
    margin: 0;
    accent-color: var(--ink);
  }
  .check small {
    font-size: var(--size-small);
    color: var(--muted);
  }
  .never,
  .never small {
    color: var(--faint);
  }
  .quick {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }
  .quick button,
  .acts button {
    height: 34px;
    padding: 0 10px;
    border: 1px solid var(--control);
    border-radius: 4px;
    font-size: var(--size-small);
    white-space: nowrap;
  }
  .quick button[aria-pressed='true'],
  .modes button[aria-pressed='true'] {
    background: var(--ink);
    color: var(--paper);
  }
  .quick button:disabled {
    background: none;
    color: var(--faint);
    border-color: var(--line);
    cursor: default;
  }

  .modes {
    display: flex;
    border: 1px solid var(--control);
    border-radius: 4px;
  }
  .modes button {
    flex: 1;
    height: 42px;
    padding: 0 8px;
    text-align: center;
    white-space: nowrap;
    font-size: var(--size-list);
  }
  .side {
    margin-bottom: 20px;
  }
  .line {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 16px;
    align-items: center;
    min-height: 58px;
  }
  .status {
    margin: 0;
    font-size: var(--size-small);
    line-height: 1.35;
    color: var(--muted);
  }
  .status.bad {
    color: var(--stop);
    font-weight: 600;
  }
  .link {
    text-decoration: underline;
    text-underline-offset: 3px;
  }
  .acts {
    display: flex;
    gap: 8px;
  }
  .acts button:disabled {
    color: var(--faint);
    border-color: var(--line);
    cursor: default;
  }
  .look {
    margin-top: 16px;
  }
  .plan {
    margin: 4px 0 20px;
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: var(--size-small);
    color: var(--muted);
  }
  .plan select {
    width: auto;
    font-size: var(--size-small);
  }
  .caption {
    font-size: var(--size-small);
    color: var(--muted);
    margin: 12px 0 0;
  }
  .stage h2 {
    margin-top: 20px;
  }
  ul {
    margin: 0;
    padding-left: 20px;
    font-size: var(--size-list);
  }

  @media (max-width: 1160px), (max-height: 640px) {
    .try {
      grid-template-columns: 340px minmax(0, 1fr);
    }
    .stage {
      overflow: visible;
    }
  }
  @media (max-width: 820px) {
    .try {
      padding-bottom: 32px;
    }
    .stage {
      padding: 0;
      order: 1;
    }
    .rules {
      order: 2;
      margin-top: 32px;
    }
    .try aside > :global(*) {
      order: 1;
    }
    .side {
      flex-direction: row !important;
      margin-top: 32px;
    }
    .plan {
      flex-wrap: wrap;
    }
    .modes {
      flex-direction: column;
    }
    .modes button,
    .quick button,
    .acts button,
    select,
    .check {
      min-height: 44px;
    }
    .line {
      grid-template-columns: 1fr;
      gap: 8px;
      padding: 12px 0;
    }
    /* two lines are kept free, so that a message moves nothing */
    .status {
      min-height: 2.7em;
    }
  }
</style>
