<!-- The numbers of the chambers above it, each under its own chamber: seats, their share, and what
     differs from the published result, absolute and in per cent. Two chambers have the parties and
     the difference between them; of three or four the parties come first. -->
<script lang="ts">
  import { TEXTS, type Language } from '#lib/language.ts';
  import { getLayout, getParties } from '#lib/outcome.ts';
  import type { Group } from '#lib/seats.ts';
  import type { Outcome } from '#lib/types.ts';
  import Swatch from './Swatch.svelte';

  /** What is compared of a chamber. */
  type Counted = Pick<Outcome, 'size' | 'parties' | 'independent'> & Partial<Pick<Outcome, 'shares'>>;

  interface Chamber {
    key: string;
    name: string;
    outcome: Counted | null;
    /** The published result it is held against; null for that result itself. */
    official: Counted | null;
    isOld: boolean;
  }
  let {
    chambers,
    isMirrored = false,
    hasOwn = false,
    groups = [],
    isTwoTone = false,
    isFaint = false,
    language
  }: {
    chambers: Chamber[];
    isMirrored?: boolean;
    /** Whether every chamber has a published result of its own, as other elections do. */
    hasOwn?: boolean;
    /** The groups the seats are told apart by, with their number in a chamber. */
    groups?: { group: Group; name: string; count: (key: string) => number | null }[];
    isTwoTone?: boolean;
    isFaint?: boolean;
    language: Language;
  } = $props();

  const words = $derived(TEXTS[language]);
  const texts = $derived(words.compare);
  const layout = $derived(getLayout(chambers.length, isMirrored));
  const parties = $derived(
    getParties(chambers.flatMap(({ official, outcome }) => [official, outcome]))
  );
  const shares = $derived.by(() => {
    const all = chambers.flatMap(({ official, outcome }) => [official?.shares, outcome?.shares]);
    return Object.assign({}, ...all.reverse()) as Record<string, number>;
  });
  const hasIndependent = $derived(
    chambers.some(({ official, outcome }) => official?.independent || outcome?.independent)
  );
  const tenth = $derived(
    new Intl.NumberFormat(language, { minimumFractionDigits: 1, maximumFractionDigits: 1 })
  );

  interface Row {
    key: string;
    name: string;
    colors?: readonly string[];
    group?: Group;
    share?: number;
    isAll?: boolean;
    /** Its seats in a chamber, or in the published result of that chamber. */
    get: (chamber: Chamber, isOfficial: boolean) => number | null;
  }
  function getRow(
    rest: Omit<Row, 'get'>,
    count: (outcome: Counted) => number
  ): Row {
    return {
      ...rest,
      get: (chamber, isOfficial) => {
        const its = isOfficial ? chamber.official : chamber.outcome;
        return its && count(its);
      }
    };
  }
  const rows = $derived<Row[]>([
    ...parties.map(({ id, name, colors }) =>
      getRow(
        { key: id, name, colors, share: shares[id] },
        (its) => its.parties.find((party) => party.id === id)?.seats ?? 0
      )
    ),
    ...(hasIndependent
      ? [getRow({ key: ' alone', name: words.page.independent }, (its) => its.independent)]
      : []),
    getRow({ key: ' all', name: texts.all, isAll: true }, (its) => its.size)
  ]);
  const signs = $derived<Row[]>(
    groups.map(({ group, name, count }) => ({
      key: ` ${group}`,
      name,
      group,
      get: ({ key }, isOfficial) => (isOfficial ? null : count(key))
    }))
  );

  /** What stands under a chamber. With more of them there is room for less. */
  type Field = 'official' | 'seats' | 'part' | 'change' | 'relative';
  function getFields({ official }: Chamber): Field[] {
    const isRoomy = chambers.length < (hasOwn ? 3 : 4);
    if (isMirrored || !official) return ['seats', 'part'];
    if (hasOwn && chambers.length === 4) return ['official', 'seats', 'change'];
    return [
      ...(hasOwn ? (['official'] as const) : []),
      ...(['seats', 'part', 'change'] as const),
      ...(isRoomy ? (['relative'] as const) : [])
    ];
  }
  const heads = $derived<Record<Field, string>>({
    official: texts.official,
    seats: hasOwn ? texts.this_law : texts.seats,
    part: '%',
    change: '±',
    relative: '± %'
  });

  function sign(value: number, text: string): string {
    return value > 0 ? `+${text}` : value < 0 ? `−${text}` : text;
  }
  function getChange(before: number | null, after: number | null): string {
    if (before === null || after === null) return '–';
    return sign(after - before, String(Math.abs(after - before)));
  }
  function getRelative(before: number | null, after: number | null): string {
    if (before === null || after === null) return '–';
    if (before === after) return tenth.format(0);
    if (!before) return texts.new;
    const change = (100 * (after - before)) / before;
    return sign(change, tenth.format(Math.abs(change)));
  }
  function getField(field: Field, row: Row, chamber: Chamber): string {
    const seats = row.get(chamber, false);
    const before = row.get(chamber, true);
    if (field === 'official') return before === null ? '–' : String(before);
    if (field === 'change') return getChange(before, seats);
    if (field === 'relative') return getRelative(before, seats);
    if (seats === null || !chamber.outcome) return '–';
    return field === 'seats' ? String(seats) : tenth.format((100 * seats) / chamber.outcome.size);
  }
  function isNew(field: Field, row: Row, chamber: Chamber): boolean {
    const [before, seats] = [row.get(chamber, true), row.get(chamber, false)];
    const isChange = field === 'change' || field === 'relative';
    return isChange && before !== null && seats !== null && before !== seats;
  }
</script>

