<!-- The seats of several chambers in one table: party, share of the votes, and for each chamber its
     seats, their share, or what differs from the published result. -->
<script lang="ts">
  import { TEXTS, type Language } from '#lib/language.ts';
  import { getParties } from '#lib/outcome.ts';
  import type { Outcome } from '#lib/types.ts';

  interface Chamber {
    key: string;
    name: string;
    outcome: Outcome | null;
    /** The published result it is held against; null for that result itself. */
    official: Outcome | null;
    isOld: boolean;
  }
  let {
    chambers,
    form,
    language
  }: {
    chambers: Chamber[];
    /** Two chambers with all numbers, several laws on one election, or one law on several. */
    form: 'change' | 'laws' | 'votes';
    language: Language;
  } = $props();

  const texts = $derived(TEXTS[language].compare);
  const words = $derived(TEXTS[language]);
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

  type Row = 'all' | 'independent' | { id: string };
  const rows = $derived<{ row: Row; name: string; colors: readonly string[] | null }[]>([
    ...parties.map((party) => ({ row: { id: party.id }, name: party.name, colors: party.colors })),
    ...(hasIndependent
      ? [{ row: 'independent' as const, name: words.page.independent, colors: null }]
      : []),
    { row: 'all', name: texts.all, colors: null }
  ]);

  function getSeats(outcome: Outcome, row: Row): number {
    if (row === 'all') return outcome.size;
    if (row === 'independent') return outcome.independent;
    return outcome.parties.find((party) => party.id === row.id)?.seats ?? 0;
  }
  function getPart(outcome: Outcome, row: Row): string {
    if (row === 'all') return tenth.format(100);
    if (row === 'independent') return '–';
    return tenth.format(outcome.parties.find((party) => party.id === row.id)?.part ?? 0);
  }
  function getShare(row: Row): string {
    const share = typeof row === 'object' ? shares[row.id] : undefined;
    return share === undefined ? '' : tenth.format(share);
  }
  function sign(value: number, text: string): string {
    return value > 0 ? `+${text}` : value < 0 ? `−${text}` : text;
  }
  function getChange(before: number, after: number): string {
    return sign(after - before, String(Math.abs(after - before)));
  }
  function getRelative(before: number, after: number): string {
    if (before === after) return tenth.format(0);
    if (!before) return texts.new;
    const change = (100 * (after - before)) / before;
    return sign(change, tenth.format(Math.abs(change)));
  }
</script>

<!-- svelte-ignore a11y_no_noninteractive_tabindex -- a box that scrolls needs the keyboard -->
<div class="box" role="region" aria-label={texts.table} tabindex="0">
  <table>
    <thead>
      {#if form !== 'laws'}
        <tr class="over">
          <td></td>
          {#if form === 'change'}<td></td>{/if}
          {#each chambers as { key, name } (key)}
            <th scope="colgroup" colspan={form === 'change' ? 2 : 3}>{name}</th>
          {/each}
          {#if form === 'change'}<th scope="colgroup" colspan="2">{texts.change}</th>{/if}
        </tr>
      {/if}
      <tr>
        <th scope="col">{words.columns.party}</th>
        {#if form !== 'votes'}<th scope="col">{texts.votes}</th>{/if}
        {#each chambers as { key, name, official } (key)}
          {#if form === 'change'}
            <th scope="col" class="first">{texts.seats}</th>
            <th scope="col">%</th>
          {:else if form === 'laws'}
            <th scope="col" class="first" colspan={official ? 2 : 1}>{name}</th>
          {:else}
            <th scope="col" class="first">{texts.official}</th>
            <th scope="col">{texts.this_law}</th>
            <th scope="col"><span class="unseen">{texts.change}</span></th>
          {/if}
        {/each}
        {#if form === 'change'}
          <th scope="col" class="first">{texts.seats}</th>
          <th scope="col">%</th>
        {/if}
      </tr>
    </thead>
    <tbody>
      {#each rows as { row, name, colors } (name)}
        <tr class={{ all: row === 'all' }}>
          <th scope="row">
            {#if row !== 'all'}
              <span class="dot" style={colors && `background:light-dark(${colors[0]},${colors[1]})`}
              ></span>
            {/if}{name}
          </th>
          {#if form !== 'votes'}<td>{getShare(row)}</td>{/if}
          {#each chambers as { key, outcome, official, isOld } (key)}
            {const seats = $derived(outcome ? getSeats(outcome, row) : null)}
            {const before = $derived(official ? getSeats(official, row) : null)}
            {#if form === 'votes'}<td class="first">{before}</td>{/if}
            <td class={{ first: form !== 'votes', old: isOld }}>{seats ?? '–'}</td>
            {#if form === 'change'}
              <td class={{ quiet: true, old: isOld }}>{outcome ? getPart(outcome, row) : '–'}</td>
            {:else if before !== null}
              <td class={{ quiet: true, new: seats !== null && seats !== before, old: isOld }}>
                {seats === null ? '' : getChange(before, seats)}
              </td>
            {/if}
          {/each}
          {#if form === 'change'}
            {const second = $derived(chambers[1])}
            {const before = $derived(chambers[0].outcome ? getSeats(chambers[0].outcome, row) : 0)}
            {const after = $derived(second.outcome ? getSeats(second.outcome, row) : before)}
            {const isNew = $derived(before !== after)}
            <td class={{ first: true, new: isNew, old: second.isOld }}>
              {getChange(before, after)}
            </td>
            <td class={{ new: isNew, old: second.isOld }}>{getRelative(before, after)}</td>
          {/if}
        </tr>
      {/each}
    </tbody>
  </table>
</div>

<style>
  .box {
    /* holds the hidden words of its head */
    position: relative;
    max-width: none;
  }
  td,
  tbody th {
    padding-block: 4px;
    white-space: nowrap;
  }
  thead th {
    padding-bottom: 6px;
    white-space: nowrap;
  }
  .over th {
    color: var(--ink);
    font-weight: 600;
    padding-bottom: 0;
  }
  .over th:nth-child(1) {
    text-align: right;
  }
  .first {
    padding-left: 24px;
  }
  .quiet {
    color: var(--muted);
  }
  .new {
    background: var(--law-soft);
    color: var(--ink);
  }
  .all > * {
    font-weight: 600;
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
</style>
