<!-- One view in which a law can be changed and run again: its rules left, the chamber as it was and
     as it would be in the middle, and right the chosen rule with its settings. The engine itself
     runs in the browser; nothing on this page works out a seat. -->
<script lang="ts">
  import { onMount, tick } from 'svelte';
  import { cite, fill, TEXTS, type Language } from '#lib/language.ts';
  import {
    copy,
    find,
    getBase,
    getChanges,
    getEntries,
    getFitting,
    insert,
    read,
    setValue,
    write,
    type Change
  } from '#lib/draft.ts';
  import { getEngine } from '#lib/engine.ts';
  import type {
    Answer,
    Draft,
    Election,
    Entry,
    Laws,
    Missing,
    Part,
    Party,
    Result,
    Setting,
    SettingValue,
    Vote
  } from '#lib/types.ts';
  import {
    getDay,
    getFact,
    getMethod,
    getPhase,
    getProvision,
    getRule,
    getSetting,
    getStepText,
    getStepTitle,
    getTitle,
    getValue
  } from '#lib/words.ts';
  import Seats from './Seats.svelte';
  import './screen.css';

  let {
    election,
    laws,
    offered,
    votes,
    language,
    folder,
    back,
    open
  }: {
    election: Election;
    laws: Laws;
    offered: string[];
    votes: Vote[];
    language: Language;
    /** The folder of the host the site stands in. */
    folder: string;
    /** The address of the election step by step. */
    back: string;
    /** Go to another election and take the law along. */
    open: (slug: string, law: string) => void;
  } = $props();

  const texts = $derived(TEXTS[language].change);
  const words = $derived(TEXTS[language]);
  const title = $derived(`${texts.title}: ${getTitle(election, language)}`);

  // svelte-ignore state_referenced_locally -- another election makes a new page
  let law = $state(election.law.id);
  // svelte-ignore state_referenced_locally
  let draft = $state<Draft>(getBase(laws, election.law.id, election.winners));
  /** What stood there before each change, for the way back. */
  let past = $state<string[]>([]);
  let lastTag = '';
  // svelte-ignore state_referenced_locally
  let chosen = $state(getFirst(draft));
  let view = $state<'compare' | 'steps'>('compare');

  // svelte-ignore state_referenced_locally
  let result = $state.raw<Result>(election);
  let answer = $state.raw<Answer | null>(null);
  let work = $state<'loading' | 'running' | 'done' | 'failed'>('loading');
  let isLinkBad = $state(false);
  let invalid = $state<string | null>(null);
  let timer: ReturnType<typeof setTimeout> | undefined;

  const base = $derived(getBase(laws, law, election.winners));
  const changes = $derived(getChanges(base, draft, laws.nodes));
  const isAsItWas = $derived(!changes.length && law === election.law.id);
  const changed = $derived(new Set(changes.map((change) => change.key)));
  const problems = $derived(
    new Map(answer?.problems.map((problem) => [problem.key ?? '', problem.missing]) ?? [])
  );
  const isOld = $derived(work !== 'done' || answer?.result == null);

  const place = $derived(find(draft, chosen) ?? find(draft, getFirst(draft))!);
  const entry = $derived(place.list[place.at]);
  const node = $derived(laws.nodes[entry.id]);
  const isTwice = $derived(
    getEntries(draft).filter((other) => laws.nodes[other.id].same === node.same).length > 1
  );
  const fitting = $derived.by(() => {
    const known = answer?.before[entry.key];
    if (!known) return [];
    const after = entry.off || problems.has(entry.key) ? [] : node.writes;
    return getFitting(laws, place.phase, place.loop !== null, new Set([...known, ...after]));
  });

  /** The parties of both chambers, the largest first. */
  const parties = $derived.by(() => {
    const all = new Map<string, { party: Party; before: number; after: number }>();
    for (const party of election.parties) all.set(party.id, { party, before: party.seats, after: 0 });
    for (const party of result.parties) {
      const row = all.get(party.id);
      if (row) row.after = party.seats;
      else all.set(party.id, { party, before: 0, after: party.seats });
    }
    return [...all.values()].sort((a, b) => b.after - a.after || b.before - a.before);
  });
  const tenth = $derived(
    new Intl.NumberFormat(language, { minimumFractionDigits: 1, maximumFractionDigits: 1 })
  );

  function getFirst(steps: Draft): string {
    const entries = getEntries(steps);
    const threshold = entries.find((its) => laws.nodes[its.id].kind.startsWith('ApplyThreshold'));
    return (threshold ?? entries[0]).key;
  }
  function getShare(party: string): string {
    const row = (from: Result) => from.steps.at(-1)?.rows[party]?.share;
    const share = row(result) ?? row(election);
    return share === undefined ? '–' : tenth.format(share);
  }
  function getDifference(before: number, after: number): string {
    return after > before ? `+${after - before}` : after < before ? `−${before - after}` : '0';
  }
  function getName(key: string | null): string {
    const at = key === null ? null : find(draft, key);
    return at ? getStepTitle(laws.nodes[at.list[at.at].id].text, language) : '';
  }
  function getReason(missing: Missing): string {
    const what = missing.fact
      ? fill(texts.missing, { fact: getFact(missing.fact, language) })
      : '';
    return `${what} ${fill(texts[`why_${missing.why}`], { step: getName(missing.by) })}`.trim();
  }
  function getWords(change: Change): string {
    const step = getName(change.key);
    if (change.kind !== 'set') return fill(texts[`did_${change.kind}`], { step });
    return fill(texts.did_set, {
      step,
      setting: getSetting(change.name, language),
      value: getValue(change.name, change.value, language),
      before: getValue(change.name, change.before, language)
    });
  }
  /** One word for the state of a rule, in the place of its provision. */
  function getMark(its: Entry, isOff: boolean): { word: string; kind: string } | null {
    if (isOff) return { word: texts.is_off, kind: 'off' };
    if (problems.has(its.key)) return { word: texts.is_blocked, kind: 'blocked' };
    if (/\+\d+$/.test(its.key)) return { word: texts.is_new, kind: 'new' };
    if (changed.has(its.key)) return { word: texts.is_changed, kind: 'new' };
    return null;
  }

  // ------------------------------------------------------------------
  // Changing and running
  // ------------------------------------------------------------------
  /** Change the law, keep what stood there, and run it. Typing in one field is one change. */
  function change(tag: string, act: () => void): void {
    if (!tag || tag !== lastTag) past.push(JSON.stringify({ law, draft }));
    lastTag = tag;
    act();
    run();
  }
  function undo(): void {
    const old = past.pop();
    if (!old) return;
    lastTag = '';
    invalid = null;
    ({ law, draft } = JSON.parse(old) as { law: string; draft: Draft });
    if (!find(draft, chosen)) chosen = getFirst(draft);
    run();
  }
  function start(from: string): void {
    invalid = null;
    change('', () => {
      law = from;
      draft = getBase(laws, from, election.winners);
      if (!find(draft, chosen)) chosen = getFirst(draft);
    });
  }
  async function run(): Promise<void> {
    const address = isAsItWas ? location.pathname : `#${write(law, draft)}`;
    history.replaceState(history.state, '', address);
    const engine = getEngine(folder);
    work = engine.isReady ? 'running' : 'loading';
    try {
      const reply = await engine.ask(election.slug, $state.snapshot(draft) as Draft);
      if (!reply) return; // a newer change is on its way
      answer = reply;
      if (reply.result) result = reply.result;
      work = 'done';
    } catch {
      work = 'failed';
    }
  }

  function type(setting: Setting, input: HTMLInputElement): void {
    clearTimeout(timer);
    const isEmpty = input.value === '' && !input.validity.badInput;
    const number = input.valueAsNumber;
    if (isEmpty ? !setting.optional : !input.validity.valid || Number.isNaN(number)) {
      invalid = setting.name;
      return;
    }
    invalid = null;
    const { key } = entry;
    // wait until the number is typed
    timer = setTimeout(() => set(key, setting.name, isEmpty ? null : number), 300);
  }
  function set(key: string, name: string, value: SettingValue): void {
    change(`${key} ${name}`, () => setValue(draft, laws.nodes, key, name, value));
  }
  function getNow(setting: Setting): SettingValue {
    return setting.name in entry.set ? entry.set[setting.name] : setting.value;
  }
  let rules: HTMLElement;
  let chosenTitle: HTMLElement;
  function choose(key: string): void {
    chosen = key;
    invalid = null;
    lastTag = '';
  }
  /** On a phone the settings lie above the rules and out of sight: go there. */
  async function openRule(key: string): Promise<void> {
    choose(key);
    if (getComputedStyle(rules).display !== 'contents') return;
    await tick();
    chosenTitle.scrollIntoView();
  }
  /** Keep a rule under the finger that switched it, whatever changes its height above it. */
  async function hold(event: Event): Promise<void> {
    const box = event.target as HTMLElement;
    const top = box.getBoundingClientRect().top;
    await tick();
    if (box.isConnected) scrollBy({ top: box.getBoundingClientRect().top - top, behavior: 'instant' });
  }
  function switchStep(key: string): void {
    change('', () => {
      const at = find(draft, key);
      if (at) at.list[at.at].off = !at.list[at.at].off;
    });
    chosen = key;
  }
  function switchPhase(part: Part): void {
    const off = part.steps.some((its) => !its.off);
    change('', () => {
      for (const its of part.steps) its.off = off;
    });
  }
  function move(by: -1 | 1): void {
    change('', () => {
      const at = find(draft, entry.key);
      if (!at) return;
      const [its] = at.list.splice(at.at, 1);
      at.list.splice(at.at + by, 0, its);
    });
  }
  function remove(): void {
    change('', () => {
      const at = find(draft, entry.key);
      if (!at) return;
      at.list.splice(at.at, 1);
      chosen = (at.list[at.at - 1] ?? at.list[0]).key;
    });
  }
  function add(select: HTMLSelectElement): void {
    const id = select.value;
    select.value = '';
    change('', () => {
      const key = insert(draft, laws, entry.key, id);
      if (key) chosen = key;
    });
  }

  onMount(() => {
    const text = location.hash.slice(1);
    if (text) {
      const found = read(text, laws);
      if (found && offered.includes(found.law)) {
        ({ law, draft } = { law: found.law, draft: copy(found.draft) });
        chosen = changes[0]?.key ?? getFirst(draft);
      } else {
        isLinkBad = true;
      }
    }
    run();
    return () => clearTimeout(timer);
  });
