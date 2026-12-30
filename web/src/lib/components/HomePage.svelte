<!-- What the site is about in one picture, and the three ways on from it. -->
<script lang="ts">
  import { getEntries } from '#lib/draft.ts';
  import { fill, TEXTS, type Language } from '#lib/language.ts';
  import type { First } from '#lib/types.ts';
  import { getDay, getTitle } from '#lib/words.ts';
  import Comparison from './Comparison.svelte';
  import { pointAtParty } from '#lib/point.ts';
  import Flow from './Flow.svelte';

  let {
    first,
    counts,
    language,
    links
  }: {
    first: First;
    counts: { elections: number; laws: number };
    language: Language;
    links: { elections: string; try: string; laws: string };
  } = $props();

  const words = $derived(TEXTS[language]);
  const texts = $derived(words.home);
  const ways = $derived([
    {
      title: texts.elections_title,
      text: fill(texts.elections, { count: String(counts.elections) }),
      link: texts.elections_link,
      to: links.elections
    },
    { title: texts.try_title, text: texts.try, link: texts.try_link, to: links.try },
    {
      title: texts.laws_title,
      text: fill(texts.laws, { count: String(counts.laws) }),
      link: texts.laws_link,
      to: links.laws
    }
  ]);
  const votes = $derived([
    { key: first.vote.slug, name: getTitle(first.vote, language), outcome: first.outcome }
  ]);
  const laws = $derived(
    first.runs.map(({ law, short, draft }) => {
      const entries = getEntries(draft);
      return {
        key: law,
        name: short,
        note: fill(words.try.rules, { number: String(entries.length) }),
        marks: entries.map(() => 'on' as const)
      };
    })
  );
  const chambers = $derived(
    first.runs.map((run, at) => ({
      key: run.law,
      name: at ? run.short : words.try.official,
      note: '',
      isTrouble: false,
      isOld: false,
      svg: run.drawing,
      label: `${run.size} ${words.page.seats}`
    }))
  );
  const compared = $derived(
    first.runs.map((run, at) => ({
      key: run.law,
      name: chambers[at].name,
      outcome: run,
      official: at ? first.outcome : null,
      isOld: false
    }))
  );
</script>

<svelte:head>
  <title>wahlwerk | {texts.title}</title>
  <meta name="description" content={texts.lead} />
  <meta property="og:title" content={`wahlwerk: ${texts.title}`} />
  <meta property="og:description" content={texts.lead} />
</svelte:head>

<main class="frame" {@attach pointAtParty}>
  <h1>{texts.title}</h1>
  <p class="lead">{texts.lead}</p>
  <Flow {votes} {laws} {chambers} {language}>
    <Comparison chambers={compared} {language} />
  </Flow>
  <p class="caption">
    {fill(texts.picture, { day: getDay(first.vote.day, language) })}
    <a href={`${links.try}#laws/${first.vote.slug}`}>{texts.own}</a>
  </p>
  {#each ways as way (way.to)}
    <section>
      <h2>{way.title}</h2>
      <p>{way.text}</p>
      <a href={way.to}>{way.link}</a>
    </section>
  {/each}
</main>

<style>
  main {
    max-width: 1088px;
    padding-bottom: 64px;
  }
  .lead {
    max-width: 680px;
    margin: 0 0 32px;
  }
  .caption {
    margin: 16px 0 48px;
    font-size: var(--size-small);
    color: var(--muted);
  }
  section {
    display: grid;
    grid-template-columns: 220px minmax(0, 1fr) auto;
    gap: 8px 24px;
    align-items: baseline;
    border-top: 1px solid var(--line);
    padding: 16px 0;
  }
  h2,
  section p {
    margin: 0;
  }
  section a {
    line-height: 44px;
    white-space: nowrap;
  }
  @media (max-width: 820px) {
    section {
      grid-template-columns: 1fr;
      gap: 4px;
    }
  }
</style>
