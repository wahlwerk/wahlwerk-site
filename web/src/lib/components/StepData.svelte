<!-- What the engine holds after a step: its entry in the trace, and every fact with its type and its
     value as code. All facts of the law are listed from the start, so that nothing moves. -->
<script lang="ts">
  import { fill, TEXTS, type Language } from '#lib/language.ts';
  import type { FactValue, StepEntry } from '#lib/types.ts';
  import { getFact } from '#lib/words.ts';

  let {
    steps,
    at,
    unit,
    language
  }: { steps: StepEntry[]; at: number; unit: string; language: Language } = $props();

  const texts = $derived(TEXTS[language].page);
  const names = $derived([...new Set(steps.flatMap((step) => step.writes))]);
  /** Every fact with its last value up to the chosen step, and the step that set it. */
  const facts = $derived.by(() => {
    const known = new Map<string, FactValue & { step: number }>();
    for (const [place, step] of steps.slice(0, at + 1).entries()) {
      for (const [name, fact] of Object.entries(step.facts)) known.set(name, { ...fact, step: place });
    }
    return known;
  });

  // null is the entry of the step itself
  let chosen = $state<string | null>(null);
  // a fact another law does not know is not chosen any more
  const now = $derived(chosen !== null && names.includes(chosen) ? chosen : null);
  const code = $derived(now === null ? steps[at].entry : facts.get(now)?.code);

  function getValue(fact: FactValue): string {
    if (fact.entries !== null) return fill(texts.data_entries, { number: String(fact.entries) });
    return fact.code.includes('\n') ? '' : fact.code;
  }
</script>

<h2>{texts.data}</h2>
<!-- svelte-ignore a11y_no_noninteractive_tabindex -- a box that scrolls needs the keyboard -->
<div class="box" role="region" aria-label={texts.data} tabindex="0">
  <table>
    <colgroup><col /><col class="types" /><col class="values" /><col class="places" /></colgroup>
    <thead>
      <tr>
        <th scope="col">{texts.data_fact}</th>
        <th scope="col">{texts.data_type}</th>
        <th scope="col">{texts.data_value}</th>
        <th scope="col">{texts.data_step}</th>
      </tr>
    </thead>
    <tbody>
      <tr class={{ chosen: now === null }}>
        <th scope="row">
          <button aria-pressed={now === null} onclick={() => (chosen = null)}>Entry</button>
          <span>{texts.data_entry}</span>
        </th>
        <td class="type">Entry</td>
        <td></td>
        <td>{at + 1}</td>
      </tr>
      {#each names as name (name)}
        {const fact = $derived(facts.get(name))}
        <tr class={{ chosen: now === name, open: !fact }}>
          <th scope="row">
            <button aria-pressed={now === name} onclick={() => (chosen = name)}>{name}</button>
            <span>{getFact(name, unit, language)}</span>
          </th>
          <td class="type">{fact?.type ?? '–'}</td>
          <td class={{ new: fact?.step === at }}>{fact ? getValue(fact) : '–'}</td>
          <td class={{ new: fact?.step === at }}>{fact ? fact.step + 1 : '–'}</td>
        </tr>
      {/each}
    </tbody>
  </table>
</div>
<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
<pre tabindex="0" aria-live="polite"><code>{code ?? `# ${texts.data_open}`}</code></pre>
<p>{texts.data_note}</p>

<style>
  /* every column as wide in one step as in the next, whatever is known by then */
  table {
    table-layout: fixed;
  }
  .types {
    width: 26%;
  }
  .values {
    width: 15%;
  }
  .places {
    width: 12%;
  }
  h2 {
    margin: 40px 0 8px;
  }
  table :is(td, th):nth-child(n) {
    min-width: 0;
    padding-block: 6px;
    font-size: var(--size-small);
    line-height: 1.4;
    vertical-align: top;
  }
  thead th:nth-child(n) {
    white-space: nowrap;
  }
  :is(td, th):nth-child(-n + 2) {
    text-align: left;
  }
  td,
  button {
    font-family: var(--font-mono);
  }
  /* a name and what it is take two lines, so a type that needs two makes no row higher */
  .type:nth-child(n) {
    white-space: normal;
  }
  tbody th span {
    display: block;
    color: var(--muted);
  }
  th button {
    width: 100%;
    text-align: left;
    text-decoration: underline;
    text-decoration-color: var(--control);
    text-decoration-thickness: 1px;
    text-underline-offset: 3px;
  }
  .chosen > * {
    background: var(--surface);
  }
  .chosen button {
    text-decoration-color: var(--ink);
    text-decoration-thickness: 2px;
  }
  .open {
    color: var(--faint);
  }
  /* one height for every object, so that a step moves nothing */
  pre {
    height: 380px;
    overflow: auto;
    margin: 16px 0 8px;
    padding: 12px 16px;
    background: var(--surface);
    border: 1px solid var(--line);
    border-radius: 4px;
    font: var(--size-small) / 1.5 var(--font-mono);
  }
  code {
    font: inherit;
  }
  p {
    margin: 0;
    font-size: var(--size-small);
    color: var(--muted);
  }
  @media (max-width: 820px) {
    .box table {
      min-width: 640px;
    }
    th button {
      min-height: 44px;
    }
  }
</style>
