<!-- The way from votes to seats as one picture: the votes on top, the laws they go through, and the
     chambers they lead to. One of a row is joined to all of the next. The chambers are the head of
     the table under them: both have the same columns. -->
<script lang="ts" module>
  import type { Group, Pick } from '#lib/seats.ts';
  import type { Outcome } from '#lib/types.ts';

  export interface VotesCard {
    key: string;
    name: string;
    outcome: Outcome;
  }
  export interface LawCard {
    key: string;
    name: string;
    note: string;
    /** One mark per rule, in the order of the law. */
    marks: ('on' | 'off' | 'blocked' | 'changed')[];
  }
  export interface ChamberCard {
    key: string;
    name: string;
    note: string;
    isTrouble: boolean;
    isOld: boolean;
    svg: string | null;
    label: string;
    /** The election it belongs to; between two of them no seat moves. */
    slug?: string;
    group?: (pick: Pick, all: number) => Group;
    picked?: Pick | null;
  }
</script>

<script lang="ts">
  import type { Snippet } from 'svelte';
  import { TEXTS, type Language } from '#lib/language.ts';
  import { getLayout } from '#lib/outcome.ts';
  import Chamber from './Chamber.svelte';

  let {
    votes,
    laws,
    chambers,
    language,
    isTwoTone = false,
    isSecondSmall = false,
    raised = [],
    isMirrored = false,
    pick,
    controls,
    children
  }: {
    votes: VotesCard[];
    laws: LawCard[];
    chambers: ChamberCard[];
    language: Language;
    isTwoTone?: boolean;
    isSecondSmall?: boolean;
    /** The parties that are put together, in every chamber. */
    raised?: readonly string[];
    /** Whether two chambers stand left and right of what tells them apart. */
    isMirrored?: boolean;
    pick?: (key: string, pick: Pick | null) => void;
    /** What says how the chambers are drawn, above the box that scrolls. */
    controls?: Snippet;
    /** The table under the chambers. */
    children?: Snippet;
  } = $props();

  /** From this share of the votes on a name fits under its part of the bar. */
  const NAMED = 5;

  const texts = $derived(TEXTS[language].flow);
  const number = $derived(chambers.length);
  const layout = $derived(getLayout(number, isMirrored));
  const tenth = $derived(
    new Intl.NumberFormat(language, { minimumFractionDigits: 1, maximumFractionDigits: 1 })
  );

  function getParts(outcome: Outcome): { id: string; name: string; share: number; color: string }[] {
    const parts = outcome.parties.map(({ id, name, colors }) => ({
      id,
      name,
      share: outcome.shares[id] ?? 0,
      color: `light-dark(${colors[0]},${colors[1]})`
    }));
    const rest = 100 - parts.reduce((sum, part) => sum + part.share, 0);
    return [...parts, { id: '', name: texts.others, share: Math.max(0, rest), color: 'var(--line)' }];
  }
</script>

