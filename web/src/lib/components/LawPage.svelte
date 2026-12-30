<!-- One law: its versions side by side, rule beside rule, and the elections held under each. -->
<script lang="ts">
  import { cite, TEXTS, type Language } from '#lib/language.ts';
  import type { Family, Laws, Listed, Node } from '#lib/types.ts';
  import { getDay, getPeriod, getPhase, getRule, getSetting, getStepTitle, getValue } from '#lib/words.ts';

  let {
    slug,
    family,
    laws,
    elections,
    language,
    address,
    tryPage
  }: {
    slug: string;
    family: Family;
    laws: Laws;
    elections: (Listed & { law: string })[];
    language: Language;
    address: (slug: string) => string;
    tryPage: string;
  } = $props();

  const texts = $derived(TEXTS[language].laws);
  const title = $derived(texts.names[slug as keyof typeof texts.names]);
  let isShort = $state(false);
  const rows = $derived(isShort ? family.rows.filter((row) => row.differs) : family.rows);

  function getNode(id: string | null): Node | null {
    return id === null ? null : laws.nodes[id];
  }
  /** What a rule does, without where it stands. */
  function getLook(id: string | null): string {
    const node = getNode(id);
    return node ? JSON.stringify([node.kind, node.text, node.settings]) : '';
  }
  function getHead(steps: (string | null)[]): Node {
    return laws.nodes[steps.findLast((id) => id !== null) as string];
  }
</script>

<svelte:head>
  <title>{title} | wahlwerk</title>
  <meta name="description" content={texts.lead} />
  <meta property="og:title" content={title} />
  <meta property="og:description" content={texts.lead} />
</svelte:head>

<main class="frame">
  <h1>{title}</h1>
  <p class="lead">{texts.lead}</p>

  {#if family.versions.length > 1}
    <label class="only"><input type="checkbox" bind:checked={isShort} /> {texts.differs_only}</label>
  {/if}
  <!-- svelte-ignore a11y_no_noninteractive_tabindex -- a box that scrolls needs the keyboard -->
  <div class="box" role="region" aria-label={texts.table} tabindex="0">
    <table style:--versions={family.versions.length}>
      <thead>
        <tr>
          <th scope="col">{texts.rule}</th>
          {#each family.versions as id (id)}
            {const law = $derived(laws.laws[id])}
            {const held = $derived(elections.filter((its) => its.law === id))}
            <th scope="col">
              <b>{law.short}</b>
              <span>{getPeriod(law, language)}</span>
              <span class="links">
                <a href={law.source}>{texts.source}</a>
                <a href={law.docs}>{texts.docs}</a>
                {#if held.length}<a href={`${tryPage}#votes/${held[0].slug}/${id}`}>{texts.try}</a>{/if}
              </span>
            </th>
          {/each}
        </tr>
      </thead>
      <tbody>
        {#each rows as row, at (row.steps.join())}
          {const head = $derived(getHead(row.steps))}
          {#if row.phase !== rows[at - 1]?.phase}
            <tr class="phase"><th colspan={family.versions.length + 1} scope="rowgroup">{getPhase(row.phase, language)}</th></tr>
          {/if}
          <tr>
            <th scope="row" class={{ inside: row.inside }}>
              {getStepTitle(head.text, language)}
              <span>{getRule(head.kind, language)}</span>
            </th>
            {#each row.steps as id, place (place)}
              {const node = $derived(getNode(id))}
              <td class={{ new: place > 0 && getLook(id) !== getLook(row.steps[place - 1]) }}>
                {#if node}
                  <span class="provision">{cite(node.provision ?? '', language)}</span>
                  {#each node.settings.filter((its) => its.value !== null) as setting (setting.name)}
                    <span>{getSetting(setting.name, language)}: {getValue(setting.name, setting.value, language)}</span>
                  {/each}
                {:else}
                  <span class="absent">{texts.absent}</span>
                {/if}
              </td>
            {/each}
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
  {#if family.versions.length > 1}<p class="caption">{texts.caption}</p>{/if}

  <h2>{texts.held}</h2>
  <ul>
    {#each elections as its (its.slug)}
      <li>
        <a href={address(its.slug)}>{getDay(its.day, language)}</a>
        <span>{its.size} {TEXTS[language].page.seats}</span>
        <span>{laws.laws[its.law].short}</span>
      </li>
    {/each}
  </ul>
</main>

<style>
  main {
    padding-bottom: 48px;
  }
  .lead {
    max-width: 680px;
  }
  .only {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    min-height: 44px;
    font-size: var(--size-list);
  }
  .only input {
    width: 16px;
    height: 16px;
    accent-color: var(--ink);
  }
  .box {
    overflow-x: auto;
    border-top: 1px solid var(--line);
  }
  table {
    border-collapse: collapse;
    width: 100%;
    min-width: calc(240px + var(--versions) * 184px);
    table-layout: fixed;
    font-size: var(--size-small);
    line-height: 1.4;
  }
  th,
  td {
    text-align: left;
    vertical-align: top;
    font-weight: 400;
    padding: 8px 16px 8px 8px;
  }
  tr > :first-child {
    width: 240px;
    padding-left: 0;
    background: var(--paper);
  }
  tbody tr:not(:last-child) {
    border-bottom: 1px solid var(--line);
  }
  th span,
  td span,
  th b {
    display: block;
  }
  b,
  .phase th {
    font-weight: 600;
    font-size: var(--size-list);
  }
  .phase th {
    padding-top: 20px;
  }
  thead span,
  tbody th span {
    color: var(--muted);
  }
  tbody th {
    font-size: var(--size-list);
  }
  tbody th span {
    font-size: var(--size-small);
  }
  .links a {
    display: block;
    line-height: 26px;
    color: var(--ink);
  }
  .inside {
    padding-left: 24px !important;
  }
  .provision {
    color: var(--law);
    font-size: var(--size-law);
  }
  .new {
    background: var(--law-soft);
  }
  .absent {
    color: var(--faint);
  }
  .caption {
    font-size: var(--size-small);
    color: var(--muted);
  }
  h2 {
    font-size: var(--size-section);
    margin-top: 32px;
  }
  ul {
    list-style: none;
    margin: 0;
    padding: 0;
    max-width: 680px;
  }
  li {
    display: grid;
    grid-template-columns: 1fr 100px 200px;
    gap: 16px;
    padding: 6px 0;
    font-variant-numeric: tabular-nums;
  }
  li:not(:last-child) {
    border-bottom: 1px solid var(--line);
  }
  /* the rule stays in sight while the versions scroll by */
  @media (min-width: 821px) {
    tr > :first-child:not([colspan]) {
      position: sticky;
      left: 0;
    }
  }
  @media (max-width: 820px) {
    li {
      grid-template-columns: 1fr auto;
      gap: 0 16px;
    }
    .links a,
    li a {
      line-height: 44px;
    }
    table {
      min-width: calc(180px + var(--versions) * 184px);
    }
    tr > :first-child {
      width: 180px;
    }
  }
</style>
