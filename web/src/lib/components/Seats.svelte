<!-- The seats of each party under a drawing: the dot, the name and the number. -->
<script lang="ts">
  import { TEXTS, type Language } from '#lib/language.ts';
  import type { Party } from '#lib/types.ts';

  let {
    result,
    language,
    digits = 1,
    hasIndependent = !!result.independent
  }: {
    result: { parties: Party[]; independent?: number };
    language: Language;
    /** The digits every number keeps room for, where the numbers change. */
    digits?: number;
    /** Whether members without a party are listed, also while there are none yet. */
    hasIndependent?: boolean;
  } = $props();
</script>

<ul>
  {#each result.parties as party (party.id)}
    <li data-party={party.id}>
      <span class="dot" style={`background:light-dark(${party.colors[0]},${party.colors[1]})`}
      ></span>{party.name} <span class="seats" style:min-width={`${digits}ch`}>{party.seats}</span>
    </li>
  {/each}
  {#if hasIndependent}
    <li>
      {TEXTS[language].page.independent}
      <span class="seats" style:min-width={`${digits}ch`}>{result.independent}</span>
    </li>
  {/if}
</ul>

<style>
  ul {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 4px 24px;
    font-variant-numeric: tabular-nums;
  }
  li {
    white-space: nowrap;
  }
  .seats {
    display: inline-block;
    text-align: right;
  }
  @media (max-width: 820px) {
    ul {
      gap: 4px 16px;
    }
  }
</style>
