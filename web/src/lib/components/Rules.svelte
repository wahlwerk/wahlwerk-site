<!-- The rules of a law with everything that can be changed on them: a box to switch a step or a
     phase off, its numbers in the same row, and under its name what it does and where it stands. -->
<script lang="ts">
  import { cite, fill, TEXTS, type Language } from '#lib/language.ts';
  import { find, getEntries, getFitting, insert, isGiven, setValue } from '#lib/draft.ts';
  import type {
    Answer,
    Draft,
    Entry,
    Laws,
    Missing,
    Part,
    Setting,
    SettingValue
  } from '#lib/types.ts';
  import {
    getFact,
    getMethod,
    getPhase,
    getProvision,
    getRule,
    getSetting,
    getStepTitle,
    getValue
  } from '#lib/words.ts';

  let {
    draft,
    laws,
    answer,
    changed,
    winners,
    language,
    change
  }: {
    draft: Draft;
    laws: Laws;
    answer: Answer | null;
    /** The keys of the steps that differ from the law. */
    changed: ReadonlySet<string>;
    winners: 'counted' | 'given';
    language: Language;
    /** Change the law. Changes with the same tag that follow each other are one step of undo. */
    change: (tag: string, act: (draft: Draft) => void) => void;
  } = $props();

  const texts = $derived(TEXTS[language].change);
  const problems = $derived(
    new Map(answer?.problems.map((problem) => [problem.key ?? '', problem.missing]) ?? [])
  );
  // equal steps are set together, so only the first one shows its numbers
  const first = $derived.by(() => {
    const seen = new Map<string, string>();
    for (const entry of getEntries(draft)) {
      const { same } = laws.nodes[entry.id];
      if (!seen.has(same)) seen.set(same, entry.key);
    }
    return new Set(seen.values());
  });

  let opened = $state<string | null>(null);
  let invalid = $state<string | null>(null);
  let timer: ReturnType<typeof setTimeout> | undefined;

  function getName(key: string | null): string {
    const at = key === null ? null : find(draft, key);
    return at ? getStepTitle(laws.nodes[at.list[at.at].id].text, language) : '';
  }
  function getReason(missing: Missing): string {
    const what = missing.fact ? fill(texts.missing, { fact: getFact(missing.fact, language) }) : '';
    return `${what} ${fill(texts[`why_${missing.why}`], { step: getName(missing.by) })}`.trim();
  }
  /** One word for the state of a rule, in the place of its provision. */
  function getMark(its: Entry, isOff: boolean): { word: string; kind: string } | null {
    if (isGiven(laws.nodes[its.id], winners)) return { word: texts.is_given, kind: 'off' };
    if (isOff) return { word: texts.is_off, kind: 'off' };
    if (problems.has(its.key)) return { word: texts.is_blocked, kind: 'blocked' };
    if (/\+\d+$/.test(its.key)) return { word: texts.is_new, kind: 'new' };
    if (changed.has(its.key)) return { word: texts.is_changed, kind: 'new' };
    return null;
  }

  function switchStep(key: string): void {
    change('', (its) => {
      const at = find(its, key);
      if (at) at.list[at.at].off = !at.list[at.at].off;
    });
  }
  function switchPhase(phase: string): void {
    change('', (its) => {
      const steps = its.find((part) => part.phase === phase)?.steps ?? [];
      const off = steps.some((step) => !step.off);
      for (const step of steps) step.off = off;
    });
  }
  function set(key: string, name: string, value: SettingValue): void {
    invalid = null;
    change(`${key} ${name}`, (its) => setValue(its, laws.nodes, key, name, value));
  }
  function type(key: string, setting: Setting, input: HTMLInputElement): void {
    clearTimeout(timer);
    const isEmpty = input.value === '' && !input.validity.badInput;
    const number = input.valueAsNumber;
    if (isEmpty ? !setting.optional : !input.validity.valid || Number.isNaN(number)) {
      invalid = `${key} ${setting.name}`;
      return;
    }
    // wait until the number is typed
    timer = setTimeout(() => set(key, setting.name, isEmpty ? null : number), 300);
  }
  function move(key: string, by: -1 | 1): void {
    change('', (its) => {
      const at = find(its, key);
      if (!at) return;
      const [entry] = at.list.splice(at.at, 1);
      at.list.splice(at.at + by, 0, entry);
    });
  }
  function remove(key: string): void {
    change('', (its) => {
      const at = find(its, key);
      at?.list.splice(at.at, 1);
    });
  }
  function add(after: string, select: HTMLSelectElement): void {
    const id = select.value;
    select.value = '';
    change('', (its) => {
      opened = insert(its, laws, after, id) ?? opened;
    });
  }
  function getSteps(entry: Entry): ReturnType<typeof getFitting> {
    const place = find(draft, entry.key);
    const known = answer?.before[entry.key];
    if (!place || !known) return [];
    const after = entry.off || problems.has(entry.key) ? [] : laws.nodes[entry.id].writes;
    return getFitting(laws, place.phase, place.loop !== null, new Set([...known, ...after]));
  }
  $effect(() => () => clearTimeout(timer));
