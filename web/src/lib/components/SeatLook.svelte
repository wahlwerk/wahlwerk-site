<!-- How a chamber is drawn: by what its seats are told apart, in which colours, and what a page
     adds to that. Beside it, at the top right, stands the key. -->
<script lang="ts">
  import type { Snippet } from 'svelte';
  import { TEXTS, type Language } from '#lib/language.ts';
  import { GROUPS, PLANS, SHOWN, type Group, type Shown } from '#lib/seats.ts';
  import type { Plan } from '#lib/types.ts';
  import { getGroupName, getUnitWords } from '#lib/words.ts';
  import Swatch from './Swatch.svelte';

  let {
    shown = $bindable(),
    isTwoTone = $bindable(),
    options = SHOWN,
    plan = $bindable(),
    hasSeats = $bindable(),
    filled,
    unit,
    count,
    language,
    children
  }: {
    shown: Shown;
    isTwoTone: boolean;
    options?: readonly Shown[];
    plan: Plan;
    /** Whether every seat is drawn, and not one shape per party. */
    hasSeats: boolean;
    /** The seats of a chamber that still fills. They are told apart by that alone; null once it
     *  is full, and left out where a page shows no other. */
    filled?: { given: number; owed: number; open: number } | null;
    /** The kind of unit in which one person each is elected. */
    unit: string;
    /** Counts the seats of each group, where no table under the chamber does. */
    count?: (shown: Shown) => Record<Group, number>;
    language: Language;
    /** What stands between the fields and the key: the chamber, where there is only one. */
    children?: Snippet;
  } = $props();

  const texts = $derived(TEXTS[language].look);
  const forms = $derived(TEXTS[language].try);
  const stages = $derived(TEXTS[language].page);
  const units = $derived(getUnitWords(unit, language));
  const tenth = $derived(
    new Intl.NumberFormat(language, { minimumFractionDigits: 1, maximumFractionDigits: 1 })
  );
  const now = $derived(hasSeats && !filled ? shown : 'party');

  function getName(name: Shown): string {
    return name === 'origin' ? units.origin : texts.names[name];
  }
  // what is no longer offered is no longer shown
  $effect(() => {
    if (!options.includes(shown)) shown = 'party';
  });
</script>

