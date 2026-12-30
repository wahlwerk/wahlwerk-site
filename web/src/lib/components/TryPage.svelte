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
    SHOWN,
    type Group,
    type Pick,
    type Shown
  } from '#lib/seats.ts';
  import { MINE, MODES, Study, type Column } from '#lib/study.svelte.ts';
  import type { Case, Laws, MajorityKind, Plan } from '#lib/types.ts';
  import {
    getAssumed,
    getDay,
    getGroupName,
    getProvision,
    getSetting,
    getStepTitle,
    getTitle,
    getValue,
    hasSeatsByVotes
  } from '#lib/words.ts';
  import Builder from './Builder.svelte';
  import Comparison from './Comparison.svelte';
  import { pointAtParty } from '#lib/point.ts';
  import { groupByRegion } from '#lib/regions.ts';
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
  // the plan the election opens with, until the reader takes another
  let plan = $derived<Plan>(study.case.plan);
  let hasSeats = $state(true);
  let majority = $state<MajorityKind | number>('half');
  // the government of the election, until the reader chooses parties
  let together = $derived(study.case.government?.parties ?? []);
  let picked = $state<{ key: string; pick: Pick } | null>(null);
  let isMounted = $state(false);

  const regions = $derived(
    groupByRegion(cases, ({ body }) => body, language).flatMap((country) => country.regions)
  );
  const lawRegions = $derived(
    groupByRegion(Object.keys(laws.laws), (id) => id, language).flatMap((country) => country.regions)
  );
  const { columns } = $derived(study);
  // a law beside the published result: one left, one right, and between them what differs
  const isMirrored = $derived(study.mode !== 'votes' && columns.length === 2);
  const told = $derived(hasSeats ? shown : 'party');
  const mine = $derived(columns.find((column) => column.key === MINE) ?? null);
  const pickedColumn = $derived(columns.find((column) => column.key === picked?.key) ?? null);

  // seats are told apart by list, overhang and levelling only where the law has them
  const looks = $derived(
    SHOWN.filter(
      (name) => hasSeatsByVotes(study.case.outcome) || (name !== 'origin' && name !== 'extra')
    )
  );

  function getLand(land: string): string {
    return words.lands[land as keyof typeof words.lands];
  }
  function getLawName(column: Column): string {
    return laws.laws[column.law].short;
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
  /** The groups the seats are told apart by, each with its number of seats in every chamber. */
  const groups = $derived.by(() => {
    if (told === 'party') return [];
    const counts = new Map(
      columns.map((column) => {
        const { outcome } = study.show(column);
        return [column.key, outcome && countGroups(told, outcome, together)];
      })
    );
    return GROUPS[told].map((group: Group) => ({
      group,
      name: getGroupName(told, group, study.case.unit, language),
      count: (key: string) => counts.get(key)?.[group] ?? null
    }));
  });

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
        slug: column.slug,
        isTrouble: study.getTrouble(column) !== null,
        isOld,
        svg: drawing?.svg ?? null,
        label: fill(texts.chamber, {
          name: getName(column),
          seats: outcome?.parties.map((its) => `${its.name} ${its.seats}`).join(', ') ?? ''
        }),
        group: (pick: Pick, all: number) =>
          drawing ? getGroup(told, drawing.outcome, together, pick, all) : ('first' as const),
        picked: hasSeats && picked?.key === column.key ? picked.pick : null
      };
    })
  );

  // ------------------------------------------------------------------
  // The table and the right side
  // ------------------------------------------------------------------
  const compared = $derived(
    columns.map((column) => {
      const { outcome, isOld } = study.show(column);
      const isBase = column.isOfficial && study.mode !== 'votes';
      const official = isBase ? null : study.getCase(column.slug).outcome;
      return { key: column.key, name: getName(column), outcome, isOld, official };
    })
  );
  const last = $derived(compared.findLast(({ outcome }) => outcome)?.outcome ?? null);
  const provisions = $derived.by(() => {
    const entries = pickedColumn ? getEntries(pickedColumn.draft) : [];
    const get = (start: string): string => {
      const node = entries.map((its) => laws.nodes[its.id]).find((its) => its.kind.startsWith(start));
      return node?.provision ? getProvision(node.provision, node.law, language) : '';
    };
    // the seats a party did not win in a Wahlkreis are filled from its list
    return { won: get('ElectOnePerUnit'), list: get('DeductUnitSeats') };
  });

  /** A change as a row: the rule, what of it, what the law says, and what holds now. */
  function getWords(change: Change): [rule: string, what: string, before: string, now: string] {
    const { change: its } = words;
    const entry = getEntries(study.draft).find(({ key }) => key === change.key);
    const step = entry ? getStepTitle(laws.nodes[entry.id].text, language) : '';
    if (change.kind === 'set') {
      const [before, now] = [change.before, change.value].map((value) =>
        getValue(change.name, value, language)
      );
      return [step, getSetting(change.name, language), before, now];
    }
    if (change.kind === 'add') return [step, its.on_off, '–', its.is_new];
    if (change.kind === 'move') return [step, its.place, '–', its.moved];
    const isOff = change.kind === 'off';
    return [step, its.on_off, isOff ? its.state_on : its.state_off, isOff ? its.state_off : its.state_on];
  }
  const caption = $derived.by(() => {
    if (study.isChanged) return texts.caption_changed;
    return columns.every((column) => column.isOfficial || column.law === study.getCase(column.slug).law.id)
      ? texts.caption_same
      : texts.caption_other;
  });
  /** What had to be assumed so that a law could run on these votes, once for each law. */
  const assumed = $derived(
    Object.entries(
      Object.fromEntries(
        columns
          .map((column): [string, string] => [
            getLawName(column),
            getAssumed(study.show(column).outcome?.assumed ?? [], language)
          ])
          .filter(([, text]) => text)
      )
    )
  );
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
    if (isMounted) study.draw({ plan, left: together, majority, hasSeats });
  });
  $effect(() => {
    if (isMounted && last && typeof majority === 'number') void study.askGroups(last, majority);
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
    {#each regions as region (region.key)}
      <optgroup label={region.label}>
        {#each region.items as its (its.slug)}
          <option value={its.slug}>{getLand(its.land)}, {getDay(its.day, language)}</option>
        {/each}
      </optgroup>
    {/each}
  </select>
{/snippet}

{#snippet choice(name: string, note: string, isShown: boolean, fixed: string, toggle: () => void)}
  {const isBlocked = $derived(!isShown && study.isFull)}
  <button
    class="choice"
    aria-pressed={isShown}
    disabled={fixed !== '' || isBlocked}
    title={fixed || (isBlocked ? texts.full : fill(isShown ? texts.hide : texts.show, { name }))}
    onclick={toggle}><span>{name}</span><small>{note}</small></button
  >
{/snippet}

<main class="screen try" {@attach pointAtParty}>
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
            {#each lawRegions as region (region.key)}
              {const offered = $derived(region.items.filter((id) => study.offered.includes(id)))}
              {#if offered.length}
                <optgroup label={region.label}>
                  {#each offered as id (id)}
                    <option value={id}
                      >{laws.laws[id].short}{id === study.case.law.id
                        ? ` (${texts.in_force})`
                        : ''}</option
                    >
                  {/each}
                </optgroup>
              {/if}
            {/each}
          </select></label
        >
      {/if}
    </div>

    <div class="rules">
      {#if study.mode === 'laws'}
        <h2>{texts.laws_shown} <small>({texts.most})</small></h2>
        {#each lawRegions as region (region.key)}
          <h3>{region.label}</h3>
          {#each region.items as id (id)}
            {const isOwn = $derived(id === study.case.law.id)}
            {const isOffered = $derived(study.case.offered.includes(id))}
            {@render choice(
              laws.laws[id].short,
              isOwn ? texts.in_force : isOffered ? '' : texts.not_published,
              isOwn || (isOffered && study.lawsShown.includes(id)),
              isOwn ? texts.always : isOffered ? '' : texts.not_published,
              () => study.toggleLaw(id)
            )}
          {/each}
        {/each}
        <h3>{texts.own_law}</h3>
        {@render choice(
          texts.changed,
          study.isChanged ? '' : texts.none_changed,
          study.isChanged && study.lawsShown.includes(MINE),
          study.isChanged ? '' : texts.none_changed,
          () => study.toggleLaw(MINE)
        )}
      {:else}
        {#if study.mode === 'votes'}
          <h2>{texts.votes_shown} <small>({texts.most})</small></h2>
          {#each regions as region (region.key)}
            <h3>{region.label}</h3>
            {#each region.items as its (its.slug)}
              {const isFitting = $derived(its.offered.includes(study.law))}
              {@render choice(
                getDay(its.day, language),
                its.law.id === study.law ? texts.in_force : isFitting ? '' : texts.not_published,
                isFitting && study.votesShown.includes(its.slug),
                isFitting ? '' : texts.not_published,
                () => study.toggleVotes(its.slug)
              )}
            {/each}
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
          unit={study.case.unit}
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
      {isMirrored}
      isTwoTone={isTwoTone && told !== 'party'}
      isSecondSmall={told === 'together'}
      raised={together}
      pick={hasSeats
        ? (at, pick) => {
            picked = pick && { key: at, pick };
            if (pick) side = 'seat';
          }
        : undefined}
    >
      {#snippet controls()}
        <div class="look">
          <SeatLook
            bind:shown
            bind:isTwoTone
            options={looks}
            bind:plan
            bind:hasSeats
            unit={study.case.unit}
            {language}
          />
        </div>
      {/snippet}
      <Comparison
        chambers={compared}
        {isMirrored}
        hasOwn={study.mode === 'votes'}
        {groups}
        {isTwoTone}
        isSecondSmall={told === 'together'}
        {language}
      />
    </Flow>
    <p class="caption">{caption}</p>
    {#each assumed as [law, text] (law)}
      <p class="caption">{law}: {text}</p>
    {/each}
    {#if study.isChanged && study.mode !== 'laws'}
      <h2>{words.change.changes}</h2>
      <div class="box">
        <table>
          <thead>
            <tr>
              <th scope="col">{words.change.step}</th>
              <th scope="col">{words.change.setting}</th>
              <th scope="col">{words.change.before}</th>
              <th scope="col">{words.change.after}</th>
            </tr>
          </thead>
          <tbody>
            {#each study.changes as change, at (at)}
              {const [rule, what, before, now] = $derived(getWords(change))}
              <tr><th scope="row">{rule}</th><td>{what}</td><td>{before}</td><td>{now}</td></tr>
            {/each}
          </tbody>
        </table>
      </div>
    {/if}
    <p class="caption">
      {texts.source}:
      {#each study.mode === 'votes' ? columns.map((column) => study.getCase(column.slug)) : [study.case] as its (its.slug)}
        <span class="source"><a href={its.source.url}>{its.source.publisher}, {its.day.slice(0, 4)}</a></span
        >
      {/each} {texts.address}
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
        bind:majority
        government={study.case.government}
        groups={last && study.getGroups(last, majority)}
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
  .rules h3 {
    margin: 16px 0 4px;
    font-size: var(--size-small);
    font-weight: 400;
    color: var(--muted);
  }
  .rules h2:not(:first-child) {
    margin-top: 20px;
  }
  h2 small {
    font-size: var(--size-small);
    font-weight: 400;
    color: var(--muted);
  }
  .choice {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    width: calc(100% + 16px);
    min-height: 32px;
    padding: 0 8px;
    margin-inline: -8px;
    border-radius: 4px;
    font-size: var(--size-list);
    color: var(--faint);
  }
  .choice small {
    white-space: nowrap;
    font-size: var(--size-small);
  }
  .choice[aria-pressed='true'] {
    color: var(--ink);
    font-weight: 600;
  }
  .choice[aria-pressed='true'] small {
    font-weight: 400;
    color: var(--muted);
  }
  .choice:not(:disabled):hover {
    outline: 1px solid var(--control);
    outline-offset: -1px;
  }
  .choice:disabled {
    cursor: default;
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
    margin-bottom: 12px;
  }
  .stage .box {
    max-width: none;
  }
  .stage .box td,
  .stage .box th:nth-child(n) {
    text-align: left;
    padding: 4px 24px 4px 0;
  }
  .caption {
    font-size: var(--size-small);
    color: var(--muted);
    margin: 12px 0 0;
  }
  .source:not(.source:last-of-type)::after {
    content: ',';
  }
  .source:last-of-type::after {
    content: '.';
  }
  .stage h2 {
    margin-top: 20px;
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
    .modes {
      flex-direction: column;
    }
    .modes button,
    .quick button,
    .acts button,
    .choice {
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
