<!-- The rules of a law with everything that can be changed on them. A click on a step or a phase
     switches it off or on, the six dots beside it move it up and down, its numbers stand under it,
     and the arrow at its end opens what it does and where it stands. -->
<script lang="ts">
  import { tick } from 'svelte';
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
    unit,
    language,
    change
  }: {
    draft: Draft;
    laws: Laws;
    answer: Answer | null;
    /** The keys of the steps that differ from the law. */
    changed: ReadonlySet<string>;
    winners: 'counted' | 'given';
    /** The kind of unit in which one person each is elected. */
    unit: string;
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
    const what = missing.fact ? fill(texts.missing, { fact: getFact(missing.fact, unit, language) }) : '';
    return `${what} ${fill(texts[`why_${missing.why}`], { step: getName(missing.by) })}`.trim();
  }
  /** One word for the state of a rule, in the place of its provision. */
  function getMark(its: Entry, isOff: boolean): { word: string; kind: string } | null {
    if (isGiven(laws.nodes[its.id], winners)) return { word: texts.is_given, kind: 'off' };
    if (isOff) return null; // grey and crossed out says it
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
  function move(key: string, to: number): void {
    change('', (its) => {
      const at = find(its, key);
      if (!at) return;
      const [entry] = at.list.splice(at.at, 1);
      at.list.splice(to, 0, entry);
    });
  }

  // ------------------------------------------------------------------
  // Moving a step with the pointer or the arrow keys, inside its phase or loop
  // ------------------------------------------------------------------
  /** The step in the hand: where it was, where it would go, and how far it is from its place. */
  let held = $state<{ key: string; at: number; to: number; by: number; room: number } | null>(null);
  /** The steps of the same list with the middle of each, as they stood when it was taken. */
  let around: { key: string; top: number; height: number }[] = [];
  let grabbed = 0;

  function getBoxes(grip: HTMLElement): HTMLElement[] {
    const own = grip.closest('.step');
    return [...(own?.parentElement?.children ?? [])].filter(
      (its): its is HTMLElement => its instanceof HTMLElement && its.classList.contains('step')
    );
  }
  function grab(event: PointerEvent, key: string): void {
    if (event.button !== 0) return;
    const grip = event.currentTarget as HTMLElement;
    const boxes = getBoxes(grip);
    around = boxes.map((its) => {
      const { top, height } = its.getBoundingClientRect();
      return { key: its.dataset.key ?? '', top, height };
    });
    const at = around.findIndex((its) => its.key === key);
    if (at < 0) return;
    grip.setPointerCapture(event.pointerId);
    grabbed = event.clientY;
    held = { key, at, to: at, by: 0, room: around[at].height };
  }
  function drag(event: PointerEvent): void {
    if (!held) return;
    const { at } = held;
    const [first, last] = [around[0], around[around.length - 1]];
    const own = around[at];
    // it stays inside its phase
    const least = first.top - own.top;
    const most = last.top + last.height - own.top - own.height;
    held.by = Math.max(least, Math.min(most, event.clientY - grabbed));
    const [top, bottom] = [own.top + held.by, own.top + held.by + own.height];
    // it goes past another step once it covers the middle of it
    held.to = around.filter((its, place) => {
      const middle = its.top + its.height / 2;
      return place < at ? middle < top : place > at && middle < bottom;
    }).length;
  }
  function drop(): void {
    if (held && held.to !== held.at) move(held.key, held.to);
    held = null;
  }
  /** How far a step stands from its place while another one is moved past it. */
  function getShift(key: string): number {
    if (!held) return 0;
    if (key === held.key) return held.by;
    const place = around.findIndex((its) => its.key === key);
    if (place < 0) return 0;
    if (place > held.at && place <= held.to) return -held.room;
    return place < held.at && place >= held.to ? held.room : 0;
  }
  async function press(event: KeyboardEvent, key: string, at: number, number: number): Promise<void> {
    if (event.key === 'Escape' && held) {
      held = null;
      return;
    }
    const by = { ArrowUp: -1, ArrowDown: 1 }[event.key];
    if (!by) return;
    event.preventDefault();
    if (at + by < 0 || at + by >= number) return;
    const grip = event.currentTarget as HTMLElement;
    move(key, at + by);
    await tick();
    grip.focus();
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
      <button
        {id}
        class="toggle"
        aria-pressed={now === true}
        disabled={isOff}
        onclick={() => set(entry.key, setting.name, now !== true)}
        >{now === true ? texts.yes : texts.no}</button
      >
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

{#snippet rule(entry: Entry, list: Entry[], at: number, isParentOff: boolean)}
  {const node = $derived(laws.nodes[entry.id])}
  {const name = $derived(getStepTitle(node.text, language))}
  {const isFixed = $derived(isGiven(node, winners))}
  {const isOff = $derived(entry.off || isParentOff || isFixed)}
  {const mark = $derived(getMark(entry, isOff))}
  <div class={{ rule: true, off: isOff }}>
    <button
      class="grip"
      aria-label={fill(texts.move, { step: name })}
      title={fill(texts.move, { step: name })}
      disabled={list.length < 2}
      onpointerdown={(event) => grab(event, entry.key)}
      onpointermove={drag}
      onpointerup={drop}
      onpointercancel={() => (held = null)}
      onkeydown={(event) => press(event, entry.key, at, list.length)}
    >
      <svg viewBox="0 0 10 16" width="10" height="16" aria-hidden="true">
        {#each [3, 8, 13] as y (y)}<circle cx="2.5" cy={y} r="1.4" /><circle cx="7.5" cy={y} r="1.4" />{/each}
      </svg>
    </button>
    <button
      class="head"
      aria-pressed={!isOff}
      disabled={isParentOff || isFixed}
      title={entry.off ? texts.on : texts.off}
      onclick={() => switchStep(entry.key)}
    >
      <span class="title">{name}</span>
      <!-- both lie in one place, so that a word for its state moves nothing -->
      <span class="end">
        <span class={{ provision: true, unseen: mark }}>{cite(node.provision ?? '', language)}</span>
        {#if mark}<span class={['mark', mark.kind]}>{mark.word}</span>{/if}
      </span>
    </button>
    <button
      class="open"
      aria-label={fill(texts.about, { step: name })}
      title={fill(texts.about, { step: name })}
      aria-expanded={opened === entry.key}
      onclick={() => (opened = opened === entry.key ? null : entry.key)}
    >
      <svg viewBox="0 0 12 12" width="12" height="12" aria-hidden="true"><path d="M2.5 4.5 6 8l3.5-3.5" /></svg>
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
        {#if /\+\d+$/.test(entry.key)}
          <button class="remove" onclick={() => remove(entry.key)}>{texts.remove}</button>
        {/if}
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

{#snippet step(entry: Entry, list: Entry[], at: number, isParentOff: boolean)}
  {const shift = $derived(getShift(entry.key))}
  <div
    class={{ step: true, held: held?.key === entry.key, moving: held }}
    data-key={entry.key}
    style:transform={shift ? `translateY(${shift}px)` : undefined}
  >
    {@render rule(entry, list, at, isParentOff)}
    {#if entry.block}
      <div class="block">
        {#each entry.block as inner, inside (inner.key)}
          {@render step(inner, entry.block, inside, entry.off)}
        {/each}
      </div>
    {/if}
  </div>
{/snippet}

{#snippet phase(part: Part)}
  {const name = $derived(getPhase(part.phase, language))}
  {const number = $derived(part.steps.filter((its) => !its.off).length)}
  <div class={{ part: true, off: !number }} role="group" aria-label={name}>
    <button
      class="phase"
      aria-pressed={number > 0}
      title={fill(number ? texts.phase_off : texts.phase_on, { phase: name })}
      onclick={() => switchPhase(part.phase)}>{name}</button
    >
    <div>
      {#each part.steps as entry, at (entry.key)}
        {@render step(entry, part.steps, at, false)}
      {/each}
    </div>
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
    display: block;
    width: 100%;
    padding-left: 22px;
    font-size: var(--size-small);
    font-weight: 600;
    line-height: 28px;
    border-radius: 4px;
  }
  .step {
    position: relative;
  }
  /* the others make room while one is moved, and only then */
  .moving:not(.held) {
    transition: transform 0.2s;
  }
  .held {
    z-index: 1;
    background: var(--surface);
    box-shadow: 0 2px 10px rgb(0 0 0 / 0.25);
    border-radius: 4px;
  }
  .block {
    padding-left: 22px;
  }
  .rule {
    display: grid;
    grid-template-columns: 22px minmax(0, 1fr) 28px;
    align-items: center;
    border-radius: 4px;
  }
  /* an outline takes no room, so nothing moves under the pointer */
  .rule:hover,
  .phase:hover,
  .rule:has(:focus-visible) {
    outline: 1px solid var(--control);
    outline-offset: -1px;
  }
  .grip,
  .open {
    display: grid;
    place-items: center;
    align-self: stretch;
    color: var(--muted);
  }
  .grip {
    cursor: grab;
    touch-action: none;
    opacity: 0;
  }
  .grip:focus-visible {
    outline-offset: -3px;
  }
  .held .grip {
    cursor: grabbing;
  }
  .rule:hover .grip,
  .grip:focus-visible,
  .held > .rule .grip {
    opacity: 1;
  }
  .grip:disabled {
    visibility: hidden;
  }
  .grip circle {
    fill: currentColor;
  }
  .open path {
    fill: none;
    stroke: currentColor;
    stroke-width: 1.5px;
  }
  .open[aria-expanded='true'] svg {
    transform: rotate(180deg);
  }
  .head {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 8px;
    align-items: baseline;
    padding: 5px 0;
    line-height: 1.3;
  }
  .head:disabled {
    cursor: default;
  }
  .end {
    display: grid;
    min-width: 76px;
    max-width: 120px;
  }
  .end > * {
    grid-area: 1 / 1;
    font-size: var(--size-law);
    text-align: right;
    white-space: normal;
  }
  .unseen {
    visibility: hidden;
  }
  /* what is off stays in its place and steps back */
  .off > .head,
  .off > .settings,
  .part.off .phase {
    color: var(--faint);
  }
  .off > .head .title,
  .part.off .phase {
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
    grid-column: 2 / -1;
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
  .toggle {
    height: 32px;
    text-align: center;
    border: 1px solid var(--control);
    border-radius: 4px;
  }
  .toggle[aria-pressed='true'] {
    background: var(--ink);
    color: var(--paper);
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
  .toggle:disabled,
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
  .remove {
    height: 32px;
    padding: 0 12px;
    margin-bottom: 8px;
    border: 1px solid var(--control);
    border-radius: 4px;
  }
  /* a finger cannot hover */
  @media (hover: none) {
    .grip {
      opacity: 1;
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .moving:not(.held) {
      transition: none;
    }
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
    .toggle,
    .remove {
      min-height: 44px;
    }
    .rule {
      grid-template-columns: 36px minmax(0, 1fr) 44px;
    }
  }
</style>
