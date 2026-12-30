<!-- Which parties have a majority together: parties to choose, a kind of majority, and one bar per
     chamber. The groups and the seats needed come from the engine; the page adds up the chosen. -->
<script lang="ts">
  import { fill, TEXTS, type Language } from '#lib/language.ts';
  import { getParties, sumSeats } from '#lib/outcome.ts';
  import type { Government, MajorityKind, Outcome } from '#lib/types.ts';

  let {
    chambers,
    together = $bindable(),
    kind = $bindable(),
    government,
    language
  }: {
    chambers: { key: string; name: string; outcome: Outcome | null; isOld: boolean }[];
    together: string[];
    kind: MajorityKind;
    government: Government | null;
    language: Language;
  } = $props();

  const KINDS: MajorityKind[] = ['half', 'three_fifths', 'two_thirds'];
  /** The engine lists the groups of this many parties, the largest. */
  const LISTED = 8;

  const texts = $derived(TEXTS[language].builder);
  const parties = $derived(getParties(chambers.map((chamber) => chamber.outcome)));
  const last = $derived(chambers.findLast((chamber) => chamber.outcome));
  const isGovernment = $derived(
    government !== null &&
      government.parties.length === together.length &&
      government.parties.every((party) => together.includes(party))
  );

  function getNames(ids: readonly string[]): string {
    return ids.map((id) => parties.find((party) => party.id === id)?.name ?? id).join(', ');
  }
  function toggle(party: string): void {
    together = together.includes(party)
      ? together.filter((other) => other !== party)
      : [...together, party];
  }
  function getVerdict(outcome: Outcome): string {
    const gap = sumSeats(outcome, together) - outcome.majorities[kind].needed;
    if (gap < 0) return fill(texts.short, { gap: String(-gap) });
    return gap === 0 ? texts.just : fill(texts.over, { gap: String(gap) });
  }
</script>

<section>
  <h2>{texts.title}</h2>
  <div class="kinds" role="group" aria-label={texts.kind}>
    {#each KINDS as name (name)}
      <button aria-pressed={kind === name} onclick={() => (kind = name)}>{texts[name]}</button>
    {/each}
  </div>
  {#each chambers as { key, name, outcome, isOld } (key)}
    {#if outcome}
      {const needed = $derived(outcome.majorities[kind].needed)}
      {const held = $derived(sumSeats(outcome, together))}
      <div class={{ chamber: true, old: isOld }}>
        <p><span>{name}</span><b>{held}</b></p>
        <div
          class="bar"
          role="img"
          aria-label={fill(texts.bar, {
            held: String(held),
            size: String(outcome.size),
            needed: String(needed)
          })}
        >
          {#each outcome.parties.filter((party) => together.includes(party.id)) as party (party.id)}
            <span
              style={`width:${(100 * party.seats) / outcome.size}%;background:light-dark(${party.colors[0]},${party.colors[1]})`}
            ></span>
          {/each}
          <i style={`left:${(100 * needed) / outcome.size}%`}></i>
        </div>
        <p class="needs"><span>{fill(texts.needs, { needed: String(needed), size: String(outcome.size) })}</span><b>{getVerdict(outcome)}</b></p>
      </div>
    {/if}
  {/each}

  <div class="parties" role="group" aria-label={texts.parties}>
    {#each parties as party (party.id)}
      <button aria-pressed={together.includes(party.id)} onclick={() => toggle(party.id)}>
        <span class="dot" style={`background:light-dark(${party.colors[0]},${party.colors[1]})`}
        ></span>{party.name}
      </button>
    {/each}
  </div>

  <p class="office">
    {#if government}
      {texts.government}: {getNames(government.parties)}
      (<a href={government.url}>{government.publisher}</a>).
      <button class={{ link: true, hidden: isGovernment }} onclick={() => (together = [...government.parties])}
        >{texts.take}</button
      >
    {:else}
      {texts.no_government}
    {/if}
  </p>

  {#if last?.outcome}
    {const groups = $derived(last.outcome.majorities[kind].groups)}
    <details>
      <summary>{fill(texts.possible, { number: String(groups.length) })}</summary>
      <p class="quiet">
        {fill(texts.possible_note, { name: last.name })}
        {#if last.outcome.parties.length > LISTED}{texts.largest}{/if}
      </p>
      <ul>
        {#each groups as group (group.join())}
          <li>
            <button onclick={() => (together = [...group])}>
              <span>{getNames(group)}</span><span>{sumSeats(last.outcome, group)}</span>
            </button>
          </li>
        {/each}
      </ul>
    </details>
  {/if}
</section>

<style>
  .kinds {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    border: 1px solid var(--control);
    border-radius: 4px;
    margin-bottom: 12px;
  }
  .kinds button {
    height: 36px;
    text-align: center;
    white-space: nowrap;
    font-size: var(--size-small);
  }
  .kinds button[aria-pressed='true'] {
    background: var(--ink);
    color: var(--paper);
  }
  /* below the bars, so that many small parties push none of them out of sight */
  .parties {
    margin-top: 16px;
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }
  .parties button {
    height: 34px;
    padding: 0 10px;
    border: 1px solid var(--line);
    border-radius: 4px;
    white-space: nowrap;
    color: var(--muted);
  }
  .parties button[aria-pressed='true'] {
    border-color: var(--ink);
    color: var(--ink);
    background: var(--surface);
  }
  .chamber {
    margin-top: 16px;
    font-variant-numeric: tabular-nums;
  }
  .chamber p {
    display: flex;
    justify-content: space-between;
    gap: 8px;
    margin: 0;
    line-height: 1.35;
  }
  .chamber b {
    font-weight: 600;
    text-align: right;
  }
  .needs {
    font-size: var(--size-small);
    color: var(--muted);
  }
  .needs b {
    color: var(--ink);
  }
  .bar {
    position: relative;
    display: flex;
    height: 14px;
    margin: 6px 0;
    border: 1px solid var(--control);
  }
  .bar i {
    position: absolute;
    top: -5px;
    bottom: -5px;
    width: 2px;
    margin-left: -1px;
    background: var(--ink);
    outline: 1px solid var(--paper);
  }
  .office {
    margin: 16px 0 8px;
  }
  .link {
    text-decoration: underline;
    text-underline-offset: 3px;
    text-decoration-thickness: 1px;
    line-height: 32px;
  }
  .hidden {
    visibility: hidden;
  }
  ul {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  li button {
    display: flex;
    justify-content: space-between;
    gap: 12px;
    width: 100%;
    padding: 5px 0;
    font-variant-numeric: tabular-nums;
  }
  li:not(:last-child) {
    border-bottom: 1px solid var(--line);
  }
  li button:hover span:first-child {
    text-decoration: underline;
    text-underline-offset: 3px;
    text-decoration-thickness: 1px;
  }
  .quiet {
    font-size: var(--size-small);
    color: var(--muted);
  }
  .old {
    opacity: 0.45;
  }
  @media (max-width: 820px) {
    .kinds button,
    .parties button,
    li button {
      min-height: 44px;
      align-items: center;
    }
  }
</style>
