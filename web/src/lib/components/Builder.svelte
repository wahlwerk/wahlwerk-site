<!-- Which parties have a majority together: a kind of majority or a number of seats, parties to
     choose, and what they hold in each chamber. The groups and the seats needed come from the
     engine; the page adds up the chosen. The line in the picture is that of the same majority. -->
<script lang="ts">
  import { TEXTS, type Language } from '#lib/language.ts';
  import { getParties, sumSeats } from '#lib/outcome.ts';
  import { getNeeded } from '#lib/seats.ts';
  import type { Government, MajorityKind, Outcome } from '#lib/types.ts';

  let {
    chambers,
    together = $bindable(),
    majority = $bindable(),
    government,
    groups,
    language
  }: {
    chambers: { key: string; name: string; outcome: Outcome | null; isOld: boolean }[];
    together: string[];
    /** A kind, or a number of seats. */
    majority: MajorityKind | number;
    government: Government | null;
    /** The possible majorities in the last chamber; null while they are on their way. */
    groups: string[][] | null;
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
  /** A number typed in is the majority; an empty field is one half again. */
  function type(input: HTMLInputElement): void {
    isWrong = input.validity.badInput || (input.value !== '' && !input.validity.valid);
    if (!isWrong) majority = input.value === '' ? 'half' : input.valueAsNumber;
  }
  let isWrong = $state(false);
  const size = $derived(Math.max(1, ...chambers.map(({ outcome }) => outcome?.size ?? 0)));
  function getGap(gap: number): string {
    return gap > 0 ? `+${gap}` : gap < 0 ? `−${-gap}` : '0';
  }
</script>

<section>
  <h2>{texts.title}</h2>
  <div class="kinds" role="group" aria-label={texts.kind}>
    {#each KINDS as name (name)}
      <button
        aria-pressed={majority === name}
        onclick={() => {
          majority = name;
          isWrong = false;
        }}>{texts[name]}</button
      >
    {/each}
    <input
      type="number"
      min="1"
      max={size}
      step="1"
      class={{ on: typeof majority === 'number' }}
      placeholder={texts.fixed}
      aria-label={texts.fixed_label}
      title={texts.fixed_label}
      aria-invalid={isWrong}
      value={typeof majority === 'number' ? majority : null}
      oninput={(event) => type(event.currentTarget)}
    />
  </div>
  <table>
    <thead>
      <tr>
        <th scope="col">{texts.chamber}</th>
        <th scope="col">{texts.held}</th>
        <th scope="col">{texts.needed}</th>
        <th scope="col"><span class="unseen">{texts.gap}</span>±</th>
      </tr>
    </thead>
    <tbody>
      {#each chambers as { key, name, outcome, isOld } (key)}
        {#if outcome}
          {const needed = $derived(getNeeded(outcome, majority))}
          {const held = $derived(sumSeats(outcome, together))}
          <tr class={{ old: isOld }}>
            <th scope="row">{name}</th>
            <td>{held}</td>
            <td>{needed}</td>
            <td class={{ enough: held >= needed }}>{getGap(held - needed)}</td>
          </tr>
        {/if}
      {/each}
    </tbody>
  </table>

  <div class="parties" role="group" aria-label={texts.parties}>
    {#each parties as party (party.id)}
      <button data-names={party.id} aria-pressed={together.includes(party.id)} onclick={() => toggle(party.id)}>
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
    {const { name } = $derived(last)}
    {const outcome = $derived(last.outcome)}
    <details>
      <summary>{texts.possible}</summary>
      <table>
        <thead>
          <tr><th scope="col">{name}</th><th scope="col">{texts.seats}</th></tr>
        </thead>
        <tbody>
          {#each groups ?? [] as group (group.join())}
            <tr>
              <th scope="row">
                <button onclick={() => (together = [...group])}>{getNames(group)}</button>
              </th>
              <td>{outcome && sumSeats(outcome, group)}</td>
            </tr>
          {/each}
        </tbody>
      </table>
      {#if groups && !groups.length}<p class="quiet">{texts.none_possible}</p>{/if}
      {#if (outcome?.parties.length ?? 0) > LISTED}<p class="quiet">{texts.largest}</p>{/if}
    </details>
  {/if}
</section>

<style>
  .kinds {
    display: grid;
    grid-template-columns: repeat(3, 1fr) 1.5fr;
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
  .kinds input {
    width: 100%;
    min-width: 0;
    height: 36px;
    padding: 0 6px;
    border: 0;
    border-left: 1px solid var(--line);
    border-radius: 0 3px 3px 0;
    background: var(--surface);
    color: var(--ink);
    font: inherit;
    font-size: var(--size-small);
    text-align: right;
  }
  .kinds input::placeholder {
    color: var(--muted);
    opacity: 1;
  }
  .kinds button[aria-pressed='true'],
  .kinds input.on {
    background: var(--ink);
    color: var(--paper);
  }
  .kinds [aria-invalid='true'] {
    background: var(--surface);
    color: var(--stop);
    text-decoration: underline wavy;
  }
  /* below the numbers, so that many small parties push none of them out of sight */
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
  section table thead th:nth-child(n) {
    min-width: 0;
    padding: 0 0 4px 8px;
  }
  section table :is(thead, tbody) th:first-child {
    padding-left: 0;
  }
  section table tbody :is(td, th) {
    padding: 4px 0 4px 8px;
    line-height: 1.3;
    white-space: normal;
  }
  .enough {
    font-weight: 600;
  }
  .unseen {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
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
  tbody button {
    width: 100%;
    text-decoration: underline;
    text-decoration-color: var(--control);
    text-decoration-thickness: 1px;
    text-underline-offset: 3px;
  }
  tbody button:hover {
    text-decoration-color: var(--ink);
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
    .kinds input,
    tbody button {
      min-height: 44px;
      align-items: center;
    }
  }
  @media (max-width: 820px) {
    .link {
      min-height: 44px;
    }
  }
</style>
