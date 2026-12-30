<!-- The seats of each party under a drawing: the dot, the name and the number. -->
<script lang="ts">
  import { TEXTS, type Language } from '#lib/language.ts';
  import type { Party } from '#lib/types.ts';

  let {
    result,
    language
  }: { result: { parties: Party[]; independent?: number }; language: Language } = $props();
</script>

<ul>
  {#each result.parties as party (party.id)}
    <li>
      <span class="dot" style={`background:light-dark(${party.colors[0]},${party.colors[1]})`}
      ></span>{party.name} {party.seats}
    </li>
  {/each}
  {#if result.independent}<li>{TEXTS[language].page.independent} {result.independent}</li>{/if}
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
  @media (max-width: 820px) {
    ul {
      gap: 4px 16px;
    }
  }
</style>