</script>

{#snippet field(entry: Entry, setting: Setting, isOff: boolean)}
  {const now = $derived(setting.name in entry.set ? entry.set[setting.name] : setting.value)}
  {const id = $derived(`${entry.key} ${setting.name}`)}
  {const back = $derived(
    fill(texts.reset_one, { value: getValue(setting.name, setting.value, language) })
  )}
  <div class={['setting', setting.kind]}>
    <label for={id}>{getSetting(setting.name, language)}</label>
    {#if setting.kind === 'yes'}
      <input
        {id}
        type="checkbox"
        checked={now === true}
        disabled={isOff}
        onchange={(event) => set(entry.key, setting.name, event.currentTarget.checked)}
      />
    {:else if setting.kind === 'method'}
      <select
        {id}
        value={now}
        disabled={isOff}
        onchange={(event) => set(entry.key, setting.name, event.currentTarget.value)}
      >
        {#each laws.methods as method (method)}
          <option value={method}>{getMethod(method, language)}</option>
        {/each}
      </select>
    {:else}
      <input
        {id}
        type="number"
        min={setting.name === 'seats' ? 1 : 0}
        max={setting.kind === 'share' ? 100 : 2000}
        step={setting.kind === 'share' ? 'any' : 1}
        value={now}
        disabled={isOff}
        placeholder={setting.optional ? '–' : ''}
        aria-invalid={invalid === id}
        oninput={(event) => type(entry.key, setting, event.currentTarget)}
      />
    {/if}
    <button
      class={{ restore: true, hidden: now === setting.value }}
      title={back}
      aria-label={back}
      onclick={() => set(entry.key, setting.name, setting.value)}>↺</button
    >
    {#if invalid === id}<p class="bad">{texts.invalid}</p>{/if}
  </div>
{/snippet}

{#snippet rule(entry: Entry, list: Entry[], at: number, isInside: boolean, isParentOff: boolean)}
  {const node = $derived(laws.nodes[entry.id])}
  {const name = $derived(getStepTitle(node.text, language))}
  {const isFixed = $derived(isGiven(node, winners))}
  {const isOff = $derived(entry.off || isParentOff || isFixed)}
  {const mark = $derived(getMark(entry, isOff))}
  <div class={{ rule: true, inside: isInside, off: isOff }}>
    <input
      type="checkbox"
      checked={!entry.off && !isFixed}
      disabled={isParentOff || isFixed}
      aria-label={`${entry.off ? texts.on : texts.off}: ${name}`}
      title={entry.off ? texts.on : texts.off}
      onchange={() => switchStep(entry.key)}
    />
    <button
      class="head"
      aria-expanded={opened === entry.key}
      onclick={() => (opened = opened === entry.key ? null : entry.key)}
    >
      <span class="title">{name}</span>
      {#if mark}
        <span class={['mark', mark.kind]}>{mark.word}</span>
      {:else}
        <span class="provision">{cite(node.provision ?? '', language)}</span>
      {/if}
    </button>
    {#if first.has(entry.key) && node.settings.length}
      <div class="settings">
        {#each node.settings as setting (setting.name)}
          {@render field(entry, setting, isOff)}
        {/each}
      </div>
    {/if}
    {#if opened === entry.key}
      {const fitting = $derived(getSteps(entry))}
      <div class="more">
        <p>{getRule(node.kind, language)}</p>
        <p class="law">{getProvision(node.provision, node.law, language)}</p>
        {#if !first.has(entry.key) && node.settings.length}<p>{texts.twice}</p>{/if}
        {#if !isOff}
          {#each problems.get(entry.key) ?? [] as missing (missing.fact)}
            <p class="bad">{getReason(missing)}</p>
          {/each}
        {/if}
        <div class="acts">
          <button onclick={() => move(entry.key, -1)} disabled={at === 0}>{texts.up}</button>
          <button onclick={() => move(entry.key, 1)} disabled={at === list.length - 1}
            >{texts.down}</button
          >
          {#if /\+\d+$/.test(entry.key)}
            <button onclick={() => remove(entry.key)}>{texts.remove}</button>
          {/if}
        </div>
        <select
          aria-label={texts.add}
          value=""
          disabled={!fitting.length}
          onchange={(event) => add(entry.key, event.currentTarget)}
        >
          <option value="">{fitting.length || !answer ? texts.add : texts.add_none}</option>
          {#each fitting as step (step.id)}
            <option value={step.id}>
              {getStepTitle(step.text, language)} ({getProvision(step.provision, step.law, language)})
            </option>
          {/each}
        </select>
      </div>
    {/if}
  </div>
{/snippet}

{#snippet phase(part: Part)}
  {const name = $derived(getPhase(part.phase, language))}
  {const number = $derived(part.steps.filter((its) => !its.off).length)}
  <div class={{ part: true, off: !number }} role="group" aria-label={name}>
    <label class="phase">
      <input
        type="checkbox"
        checked={number > 0}
        indeterminate={number > 0 && number < part.steps.length}
        title={fill(number ? texts.phase_off : texts.phase_on, { phase: name })}
        onchange={(event) => {
          event.currentTarget.checked = !number;
          switchPhase(part.phase);
        }}
      />
      {name}
    </label>
    {#each part.steps as entry, at (entry.key)}
      {@render rule(entry, part.steps, at, false, false)}
      {#each entry.block ?? [] as inner, inside (inner.key)}
        {@render rule(inner, entry.block ?? [], inside, true, entry.off)}
      {/each}
    {/each}
  </div>
{/snippet}

{#each draft as part (part.phase)}{@render phase(part)}{/each}
{#if problems.get('')}<p class="bad">{problems.get('')?.map(getReason).join(' ')}</p>{/if}

<style>
  .part {
    font-size: var(--size-list);
  }
  .part:not(:last-child) {
    border-bottom: 1px solid var(--line);
    margin-bottom: 8px;
    padding-bottom: 8px;
  }
  .phase {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: var(--size-small);
    font-weight: 600;
    line-height: 28px;
  }
  input[type='checkbox'] {
    width: 16px;
    height: 16px;
    margin: 0;
    accent-color: var(--ink);
    flex: none;
  }
  .rule {
    display: grid;
    grid-template-columns: 16px minmax(0, 1fr);
    column-gap: 10px;
    align-items: center;
  }
  .rule.inside {
    padding-left: 26px;
  }
  .head {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 8px;
    align-items: baseline;
    padding: 4px 0;
    line-height: 1.3;
  }
  .head .provision,
  .mark {
    font-size: var(--size-law);
    max-width: 120px;
    text-align: right;
    white-space: normal;
  }
  .head:hover .title {
    text-decoration: underline;
    text-underline-offset: 3px;
    text-decoration-thickness: 1px;
  }
  .head[aria-expanded='true'] {
    background: var(--law-soft);
    box-shadow: 0 0 0 4px var(--law-soft);
  }
  /* what is off stays in its place and steps back */
  .off > .head,
  .off > .settings,
  .part.off .phase {
    color: var(--faint);
  }
  .off > .head .title {
    text-decoration: line-through;
  }
  .off .provision,
  .mark.off {
    color: var(--faint);
  }
  .mark.new {
    font-weight: 600;
  }
  .mark.blocked,
  .bad {
    color: var(--stop);
    font-weight: 600;
  }
  .settings,
  .more {
    grid-column: 2;
  }
  .setting {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 76px 24px;
    gap: 0 6px;
    align-items: center;
    min-height: 36px;
    font-size: var(--size-small);
    line-height: 1.25;
  }
  .setting.method {
    grid-template-columns: auto minmax(0, 1fr) 24px;
    gap: 0 10px;
  }
  .setting input[type='checkbox'] {
    justify-self: end;
  }
  .setting .bad {
    grid-column: 1 / -1;
    margin: 0;
  }
  select,
  input[type='number'] {
    font: inherit;
    font-size: var(--size-list);
    color: inherit;
    background: var(--surface);
    border: 1px solid var(--control);
    border-radius: 4px;
    width: 100%;
    min-width: 0;
    height: 32px;
    padding: 0 6px;
  }
  input[type='number'] {
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  select:disabled,
  input:disabled {
    color: var(--faint);
    border-color: var(--line);
    background: none;
  }
  [aria-invalid='true'] {
    border-color: var(--stop);
  }
  .restore {
    height: 32px;
    text-align: center;
  }
  .hidden {
    visibility: hidden;
  }
  .more {
    padding: 8px 0 12px;
    font-size: var(--size-small);
  }
  .more p {
    margin: 0 0 8px;
  }
  .more .law {
    color: var(--law);
  }
  .acts {
    display: flex;
    gap: 8px;
    margin-bottom: 8px;
  }
  .acts button {
    flex: 1;
    height: 32px;
    text-align: center;
    border: 1px solid var(--control);
    border-radius: 4px;
  }
  .acts button:disabled {
    color: var(--faint);
    border-color: var(--line);
    cursor: default;
  }
  @media (max-width: 820px) {
    .head,
    .phase {
      min-height: 44px;
      align-items: center;
    }
    .setting,
    select,
    input[type='number'],
    .restore,
    .acts button {
      min-height: 44px;
    }
    input[type='checkbox'] {
      width: 20px;
      height: 20px;
    }
    .rule {
      grid-template-columns: 20px minmax(0, 1fr);
    }
  }
</style>
