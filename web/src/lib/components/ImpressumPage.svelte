<!-- Who runs the site, where its numbers come from and what it does in a browser. -->
<script lang="ts">
  import { TEXTS, type Language } from '#lib/language.ts';
  import { OPERATOR } from '#lib/operator.ts';

  let {
    sources,
    language
  }: {
    /** Everyone who published a result of the archive. */
    sources: { publisher: string; url: string }[];
    language: Language;
  } = $props();

  const texts = $derived(TEXTS[language].impressum);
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
  <section>
    <h2>{texts.responsible}</h2>
    <dl>
      {#if OPERATOR.name}
        <dt>{texts.name}</dt>
        <dd>{OPERATOR.name}</dd>
      {/if}
      {#if OPERATOR.address.length}
        <dt>{texts.address}</dt>
        <dd>
          {#each OPERATOR.address as line (line)}<span>{line}</span>{/each}
        </dd>
      {/if}
      {#if OPERATOR.email}
        <dt>{texts.contact}</dt>
        <dd><a href={`mailto:${OPERATOR.email}`}>{OPERATOR.email}</a></dd>
      {/if}
      <dt>{texts.code}</dt>
      <dd><a href="https://github.com/wahlwerk">github.com/wahlwerk</a></dd>
    </dl>
  </section>
  <section>
    <h2>{texts.about_title}</h2>
    <p>{texts.about}</p>
  </section>
  <section>
    <h2>{texts.data_title}</h2>
    <p>{texts.data}</p>
    <ul>
      {#each sources as source (source.publisher)}
        <li>
          {#if source.url}<a href={source.url}>{source.publisher}</a>{:else}{source.publisher}{/if}
        </li>
      {/each}
    </ul>
  </section>
  <section>
    <h2>{texts.privacy_title}</h2>
    <p>{texts.privacy}</p>
  </section>
  <section>
    <h2>{texts.disclaimer_title}</h2>
    <p>{texts.disclaimer}</p>
  </section>
</main>

<style>
  main {
    max-width: 808px;
    padding-bottom: 48px;
  }
  .lead,
  section p {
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
  dl {
    display: grid;
    grid-template-columns: max-content minmax(0, 1fr);
    gap: 8px 24px;
    margin: 0;
  }
  dt {
    color: var(--muted);
  }
  dd {
    margin: 0;
    overflow-wrap: anywhere;
  }
  dd span {
    display: block;
  }
  ul {
    margin: 0;
    padding-left: 20px;
  }
</style>