<div class="head">
<div class="fields">
  <label
    >{forms.plan}
    <select bind:value={plan}>
      {#each PLANS as name (name)}<option value={name}>{forms.plans[name]}</option>{/each}
    </select></label
  >
  <div class="field">
    <span id="form">{forms.form}</span>
    <div class="switch" role="group" aria-labelledby="form">
      <button aria-pressed={hasSeats} onclick={() => (hasSeats = true)}>{forms.seats}</button>
      <button aria-pressed={!hasSeats} onclick={() => (hasSeats = false)}>{forms.shape}</button>
    </div>
  </div>
  <label
    >{texts.title}
    <select bind:value={shown} disabled={!hasSeats || !!filled}>
      {#each options as name (name)}<option value={name}>{getName(name)}</option>{/each}
    </select></label
  >
  <div class="field">
    <span id="colors">{texts.colors}</span>
    <div class="switch" role="group" aria-labelledby="colors">
      {#each [false, true] as isOwn (isOwn)}
        <button
          aria-pressed={isTwoTone === isOwn}
          disabled={now === 'party'}
          onclick={() => (isTwoTone = isOwn)}>{isOwn ? texts.groups_own : texts.own}</button
        >
      {/each}
    </div>
  </div>
</div>
<!-- All keys lie in one place and only one is seen, so the longest keeps the room. -->
<div class="signs">
  {#if filled !== undefined}
    <div class={{ groups: true, unseen: !filled }} aria-hidden={!filled}>
      <table>
        <tbody>
          {#each [{ key: 'given', name: stages.state_given }, { key: 'owed', name: stages.state_owed }, { key: 'open', name: stages.state_open }] as const as { key, name } (key)}
            <tr>
              <th scope="row"
                ><span class="group"
                  ><span class={{ unseen: !hasSeats }}><Swatch
                    group={key === 'given' ? 'first' : 'second'}
                    isTwoTone={false}
                    isSecondSmall={false}
                    isOpen={key === 'open'}
                  /></span>{name}</span
                ></th
              >
              <td>{filled?.[key] ?? 0}</td>
            </tr>
          {/each}
        </tbody>
      </table>
      <!-- its room is kept, so that the numbers below stay where they are -->
      <span class={{ note: true, unseen: hasSeats || !filled }}>{stages.state_shape}</span>
    </div>
  {/if}
  {#each options as name (name)}
    {const isSeen = $derived(name === now && !filled)}
    <div class={{ groups: true, unseen: !isSeen }} aria-hidden={!isSeen}>
      {#if name === 'party'}
        <span>{hasSeats ? texts.party : texts.shape}</span>
      {:else if count}
        {const counts = $derived(count(name))}
        {const all = $derived(counts.first + counts.second + counts.third)}
        <table>
          <thead>
            <tr><th scope="col">{texts.group}</th><th scope="col">{texts.seats}</th><th scope="col">%</th></tr>
          </thead>
          <tbody>
            {#each GROUPS[name] as group (group)}
              <tr>
                <th scope="row"
                  ><span class="group"
                    ><Swatch {group} {isTwoTone} isSecondSmall={name === 'together'} />{getGroupName(
                      name,
                      group,
                      unit,
                      language
                    )}</span
                  ></th
                >
                <td>{counts[group]}</td>
                <td>{tenth.format((100 * counts[group]) / all)}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      {:else}
        {#each GROUPS[name] as group (group)}
          <span class="group"
            ><Swatch {group} {isTwoTone} isSecondSmall={name === 'together'} />{getGroupName(
              name,
              group,
              unit,
              language
            )}</span
          >
        {/each}
        {#if name === 'extra'}<span>{texts.extra_note}</span>{/if}
      {/if}
    </div>
  {/each}
</div>
</div>
{@render children?.()}

<style>
  /* the fields left and the key right; where both do not fit, the key stands under the fields */
  .head {
    display: flex;
    flex-wrap: wrap;
    align-items: start;
    justify-content: space-between;
    gap: 8px 24px;
  }
  .fields {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 12px;
  }
  .fields :global(:is(label, .field)) {
    display: grid;
    gap: 2px;
    font-size: var(--size-small);
    color: var(--muted);
    text-align: left;
  }
  .fields :global(select) {
    height: 36px;
    max-width: 168px;
    padding: 0 8px;
    font: inherit;
    font-size: var(--size-small);
    color: var(--ink);
    background: var(--surface);
    border: 1px solid var(--control);
    border-radius: 4px;
  }
  .fields :global(.switch) {
    display: flex;
    border: 1px solid var(--control);
    border-radius: 4px;
  }
  .fields :global(.switch button) {
    height: 34px;
    padding: 0 10px;
    white-space: nowrap;
    color: var(--ink);
  }
  .fields :global(.switch button[aria-pressed='true']) {
    background: var(--ink);
    color: var(--paper);
  }
  .fields :global(:is(select, button):disabled) {
    color: var(--faint);
    border-color: var(--line);
    background: none;
    cursor: default;
  }
  .fields :global(.switch:has(button:disabled)) {
    border-color: var(--line);
  }
  .signs {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    flex: 0 1 320px;
    font-size: var(--size-small);
    line-height: 24px;
    color: var(--muted);
  }
  .groups {
    grid-area: 1 / 1;
    display: flex;
    flex-wrap: wrap;
    align-content: start;
    justify-content: flex-end;
    gap: 2px 20px;
    text-align: right;
  }
  .unseen {
    visibility: hidden;
  }
  .note {
    flex-basis: 100%;
  }
  .group {
    display: inline-flex;
    align-items: center;
    gap: 8px;
  }
  .signs table {
    width: auto;
    font-size: var(--size-small);
    color: var(--ink);
  }
  .signs table :is(td, th):nth-child(n) {
    min-width: 0;
    padding: 0 0 0 24px;
    line-height: 22px;
    border: 0;
  }
  .signs table th:first-child {
    padding-left: 0;
    white-space: normal;
  }
  @media (max-width: 820px) {
    .fields :global(:is(select, .switch button)) {
      height: 44px;
    }
  }
</style>
