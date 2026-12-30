<script lang="ts">
  import { resolve } from '$app/paths';
  import { page } from '$app/state';
  import { getLanguage, TEXTS } from '#lib/language.ts';

  const language = $derived(getLanguage(page.url.pathname));
  const texts = $derived(TEXTS[language].error);
  const elections = $derived(Object.entries(TEXTS[language].elections));

  function getAddress(election: string): string {
    return language === 'de'
      ? resolve('/de/elections/[election]', { election })
      : resolve('/elections/[election]', { election });
  }
</script>

<svelte:head><title>{texts.title}</title></svelte:head>

<main class="frame">
  <h1>{page.status === 404 ? texts.title : texts.failed}</h1>
  <p>{page.status === 404 ? texts.text : texts.retry}</p>
  {#if page.status !== 404}
    <button onclick={() => location.reload()}>{texts.again}</button>
  {/if}
  <ul>
    {#each elections as [slug, election] (slug)}
      <li>
        <a href={getAddress(slug)}>{election.title}</a>
      </li>
    {/each}
  </ul>
</main>

<style>
  button {
    height: 44px;
    padding: 0 16px;
    border: 1px solid var(--control);
    border-radius: 4px;
  }
  li {
    line-height: 44px;
  }
</style>
