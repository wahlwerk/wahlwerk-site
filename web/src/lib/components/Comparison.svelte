<!-- The numbers of the chambers above it, each under its own chamber: seats and their share, and in
     brackets behind each what differs from the published result. Two chambers have the parties
     between them; of three or four the parties come first. -->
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
    isSecondSmall = false,
    language
  }: {
    chambers: Chamber[];
    isMirrored?: boolean;
    /** Whether every chamber has a published result of its own, as other elections do. */
    hasOwn?: boolean;
    /** The groups the seats are told apart by, with their number in a chamber. */
    groups?: { group: Group; name: string; count: (key: string) => number | null }[];
    isTwoTone?: boolean;
    isSecondSmall?: boolean;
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

  /** What stands under every chamber, each with its change behind it. */
  const FIELDS = ['seats', 'part'] as const;
  type Field = (typeof FIELDS)[number];
  const heads = $derived<Record<Field, string>>({ seats: texts.seats, part: '%' });

  /** The chamber that the others are held against, where they share one. */
  const base = $derived(chambers.find(({ official }) => !official) ?? null);
  /** The seats of a row in the published result; null where nothing is held against it. */
  function getBefore(row: Row, chamber: Chamber): number | null {
    if (!chamber.official) return null;
    // the groups of a published result are counted where its chamber is drawn
    return row.group ? base && row.get(base, false) : row.get(chamber, true);
  }
  function getSize(row: Row, chamber: Chamber): number {
    return (row.group ? base?.outcome : chamber.official)?.size ?? 0;
  }
  function getValue(field: Field, row: Row, chamber: Chamber): string {
    const seats = row.get(chamber, false);
    if (seats === null || !chamber.outcome) return '–';
    return field === 'seats' ? String(seats) : tenth.format((100 * seats) / chamber.outcome.size);
  }
  /** What is different, in seats or in points of the share, as it is written. */
  function getChange(field: Field, row: Row, chamber: Chamber): string {
    const [before, seats] = [getBefore(row, chamber), row.get(chamber, false)];
    if (before === null || seats === null || !chamber.outcome) return '';
    const change =
      field === 'seats'
        ? seats - before
        : (100 * seats) / chamber.outcome.size - (100 * before) / getSize(row, chamber);
    const text = field === 'seats' ? String(Math.abs(change)) : tenth.format(Math.abs(change));
    // what rounds to nothing has no sign
    if (!/[1-9]/.test(text)) return `(${text})`;
    return `(${change > 0 ? '+' : '−'}${text})`;
  }
  /** The room of the longest change of a kind, in widths of a digit. It is kept in every row and
      every chamber, so that all stand in line. */
  function getRoom(field: Field): number {
    const width = (sign: string): number => ('()'.includes(sign) ? 0.65 : '.,'.includes(sign) ? 0.55 : 1);
    const all = [...rows, ...signs].flatMap((row) =>
      chambers.map((chamber) => getChange(field, row, chamber))
    );
    return Math.max(...all.map((text) => [...text].reduce((sum, sign) => sum + width(sign), 0)));
  }
  const rooms = $derived<Record<Field, number>>({ seats: getRoom('seats'), part: getRoom('part') });
  function hasRoom(field: Field, chamber: Chamber): boolean {
    return rooms[field] > 0 && chamber.official !== null;
  }
  /** The digits of the largest number of seats, in any chamber. */
  const digits = $derived(
    Math.max(...chambers.map(({ outcome }) => String(outcome?.size ?? '').length), 2)
  );
  /** The seats end and the share begins at the middle of a chamber. So that both together stand
      in the middle, they are moved by half of what the one side is longer than the other. */
  function getShift(chamber: Chamber): string {
    const left = `${digits}ch + ${hasRoom('seats', chamber) ? rooms.seats : 0}ch * var(--smaller)`;
    const right = `4.6ch + ${hasRoom('part', chamber) ? rooms.part : 0}ch * var(--smaller)`;
    return `calc((${left} - (${right})) / 2)`;
  }
  /** The room of the longest name, so that name and votes stand in the middle of theirs. */
  const longest = $derived(
    Math.min(24, Math.max(...rows.map((row) => row.name.length), 0) * 0.95)
  );
</script>

{#snippet numbers(row: Row, chamber: Chamber)}
  {#each FIELDS as field, at (field)}
    {const change = $derived(getChange(field, row, chamber))}
    <td class={{ first: at === 0, last: at === 1, old: chamber.isOld }}
      ><span class="pair" style:left={getShift(chamber)}
      ><span class={{ quiet: field === 'part', value: field === 'part' }}
        >{getValue(field, row, chamber)}</span
      >{#if hasRoom(field, chamber)}<span
          class={{ change: true, gain: change.includes('+'), loss: change.includes('−') }}
          style:width={`${rooms[field]}ch`}>{change}</span
        >{/if}</span></td
    >
  {/each}
{/snippet}

{#snippet name(row: Row)}
  <th scope="row"><span class="called">
    {#if row.group}
      <Swatch group={row.group} {isTwoTone} {isSecondSmall} />
    {:else if !row.isAll}
      <span
        class="dot"
        style={row.colors && `background:light-dark(${row.colors[0]},${row.colors[1]})`}
      ></span>
    {/if}<span>{row.name}</span>
  </span></th>
{/snippet}

{#snippet line(row: Row)}
  <tr class={{ all: row.isAll }} data-party={row.colors && row.key}>
    {#if isMirrored}
      {const [left, right] = $derived(chambers)}
      {@render numbers(row, left)}
      {@render name(row)}
      <td class="votes">{row.share === undefined ? '' : tenth.format(row.share)}</td>
      {@render numbers(row, right)}
    {:else}
      {@render name(row)}
      {#each chambers as chamber (chamber.key)}{@render numbers(row, chamber)}{/each}
    {/if}
  </tr>
{/snippet}

{#snippet columns()}
  <!-- the two meet in the middle of the chamber -->
  <col style:width={`${layout.each / 2}%`} /><col style:width={`${layout.each / 2}%`} />
{/snippet}
{#snippet head(chamber: Chamber)}
  {#each FIELDS as field, at (field)}
    <th scope="col" class={{ first: at === 0, last: at === 1 }}
      ><span class="unseen">{chamber.name}: </span><span
        class="pair"
        style:left={getShift(chamber)}
        ><span class={{ value: field === 'part' }}>{heads[field]}</span>{#if hasRoom(field, chamber)}<span
          class="change"
          style:width={`${rooms[field]}ch`}
          >(±)</span
        >{/if}</span></th
    >
  {/each}
{/snippet}

<table class={{ under: true, mirrored: isMirrored, many: chambers.length > 3 }} aria-label={texts.table}
  style:--names={`${layout.names}cqi`} style:--longest={`${longest}ch`}>
  <colgroup>
    {#if isMirrored}
      {@render columns()}
      <col class="called-column" /><col />
      {@render columns()}
    {:else}
      <col style:width={`${layout.names}%`} />
      {#each chambers as chamber (chamber.key)}{@render columns()}{/each}
    {/if}
  </colgroup>
  <thead>
    <tr>
      {#if isMirrored}
        {@render head(chambers[0])}
        <th scope="col" class="names">{words.columns.party}</th>
        <th scope="col" class="votes">{texts.votes}</th>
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
{#if chambers.some(({ official }) => official)}
  <p>{hasOwn ? texts.note_own : texts.note}</p>
{/if}

<style>
  .under.under {
    --smaller: 0.875; /* a change against the number before it */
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
    vertical-align: baseline;
    padding-bottom: 6px;
  }
  /* The line over a row is drawn by its cells. It stops between two chambers, and so does the
     gap there that is wider than the one between the seats and their share. */
  .under.under tbody :is(td, th) {
    --from: 0px;
    --to: 0px;
    border: 0;
    background: linear-gradient(var(--rule, var(--line)) 0 0) no-repeat var(--from) 0 /
      calc(100% - var(--from) - var(--to)) 1px;
  }
  .under.under tbody .first {
    --from: 8px;
  }
  .under.under tbody .last {
    --to: 8px;
  }
  .under.under.under tr:nth-child(n) {
    border: 0;
  }
  .under.under tr > :is(.first, .last) {
    white-space: nowrap;
  }
  .under.under.under tr > .first {
    padding: 4px 5px 4px 0;
  }
  .under.under.under tr > .last {
    padding: 4px 0 4px 5px;
    text-align: left;
  }
  .pair {
    position: relative;
  }
  .value {
    display: inline-block;
    width: 4.6ch;
    text-align: right;
  }
  /* what is left beside the longest name, its dot and the votes is shared by both sides */
  .mirrored {
    --beside: max(8px, (var(--names) - var(--longest) - 18px - 24px - 7ch) / 2);
  }
  .called-column {
    width: min(calc(var(--beside) + 26px + var(--longest)), calc(var(--names) * 0.66));
  }
  .under.under.mirrored .votes {
    padding: 4px var(--beside) 4px 0;
    white-space: nowrap;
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
  .under.under.under.mirrored :is(.names, tbody th) {
    padding-left: var(--beside);
  }
  .under.under.mirrored tbody th {
    --from: 8px;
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
  /* as wide in every row, so that the changes stand in line and the numbers before them too */
  .change {
    display: inline-block;
    margin-left: 3px;
    font-size: var(--size-small);
    font-weight: 400;
    white-space: nowrap;
    color: var(--muted);
  }
  .change.gain {
    color: var(--gain);
  }
  .change.loss {
    color: var(--loss);
  }
  p {
    margin: 8px 0 0;
    font-size: var(--size-small);
    color: var(--muted);
  }
  .under.under .all > :nth-child(n) {
    font-weight: 600;
  }
  .under.under .all > .last {
    font-weight: 400;
  }
  .groups tr:first-child {
    --rule: var(--control);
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
  /* four chambers in a narrow picture */
  @container (max-width: 860px) {
    .under.under.many {
      --smaller: 1;
      font-size: var(--size-small);
    }
  }
  /* the names stay while the numbers scroll by */
  @media (max-width: 820px) {
    .under:not(.mirrored) :is(.names, tbody th) {
      position: sticky;
      left: -8px;
      background-color: var(--paper);
    }
  }
</style>
