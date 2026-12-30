<!-- By what the seats of a chamber are told apart, and the key to it. -->
<script lang="ts">
  import { TEXTS, type Language } from '#lib/language.ts';
  import { GROUPS, SHOWN, type Group, type Shown } from '#lib/seats.ts';
  import { getUnitWords } from '#lib/words.ts';
  import Swatch from './Swatch.svelte';

  let {
    shown = $bindable(),
    isTwoTone = $bindable(),
    options = SHOWN,
    unit,
    count,
    language
  }: {
    shown: Shown;
    isTwoTone: boolean;
    options?: readonly Shown[];
    /** The kind of unit in which one person each is elected. */
    unit: string;
    /** Counts the seats of each group, where there is only one chamber. */
    count?: (shown: Shown) => Record<Group, number>;
    language: Language;
  } = $props();

  const texts = $derived(TEXTS[language].look);
  const units = $derived(getUnitWords(unit, language));

  function getName(name: Shown): string {
    return name === 'origin' ? units.origin : texts.names[name];
  }
  /** The words for a group. Some speak of the kind of unit, and those are with its words. */
  function getGroupName(name: Exclude<Shown, 'party'>, group: Group): string {
    if (name === 'origin' && group === 'first') return units.origin_first;
    if ((name === 'win' || name === 'close') && group === 'third') return units.rest;
    return (texts.groups[name] as Record<string, string>)[group];
  }
  // what is no longer offered is no longer shown
  $effect(() => {
    if (!options.includes(shown)) shown = 'party';
  });
</script>

<div class="toggles" role="group" aria-label={texts.title}>
  {#each options as name (name)}
    <button aria-pressed={shown === name} onclick={() => (shown = name)}>{getName(name)}</button>
  {/each}
</div>
<!-- All keys lie in one place and only one is seen, so the longest keeps the room. -->
<div class="signs">
  {#each options as name (name)}
    <div class={{ groups: true, unseen: name !== shown }} aria-hidden={name !== shown}>
      {#if name === 'party'}
        <span>{texts.party}</span>
      {:else}
        {const counts = $derived(count?.(name))}
        {#each GROUPS[name] as group (group)}
          <span class="group">
            <Swatch {group} {isTwoTone} isFaint={name === 'together'} />{getGroupName(
              name,
              group
            )}{counts ? `: ${counts[group]}` : ''}
          </span>
        {/each}
        {#if name === 'extra'}<span>{texts.extra_note}</span>{/if}
      {/if}
    </div>
  {/each}
</div>
<label class={{ unseen: shown === 'party' }}>
  <input type="checkbox" bind:checked={isTwoTone} disabled={shown === 'party'} />
  {texts.two_tone}</label
>

<style>
  .toggles {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }
  .toggles button {
    height: 34px;
    padding: 0 10px;
    border: 1px solid var(--control);
    border-radius: 4px;
    text-align: center;
    white-space: nowrap;
    font-size: var(--size-small);
  }
  .toggles button[aria-pressed='true'] {
    background: var(--ink);
    color: var(--paper);
  }
  .signs {
    display: grid;
    margin-top: 8px;
    font-size: var(--size-small);
    line-height: 28px;
    color: var(--muted);
  }
  .groups {
    grid-area: 1 / 1;
    display: flex;
    flex-wrap: wrap;
    align-content: start;
    gap: 2px 20px;
  }
  .unseen {
    visibility: hidden;
  }
  label {
    min-height: 28px;
    font-size: var(--size-small);
    color: var(--muted);
  }
  .group,
  label {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    white-space: nowrap;
  }
  input {
    width: 16px;
    height: 16px;
    margin: 0;
    accent-color: var(--ink);
  }
  @media (max-width: 820px) {
    .toggles button {
      height: 44px;
    }
    label {
      min-height: 44px;
    }
  }
</style>