{#snippet links(from: number, to: number)}
  <svg class="links" viewBox="0 0 100 1" preserveAspectRatio="none" aria-hidden="true">
    {#each { length: number }, at (at)}
      {const above = $derived(from === 1 ? layout.middle : layout.middles[at])}
      {const below = $derived(to === 1 ? layout.middle : layout.middles[at])}
      <path d={`M${above} 0C${above} 0.6 ${below} 0.4 ${below} 1`} />
    {/each}
  </svg>
{/snippet}

{@render controls?.()}
<!-- svelte-ignore a11y_no_noninteractive_tabindex -- a box that scrolls needs the keyboard -->
<div
  class="flow"
  style:--template={layout.template}
  style:--least={`${layout.least}px`}
  role="group"
  aria-label={texts.label}
  tabindex="0"
>
  <div class={{ inner: true, mirrored: isMirrored }}>
    <div class={{ row: true, one: votes.length === 1 }}>
      {#each votes as card, at (card.key)}
        <div class="votes" style:grid-column={votes.length > 1 ? layout.places[at] : layout.all}>
          <p class="name">{card.name}</p>
          <div class="bar" role="img" aria-label={texts.votes}>
            {#each getParts(card.outcome) as part (part.name)}
              <span
                data-party={part.id}
                style={`width:${part.share}%;background:${part.color}`}
                title={`${part.name} ${tenth.format(part.share)} %`}
              ></span>
            {/each}
          </div>
          {#if votes.length === 1}
            <div class="names">
              {#each getParts(card.outcome) as part (part.name)}
                <span class={{ narrow: part.share < 13 }} data-party={part.id} style={`width:${part.share}%`}>
                  {#if part.share >= NAMED}{part.name}<br />{tenth.format(part.share)} %{/if}
                </span>
              {/each}
            </div>
          {/if}
        </div>
      {/each}
    </div>
    {@render links(votes.length, laws.length)}
    <div class={{ row: true, one: laws.length === 1 }}>
      {#each laws as card, at (card.key)}
        <div class="law" style:grid-column={laws.length > 1 ? layout.places[at] : layout.all}>
          <p class="name">{card.name}</p>
          <div class="marks" aria-hidden="true">
            {#each card.marks as mark, at (at)}<i class={mark}></i>{/each}
          </div>
          <p class="note">{card.note}</p>
        </div>
      {/each}
    </div>
    {@render links(laws.length, number)}
    <div class="row">
      {#each chambers as card, at (card.key)}
        <div class={{ result: true, old: card.isOld }} style:grid-column={layout.places[at]}>
          <div class="room">
            {#if card.svg}
              <Chamber
                drawing={card.svg}
                election={card.slug}
                label={card.label}
                group={card.group}
                {isTwoTone}
                {isSecondSmall}
                {raised}
                picked={card.picked}
                pick={pick && ((its) => pick(card.key, its))}
              />
            {/if}
          </div>
          <p class="name">{card.name}</p>
          <p class={{ note: true, trouble: card.isTrouble }}>{card.note}</p>
        </div>
      {/each}
    </div>
    {@render children?.()}
  </div>
</div>

<style>
  .flow {
    overflow-x: auto;
    container-type: inline-size;
    /* half a gap on each side, so that a line meets the middle of its card; and room for the
       ring of a focused chamber */
    padding: 3px 8px;
    margin: -3px -8px;
  }
  .inner {
    min-width: var(--least);
  }
  .row {
    display: grid;
    grid-template-columns: var(--template);
  }
  .row.one {
    justify-items: center;
  }
  /* half a gap on each side of a card */
  .row > * {
    padding-inline: 8px;
  }
  p {
    margin: 0;
  }
  .name {
    font-weight: 600;
    font-size: var(--size-list);
    line-height: 1.3;
    text-align: center;
  }
  .note {
    font-size: var(--size-small);
    line-height: 1.3;
    color: var(--muted);
    text-align: center;
    min-height: 1.3em;
  }
  .note.trouble {
    color: var(--stop);
    font-weight: 600;
  }
  .votes {
    width: 100%;
  }
  .one .votes {
    max-width: 620px;
  }
  .bar,
  .names {
    display: flex;
  }
  .bar {
    height: 16px;
    margin-top: 6px;
  }
  .bar span:not(:last-child) {
    border-right: 1px solid var(--paper);
  }
  .names span {
    font-size: var(--size-small);
    line-height: 1.3;
    padding-top: 2px;
    color: var(--muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  /* a number that is cut off would say something else */
  @media (max-width: 820px) {
    .names .narrow {
      visibility: hidden;
    }
  }
  .links {
    display: block;
    width: 100%;
    height: 30px;
  }
  .links path {
    fill: none;
    stroke: var(--control);
    stroke-width: 1.5px;
    vector-effect: non-scaling-stroke;
  }
  .row > .law {
    margin-inline: 8px;
    padding: 8px;
    border: 1px solid var(--law);
    border-radius: 4px;
    background: var(--surface);
  }
  .one > .law {
    width: 100%;
    max-width: 348px;
  }
  .marks {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 4px;
    margin: 6px 0 4px;
  }
  .marks i {
    width: 9px;
    height: 9px;
    /* a mark is a lighter fill in a darker outline of the same colour */
    border: 1.5px solid var(--law);
    background: var(--law-fill);
    border-radius: 2px;
  }
  .marks .off {
    background: none;
    border-color: var(--faint);
  }
  .marks .changed {
    outline: 1.5px solid var(--ink);
    outline-offset: 1px;
  }
  .marks .blocked {
    background: none;
    border-color: var(--stop);
  }
  .result {
    padding-top: 8px;
  }
  /* every plan and every size takes the same room, so nothing below moves */
  .room {
    aspect-ratio: 1.85;
    max-width: 440px;
    margin: 0 auto 8px;
  }
  .room :global(.chamber),
  .room :global(svg) {
    height: 100%;
  }
  .old .room {
    opacity: 0.45;
  }
</style>