</script>

<svelte:head>
  <title>{title} | wahlwerk</title>
  <meta name="description" content={texts.lead} />
  <meta property="og:title" content={title} />
  <meta property="og:description" content={texts.lead} />
</svelte:head>

{#snippet rule(its: Entry, isInside: boolean, isParentOff: boolean)}
  {const own = $derived(laws.nodes[its.id])}
  {const name = $derived(getStepTitle(own.text, language))}
  {const mark = $derived(getMark(its, its.off || isParentOff))}
  <div class={{ rule: true, inside: isInside, off: its.off || isParentOff }}>
    <input
      type="checkbox"
      checked={!its.off}
      disabled={isParentOff}
      aria-label={`${its.off ? texts.on : texts.off}: ${name}`}
      title={its.off ? texts.on : texts.off}
      onchange={() => switchStep(its.key)}
    />
    <button onclick={() => openRule(its.key)} aria-current={its.key === entry.key || undefined}>
      <span class="title">{name}</span>
      {#if mark}
        <span class={['mark', mark.kind]}>{mark.word}</span>
      {:else}
        <span class="provision">{cite(own.provision ?? '', language)}</span>
      {/if}
    </button>
  </div>
{/snippet}

<main class="screen">
  <section class="list" bind:this={rules} onchangecapture={hold}>
    <h1>{texts.title}</h1>
    <p class="lead">{texts.lead}</p>
    <div class="pick">
      <label for="election">{texts.election}</label>
      <select
        id="election"
        value={election.slug}
        onchange={(event) =>
          open(event.currentTarget.value, isAsItWas ? '' : write(law, draft))}
      >
        {#each votes as vote (vote.slug)}
          <option value={vote.slug}>
            {words.lands[vote.land as keyof typeof words.lands]}, {getDay(vote.day, language)}
          </option>
        {/each}
      </select>
      <label for="law">{texts.law}</label>
      <select id="law" value={law} onchange={(event) => start(event.currentTarget.value)}>
        {#each offered as id (id)}
          <option value={id}>
            {laws.laws[id].short}{id === election.law.id ? ` (${texts.in_force})` : ''}
          </option>
        {/each}
      </select>
    </div>
    <h2>{texts.rules}</h2>
    {#each draft as part (part.phase)}
      {const name = $derived(getPhase(part.phase, language))}
      {const number = $derived(part.steps.filter((its) => !its.off).length)}
      <div class="part" role="group" aria-label={name}>
        <label class="phase">
          <input
            type="checkbox"
            checked={number > 0}
            indeterminate={number > 0 && number < part.steps.length}
            title={fill(number ? texts.phase_off : texts.phase_on, { phase: name })}
            onchange={(event) => {
              switchPhase(part);
              event.currentTarget.checked = part.steps.some((its) => !its.off);
            }}
          />
          {name}
        </label>
        {#each part.steps as its (its.key)}
          {@render rule(its, false, false)}
          {#each its.block ?? [] as inner (inner.key)}
            {@render rule(inner, true, its.off)}
          {/each}
        {/each}
      </div>
    {/each}
  </section>

  <section class="state">
    <div class="top">
      <div class="status" role="status">
        {#if work === 'failed'}
          <p class="bad">{texts.failed}</p>
          <button class="link" onclick={() => run()}>{texts.again}</button>
        {:else if work === 'loading'}
          <p>{texts.loading}</p>
        {:else if work === 'running'}
          <p>{texts.running}</p>
        {:else if answer?.problems.length}
          <p class="bad">{texts.broken}</p>
          {#if problems.get('')}<p>{problems.get('')?.map(getReason).join(' ')}</p>{/if}
        {:else if answer?.error}
          <p class="bad">{texts.stopped}</p>
          <p>
            {answer.error.kind === 'stopped'
              ? fill(texts.message, { message: answer.error.message })
              : texts[answer.error.kind]}
          </p>
        {:else}
          <p>{texts.done}</p>
        {/if}
        {#if isLinkBad}<p>{texts.bad_link}</p>{/if}
      </div>
      <div class="views" role="group" aria-label={texts.views}>
        <button onclick={() => (view = 'compare')} aria-pressed={view === 'compare'}>
          {texts.compare}
        </button>
        <button onclick={() => (view = 'steps')} aria-pressed={view === 'steps'}>
          {texts.steps}
        </button>
      </div>
    </div>

    {#if view === 'compare'}
      <div class="compare">
        <div class="two">
          <figure>
            <figcaption>{texts.before} <span>{election.law.short}</span></figcaption>
            <p class="size"><output>{election.size}</output> {words.page.seats}</p>
            <!-- eslint-disable-next-line svelte/no-at-html-tags -- drawn by the engine -->
            <div class="drawing">{@html election.drawings.formed}</div>
          </figure>
          <figure class={{ old: isOld && !isAsItWas }}>
            <figcaption>
              {isAsItWas ? texts.same : changes.length ? texts.after : texts.other}
              <span>{laws.laws[law].short}</span>
            </figcaption>
            <p class="size"><output>{result.size}</output> {words.page.seats}</p>
            <!-- eslint-disable-next-line svelte/no-at-html-tags -- drawn by the engine -->
            <div class="drawing">{@html result.drawings.formed}</div>
          </figure>
        </div>
        <div class={{ box: true, old: isOld && !isAsItWas }}>
          <table>
            <caption>
              {isAsItWas
                ? texts.caption_same
                : changes.length
                  ? texts.caption
                  : texts.caption_other}
            </caption>
            <thead>
              <tr>
                <th scope="col">{words.columns.party}</th>
                <th scope="col">{words.columns.share}</th>
                <th scope="col">{texts.seats_before}</th>
                <th scope="col">{texts.seats_after}</th>
                <th scope="col">{texts.difference}</th>
              </tr>
            </thead>
            <tbody>
              {#each parties as { party, before, after } (party.id)}
                <tr>
                  <th scope="row">
                    <span
                      class="dot"
                      style={`background:light-dark(${party.colors[0]},${party.colors[1]})`}
                    ></span>{party.name}
                  </th>
                  <td>{getShare(party.id)}</td>
                  <td>{before}</td>
                  <td>{after}</td>
                  <td class={{ new: before !== after }}>{getDifference(before, after)}</td>
                </tr>
              {/each}
              {#if result.independent || election.independent}
                <tr>
                  <th scope="row"><span class="dot"></span>{words.page.independent}</th>
                  <td>–</td>
                  <td>{election.independent}</td>
                  <td>{result.independent}</td>
                  <td class={{ new: election.independent !== result.independent }}>
                    {getDifference(election.independent, result.independent)}
                  </td>
                </tr>
              {/if}
              <tr>
                <th scope="row">{texts.all}</th>
                <td></td>
                <td>{election.size}</td>
                <td>{result.size}</td>
                <td class={{ new: election.size !== result.size }}>
                  {getDifference(election.size, result.size)}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    {:else}
      <ol class={{ happened: true, old: isOld && !isAsItWas }}>
        {#each result.steps as step, at (at)}
          {const before = $derived(result.steps[at - 1])}
          <li>
            {#if step.phase !== before?.phase}
              <h2>{getPhase(step.phase, language)}</h2>
            {/if}
            {#if step.round !== null && step.round !== before?.round}
              <p class="round">{words.page.round} {step.round}</p>
            {/if}
            <p>
              <b>{at + 1}. {getStepTitle(step.text, language)}.</b>
              <!-- eslint-disable-next-line svelte/no-at-html-tags -- our own texts -->
              {@html getStepText(step, language)}
              <span class="cited">{cite(step.provision ?? '', language)}</span>
            </p>
          </li>
        {/each}
      </ol>
      <Seats {result} {language} />
    {/if}
  </section>

  <aside>
    <div class="move">
      <button onclick={undo} disabled={!past.length}>{texts.back}</button>
      <button onclick={() => start(law)} disabled={!changes.length}>{texts.reset}</button>
    </div>
    <h2 bind:this={chosenTitle}>{getStepTitle(node.text, language)}</h2>
    <p class="law">{getProvision(node.provision, node.law, language)}</p>
    <p>{getRule(node.kind, language)}</p>
    {#each node.settings as setting (setting.name)}
      {const now = $derived(getNow(setting))}
      {const id = $derived(`setting-${setting.name}`)}
      <div class="setting">
        {#if setting.kind === 'yes'}
          <label class="check">
            <input
              type="checkbox"
              checked={now === true}
              onchange={(event) => set(entry.key, setting.name, event.currentTarget.checked)}
            />
            {getSetting(setting.name, language)}
          </label>
        {:else}
          <label for={id}>{getSetting(setting.name, language)}</label>
          {#if setting.kind === 'method'}
            <select
              {id}
              value={now}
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
              placeholder={setting.optional ? texts.empty_none : ''}
              aria-invalid={invalid === setting.name}
              oninput={(event) => type(setting, event.currentTarget)}
            />
          {/if}
        {/if}
        <button
          class={{ restore: true, hidden: now === setting.value }}
          title={fill(texts.reset_one, { value: getValue(setting.name, setting.value, language) })}
          aria-label={fill(texts.reset_one, {
            value: getValue(setting.name, setting.value, language)
          })}
          onclick={() => set(entry.key, setting.name, setting.value)}>↺</button
        >
        {#if invalid === setting.name}<p class="bad">{texts.invalid}</p>{/if}
      </div>
    {:else}
      <p class="quiet">{texts.no_settings}</p>
    {/each}
    {#if isTwice && node.settings.length}<p class="quiet">{texts.twice}</p>{/if}

    <div class="acts">
      <button onclick={() => move(-1)} disabled={place.at === 0}>{texts.up}</button>
      <button onclick={() => move(1)} disabled={place.at === place.list.length - 1}>
        {texts.down}
      </button>
      {#if /\+\d+$/.test(entry.key)}
        <button onclick={remove}>{texts.remove}</button>
      {:else}
        <button onclick={() => switchStep(entry.key)}>{entry.off ? texts.on : texts.off}</button>
      {/if}
    </div>
    <label class="label" for="add">{texts.add}</label>
    <select
      id="add"
      value=""
      disabled={!fitting.length}
      onchange={(event) => add(event.currentTarget)}
    >
      <option value="">{fitting.length || !answer ? texts.add_choose : texts.add_none}</option>
      {#each fitting as step (step.id)}
        <option value={step.id}>
          {getStepTitle(step.text, language)} ({getProvision(step.provision, step.law, language)})
        </option>
      {/each}
    </select>
    {#if !entry.off && problems.get(entry.key)}
      <div class="problem">
        {#each problems.get(entry.key) ?? [] as missing (missing.fact)}
          <p>{getReason(missing)}</p>
        {/each}
      </div>
    {/if}

    <div class="changes">
      <h2>{texts.changes}</h2>
      {#if changes.length}
        <ul>
          {#each changes as change, at (at)}
            <li><button class="link" onclick={() => choose(change.key)}>{getWords(change)}</button></li>
          {/each}
        </ul>
        <p class="quiet">{texts.address}</p>
      {:else}
        <p class="quiet">{texts.no_changes}</p>
      {/if}
      <p><a href={back}>{texts.to_election}</a></p>
    </div>
  </aside>
</main>

<style>
  main.screen {
    grid-template-columns: 372px minmax(0, 1fr) 320px;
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
    height: 40px;
    padding: 0 8px;
    min-width: 0;
  }
  select:disabled {
    color: var(--faint);
  }
  input[type='checkbox'] {
    width: 16px;
    height: 16px;
    margin: 0;
    accent-color: var(--ink);
    flex: none;
  }
  .pick {
    display: grid;
    gap: 4px;
    margin-bottom: 24px;
    font-size: var(--size-list);
  }
  .pick label:not(:first-child) {
    margin-top: 8px;
  }

  /* the rules */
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
  .rule {
    display: grid;
    grid-template-columns: 16px minmax(0, 1fr);
    gap: 10px;
    align-items: baseline;
  }
  .rule input {
    align-self: center;
  }
  .rule.inside {
    padding-left: 26px;
  }
  .rule button {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 118px;
    gap: 8px;
    align-items: baseline;
    padding: 3px 8px;
  }
  .rule .provision,
  .mark {
    font-size: var(--size-law);
    line-height: 1.3;
    text-align: right;
    white-space: normal;
  }
  .rule .title {
    line-height: 1.3;
  }
  .rule.off .title {
    color: var(--faint);
    text-decoration: line-through;
  }
  .rule button:hover .title {
    text-decoration: underline;
    text-underline-offset: 3px;
    text-decoration-thickness: 1px;
  }
  .rule button[aria-current] {
    background: var(--law-soft);
  }
  .rule button[aria-current] .title {
    font-weight: 600;
  }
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

  /* the comparison */
  .state {
    grid-template-rows: auto auto;
    align-content: start;
  }
  .top {
    align-items: start;
    gap: 24px;
  }
  .status {
    font-size: var(--size-list);
    min-height: 72px;
  }
  .status p {
    margin: 0;
    overflow-wrap: anywhere;
  }
  .views {
    flex: none;
  }
  .compare,
  .happened {
    width: 100%;
    max-width: 960px;
    justify-self: center;
  }
  .two {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 32px;
  }
  figure {
    margin: 0;
    min-width: 0;
  }
  figcaption {
    font-weight: 600;
    font-size: var(--size-list);
  }
  figcaption span {
    font-weight: 400;
    color: var(--law);
    white-space: nowrap;
  }
  .drawing :global(svg) {
    width: min(100%, (100svh - 420px) * 1.88);
    min-width: min(100%, 220px);
  }
  .old {
    opacity: 0.45;
  }
  .compare .box {
    margin-top: 16px;
  }
  .compare td {
    padding-block: 4px;
  }
  .happened {
    margin: 0;
    padding: 0;
    list-style: none;
  }
  .happened h2 {
    margin: 16px 0 4px;
  }
  .happened p {
    margin: 0 0 8px;
    font-size: var(--size-list);
  }
  .happened .round {
    margin: 8px 0 4px;
    padding: 0;
    font-size: var(--size-small);
  }
  .happened b {
    font-weight: 600;
  }
  .cited {
    color: var(--law);
  }

  /* the chosen rule */
  aside h2 {
    margin: 0;
    font-size: var(--size-text);
  }
  aside p {
    margin: 8px 0 0;
  }
  aside .law {
    margin: 0;
    color: var(--law);
  }
  .setting {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 40px;
    align-items: center;
    margin-top: 16px;
  }
  .setting label:not(.check),
  .setting .bad {
    grid-column: 1 / -1;
  }
  .check {
    display: flex;
    gap: 10px;
    align-items: center;
    min-height: 40px;
    line-height: 1.3;
  }
  .setting [aria-invalid='true'] {
    border-color: var(--stop);
  }
  .restore {
    height: 40px;
    text-align: center;
  }
  .hidden {
    visibility: hidden;
  }
  .quiet {
    font-size: var(--size-small);
    color: var(--muted);
  }
  .acts {
    display: flex;
    gap: 8px;
    margin: 24px 0 16px;
  }
  .acts button {
    flex: 1;
    height: 40px;
    text-align: center;
    white-space: nowrap;
    border: 1px solid var(--control);
    border-radius: 4px;
  }
  .acts button:disabled {
    color: var(--faint);
    border-color: var(--line);
    cursor: default;
  }
  .problem {
    margin-top: 16px;
    color: var(--stop);
  }
  .changes {
    margin-top: 24px;
    padding-top: 16px;
    border-top: 1px solid var(--line);
  }
  .changes ul {
    margin: 8px 0 0;
    padding: 0;
    list-style: none;
  }
  .changes li:not(:last-child) {
    margin-bottom: 4px;
  }
  .changes li .link {
    display: block;
    padding: 0;
  }
  .link:hover {
    text-decoration: underline;
    text-underline-offset: 3px;
    text-decoration-thickness: 1px;
  }

  @media (max-width: 1240px), (max-height: 640px) {
    main.screen {
      grid-template-columns: 372px minmax(0, 1fr);
    }
    .drawing :global(svg) {
      width: 100%;
    }
  }
  @media (max-width: 820px) {
    /* the result first, then the chosen rule, then all rules */
    .top {
      flex-direction: column;
      gap: 8px;
    }
    .views {
      align-self: stretch;
    }
    .views button {
      flex: 1;
    }
    .two {
      gap: 16px;
      margin-top: 16px;
    }
    /* on a line of its own in both, so that the chambers stand at one height */
    figcaption span {
      display: block;
    }
    .two .size {
      font-size: var(--size-small);
    }
    .two output {
      font-size: var(--size-title);
    }
    aside > h2 {
      margin-top: 32px;
      scroll-margin-top: 16px;
    }
    .list > h2 {
      margin: 32px 0 8px;
    }
    .part {
      order: 1;
    }
    .part:last-child {
      margin-bottom: 24px;
    }
    .rule button,
    .phase {
      min-height: 44px;
      align-items: center;
    }
    .rule input,
    .phase input {
      width: 20px;
      height: 20px;
    }
    .rule {
      grid-template-columns: 20px minmax(0, 1fr);
    }
    select,
    input[type='number'],
    .acts button,
    .restore {
      height: 44px;
    }
  }
</style>