{#snippet numbers(row: Row, chamber: Chamber)}
  {#each getFields(chamber) as field, at (field)}
    <td
      class={{
        first: at === 0,
        quiet: field === 'part',
        new: isNew(field, row, chamber),
        old: chamber.isOld && field !== 'official'
      }}>{getField(field, row, chamber)}</td
    >
  {/each}
{/snippet}

{#snippet name(row: Row)}
  <th scope="row"><span class="called">
    {#if row.group}
      <Swatch group={row.group} {isTwoTone} {isFaint} />
    {:else if !row.isAll}
      <span
        class="dot"
        style={row.colors && `background:light-dark(${row.colors[0]},${row.colors[1]})`}
      ></span>
    {/if}<span>{row.name}</span>
  </span></th>
{/snippet}

{#snippet line(row: Row)}
  <tr class={{ all: row.isAll }}>
    {#if isMirrored}
      {const [left, right] = $derived(chambers)}
      {const before = $derived(row.get(left, false))}
      {const after = $derived(row.get(right, false))}
      {const isOther = $derived(before !== null && after !== null && before !== after)}
      {@render numbers(row, left)}
      {@render name(row)}
      <td>{row.share === undefined ? '' : tenth.format(row.share)}</td>
      <td class={{ new: isOther, old: right.isOld }}>{getChange(before, after)}</td>
      <td class={{ new: isOther, old: right.isOld }}>{getRelative(before, after)}</td>
      {@render numbers(row, right)}
    {:else}
      {@render name(row)}
      {#each chambers as chamber (chamber.key)}{@render numbers(row, chamber)}{/each}
    {/if}
  </tr>
{/snippet}

{#snippet columns(chamber: Chamber)}
  {const fields = $derived(getFields(chamber))}
  {#each fields as field (field)}<col style:width={`${layout.each / fields.length}%`} />{/each}
{/snippet}
{#snippet head(chamber: Chamber)}
  {#each getFields(chamber) as field, at (field)}
    <th scope="col" class={{ first: at === 0 }}
      ><span class="unseen">{chamber.name}: </span>{heads[field]}</th
    >
  {/each}
{/snippet}

<table class={{ under: true, mirrored: isMirrored }} aria-label={texts.table}>
  <colgroup>
    {#if isMirrored}
      {@render columns(chambers[0])}
      <col style:width="22%" /><col style:width="8%" /><col style:width="6%" />
      <col style:width="8%" />
      {@render columns(chambers[1])}
    {:else}
      <col style:width={`${layout.names}%`} />
      {#each chambers as chamber (chamber.key)}{@render columns(chamber)}{/each}
    {/if}
  </colgroup>
  <thead>
    <tr>
      {#if isMirrored}
        {@render head(chambers[0])}
        <th scope="col" class="names">{words.columns.party}</th>
        <th scope="col">{texts.votes}</th>
        <th scope="col">±</th>
        <th scope="col">± %</th>
        {@render head(chambers[1])}
      {:else}
        <th scope="col" class="names">{words.columns.party}</th>
        {#each chambers as chamber (chamber.key)}{@render head(chamber)}{/each}
      {/if}
    </tr>
  </thead>
  <tbody>
    {#each rows as row (row.key)}{@render line(row)}{/each}
  </tbody>
  {#if signs.length}
    <tbody class="groups">
      {#each signs as row (row.key)}{@render line(row)}{/each}
    </tbody>
  {/if}
</table>

<style>
  .under.under {
    position: relative; /* holds the hidden words of its head */
    table-layout: fixed;
    width: 100%;
    margin-top: 8px;
    border-collapse: collapse;
    font-size: var(--size-list);
    font-variant-numeric: tabular-nums;
  }
  .under.under :is(td, th):nth-child(n) {
    min-width: 0;
    padding: 4px 6px;
    text-align: right;
    font-weight: 400;
    vertical-align: baseline;
  }
  .under.under thead th:nth-child(n) {
    font-size: var(--size-small);
    line-height: 1.3;
    color: var(--muted);
    vertical-align: bottom;
    padding-bottom: 6px;
  }
  .under.under tbody tr {
    border-top: 1px solid var(--line);
  }
  .under.under.under :is(.names, tbody th) {
    text-align: left;
    line-height: 1.3;
    white-space: normal;
    hyphens: auto;
    overflow-wrap: anywhere;
    padding-left: 0;
  }
  /* a long name goes on under itself, not under its dot */
  .called {
    display: flex;
    align-items: baseline;
    gap: 8px;
  }
  .called > :global(:first-child:not(:only-child)) {
    flex: none;
  }
  /* the numbers of a chamber stand under its middle */
  .under.under.mirrored tr > :is(:nth-child(2), :last-child) {
    padding-right: 48px;
  }
  .under.under.mirrored tr > :is(:first-child, :nth-last-child(2)) {
    padding-right: 20px;
  }
  .under.under.under.mirrored :is(.names, tbody th) {
    padding-left: 12px;
  }
  .dot {
    display: inline-block;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    margin: 0;
    border: 1px solid var(--muted);
  }
  .quiet {
    color: var(--muted);
  }
  .new {
    background: var(--law-soft);
    color: var(--ink);
  }
  .under.under .all > :nth-child(n) {
    font-weight: 600;
  }
  .groups tr:first-child {
    border-top: 1px solid var(--control);
  }
  .old {
    opacity: 0.45;
  }
  .unseen {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }
  /* the names stay while the numbers scroll by */
  @media (max-width: 820px) {
    .under:not(.mirrored) :is(.names, tbody th) {
      position: sticky;
      left: -8px;
      background: var(--paper);
    }
  }
</style>
