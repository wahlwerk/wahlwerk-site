<!-- Every election of the site, by country and Land, each as its chamber. -->
<script lang="ts">
  import { fill, TEXTS, type Language } from '#lib/language.ts';
  import { groupByRegion } from '#lib/regions.ts';
  import type { Listed } from '#lib/types.ts';
  import { getDay } from '#lib/words.ts';

  let {
    elections,
    language,
    address
  }: { elections: Listed[]; language: Language; address: (slug: string) => string } = $props();

  const texts = $derived(TEXTS[language]);
  const lead = $derived(fill(texts.index.lead, { count: String(elections.length) }));
  const countries = $derived(groupByRegion(elections, ({ body }) => body, language));
</script>

<svelte:head>
  <title>{texts.index.title} | wahlwerk</title>
  <meta name="description" content={lead} />
  <meta property="og:title" content={texts.index.title} />
  <meta property="og:description" content={lead} />
</svelte:head>

<main class="frame">
  <h1>{texts.index.title}</h1>
  <p>{lead}</p>
  {#each countries as country (country.key)}
    <section>
      <h2>{country.name}</h2>
      {#each country.regions as region (region.key)}
        <h3>{region.name}</h3>
        <ul>
          {#each region.items as election (election.slug)}
            <li>
              <a href={address(election.slug)}>
                <!-- eslint-disable-next-line svelte/no-at-html-tags -- drawn by the engine -->
                <span class="drawing" aria-hidden="true">{@html election.drawing}</span>
                <span class="day">{getDay(election.day, language)}</span>
                <span class="size">{election.size} {texts.page.seats}</span>
              </a>
            </li>
          {/each}
        </ul>
      {/each}
    </section>
  {/each}
</main>

<style>
  main {
    padding-bottom: 48px;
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
    margin: 24px 0 16px;
    font-size: var(--size-text);
  }
  ul {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
    gap: 32px 24px;
  }
  a {
    display: grid;
    text-decoration: none;
  }
  .drawing :global(svg) {
    display: block;
    width: 100%;
    max-width: 240px;
    height: auto;
  }
  .drawing :global(.label:not(.total)) {
    display: none;
  }
  .day {
    margin-top: 8px;
  }
  a:hover .day {
    text-decoration: underline;
    text-underline-offset: 3px;
    text-decoration-thickness: 1px;
  }
  .size {
    font-size: var(--size-list);
    color: var(--muted);
  }
  @media (max-width: 480px) {
    ul {
      grid-template-columns: 1fr 1fr;
      gap: 24px 16px;
    }
  }
</style>
