<!-- Every law of the site with its versions, by country and Land. -->
<script lang="ts">
  import { TEXTS, type Language } from '#lib/language.ts';
  import { groupByRegion } from '#lib/regions.ts';
  import type { LawEntry } from '#lib/types.ts';
  import { getPeriod } from '#lib/words.ts';

  let {
    families,
    language,
    address
  }: {
    families: { slug: string; id: string; versions: LawEntry[] }[];
    language: Language;
    address: (slug: string) => string;
  } = $props();

  const texts = $derived(TEXTS[language].laws);
  const countries = $derived(groupByRegion(families, ({ id }) => id, language));
</script>

<svelte:head>
  <title>{texts.title} | wahlwerk</title>
  <meta name="description" content={texts.lead} />
  <meta property="og:title" content={texts.title} />
  <meta property="og:description" content={texts.lead} />
</svelte:head>

<main class="frame">
  <h1>{texts.title}</h1>
  <p class="lead">{texts.lead}</p>
  {#each countries as country (country.key)}
    <section>
      <h2>{country.name}</h2>
      {#each country.regions.flatMap(({ items }) => items) as { slug, versions } (slug)}
        <h3><a href={address(slug)}>{texts.names[slug as keyof typeof texts.names]}</a></h3>
        <ul>
          {#each versions as law (law.short)}
            <li><span>{law.short}</span> <span class="quiet">{getPeriod(law, language)}</span></li>
          {/each}
        </ul>
      {/each}
    </section>
  {/each}
</main>

<style>
  main {
    max-width: 808px;
    padding-bottom: 48px;
  }
  .lead {
    max-width: 680px;
  }
  section {
    margin-top: 48px;
    padding-top: 16px;
    border-top: 1px solid var(--line);
  }
  h2 {
    font-size: var(--size-section);
  }
  h3 {
    margin: 24px 0 4px;
    font-size: var(--size-text);
    line-height: 1.6;
  }
  ul {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  li {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 0 24px;
    padding: 6px 0;
  }
  li:not(:last-child) {
    border-bottom: 1px solid var(--line);
  }
  .quiet {
    color: var(--muted);
  }
</style>
