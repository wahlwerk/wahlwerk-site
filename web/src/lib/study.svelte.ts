/** What stands on the page to try laws: votes and laws that are chosen, and what they lead to. */
import { untrack } from 'svelte';
import { copy, getChanges, prepare, read, write, type Change } from './draft.ts';
import { getEngine } from './engine.ts';
import { toOutcome } from './outcome.ts';
import type { Plan } from './seats.ts';
import type { Answer, Case, Draft, Laws, Outcome } from './types.ts';

export const MODES = ['change', 'laws', 'votes'] as const;
/** Change a law; one election under several laws; one law on several elections. */
export type Mode = (typeof MODES)[number];

/** The law that is being changed, among the laws that are compared. */
export const MINE = 'mine';
/** The election the page opens with. */
export const START = 'berlin-2021';
/** So many are chosen at first where several stand beside each other. */
const FIRST = 4;

/** One way from votes to a chamber. */
export interface Column {
  key: string;
  slug: string;
  law: string;
  draft: Draft;
  /** Whether it is the published result, for which nothing is run. */
  isOfficial: boolean;
}

export interface Shown {
  outcome: Outcome | null;
  /** Whether it belongs to what stood there before. */
  isOld: boolean;
}

export type Trouble = 'broken' | 'tie' | 'endless' | 'stopped';

interface Run {
  /** The election and the law it answers. */
  question: string;
  slug: string;
  answer: Answer;
  outcome: Outcome | null;
}

export class Study {
  readonly laws: Laws;
  readonly cases: Case[];
  #folder: string;

  mode = $state<Mode>('change');
  slug = $state(START);
  law = $state('');
  draft = $state<Draft>([]);
  /** The laws, and the elections, that stand beside each other. */
  lawsShown = $state<string[]>([]);
  votesShown = $state<string[]>([]);
  /** The addresses before each change, for the way back. */
  past = $state<string[]>([]);
  /** What the page did on its own or could not do. */
  notice = $state<'law_moved' | 'bad_link' | null>(null);

  #runs = $state.raw<Record<string, Run>>({});
  #drawings = $state.raw<Record<string, { svg: string; outcome: Outcome }>>({});
  #pending = $state(0);
  hasFailed = $state(false);
  isReady = $state(false);
  #lastTag = '';
  #files = new Map<string, Promise<string>>();

  constructor(cases: Case[], laws: Laws, folder: string) {
    this.cases = cases;
    this.laws = laws;
    this.#folder = folder;
    this.#open('');
  }

  // ------------------------------------------------------------------
  // What is chosen
  // ------------------------------------------------------------------
  readonly case = $derived.by(() => this.getCase(this.slug));
  readonly changes = $derived.by<Change[]>(() =>
    getChanges(this.laws.laws[this.law].draft, this.draft, this.laws.nodes)
  );
  readonly isChanged = $derived(this.changes.length > 0);
  readonly changedKeys = $derived(new Set(this.changes.map((change) => change.key)));

  readonly columns = $derived.by<Column[]>(() => {
    const { slug, law, draft } = this;
    const own = this.case.law.id;
    const mine = { slug, law, draft, isOfficial: false };
    if (this.mode === 'change') {
      return [
        { key: 'official', slug, law: own, draft: this.laws.laws[own].draft, isOfficial: true },
        { key: MINE, ...mine }
      ];
    }
    if (this.mode === 'votes') {
      return this.cases
        .filter((its) => this.votesShown.includes(its.slug) && its.offered.includes(law))
        .map((its) => ({ ...mine, key: its.slug, slug: its.slug, isOfficial: this.#isOwn(its) }));
    }
    const others = this.offered
      .filter((id) => this.lawsShown.includes(id))
      .map((id) => ({
        ...{ key: id, slug, law: id, draft: this.laws.laws[id].draft },
        isOfficial: id === own
      }));
    const isMineShown = this.isChanged && this.lawsShown.includes(MINE);
    return isMineShown ? [...others, { key: MINE, ...mine }] : others;
  });

  /** The laws for this election: its own, those of its Land, then the others. */
  readonly offered = $derived.by(() => {
    const { offered, law } = this.case;
    const getLand = (id: string): string => id.split('.')[1];
    const getRank = (id: string): number =>
      id === law.id ? 0 : getLand(id) === getLand(law.id) ? 1 : 2;
    return offered.toSorted((a, b) => getRank(a) - getRank(b) || a.localeCompare(b));
  });

  getCase(slug: string): Case {
    const found = this.cases.find((its) => its.slug === slug);
    if (!found) throw new Error(`no election ${slug}`);
    return found;
  }
  /** Whether the law on the page is the one an election was held under, as it was. */
  #isOwn(its: Case): boolean {
    return its.law.id === this.law && !this.isChanged;
  }

  // ------------------------------------------------------------------
  // Choosing
  // ------------------------------------------------------------------
  /** Change something and keep what stood there. Changes with one tag in a row are one step. */
  #change(tag: string, act: () => void): void {
    if (!tag || tag !== this.#lastTag) this.past.push(this.address);
    this.#lastTag = tag;
    this.notice = null;
    act();
  }
  changeLaw(tag: string, act: (draft: Draft) => void): void {
    this.#change(tag, () => act(this.draft));
  }
  setMode(mode: Mode): void {
    if (mode === this.mode) return;
    this.#change('', () => {
      this.mode = mode;
      if (mode === 'laws') this.lawsShown = this.#getFirstLaws();
      if (mode === 'votes') this.votesShown = this.#getFirstVotes();
    });
  }
  /** Take an election together with the law it was held under. */
  setBoth(slug: string): void {
    this.#change('', () => this.#take(slug, this.getCase(slug).law.id));
  }
  /** Take other votes and keep the law, if it can read them. */
  setVotes(slug: string): void {
    this.#change('', () => {
      const its = this.getCase(slug);
      if (its.offered.includes(this.law)) {
        this.slug = slug;
        if (this.mode === 'laws') this.lawsShown = this.#getFirstLaws();
        return;
      }
      this.#take(slug, its.law.id);
      this.notice = 'law_moved';
    });
  }
  setLaw(law: string): void {
    this.#change('', () => {
      this.#take(this.slug, law);
    });
  }
  #take(slug: string, law: string): void {
    this.slug = slug;
    this.law = law;
    this.draft = copy(this.laws.laws[law].draft);
    if (this.mode === 'laws') this.lawsShown = this.#getFirstLaws();
    if (this.mode === 'votes') this.votesShown = this.#getFirstVotes();
  }
  toggleLaw(law: string): void {
    const isIn = this.lawsShown.includes(law);
    if (isIn && this.columns.length === 1) return; // one always stays
    this.#change('', () => {
      this.lawsShown = isIn ? this.lawsShown.filter((id) => id !== law) : [...this.lawsShown, law];
    });
  }
  toggleVotes(slug: string): void {
    const isIn = this.votesShown.includes(slug);
    if (isIn && this.columns.length === 1) return;
    this.#change('', () => {
      this.votesShown = isIn
        ? this.votesShown.filter((other) => other !== slug)
        : [...this.votesShown, slug];
      // the page stays with an election that is shown
      if (slug === this.slug && isIn) this.slug = this.columns[0].slug;
    });
  }
  resetLaw(): void {
    this.changeLaw('', () => {
      this.draft = copy(this.laws.laws[this.law].draft);
    });
  }
  undo(): void {
    const address = this.past.pop();
    if (address === undefined) return;
    this.#lastTag = '';
    this.notice = null;
    this.#open(address);
  }

  /** Its own law and the first of every Land, the Land of the election before the others. */
  #getFirstLaws(): string[] {
    const { law } = this.case;
    const lands = new Set<string>();
    const firsts = this.offered.filter((id) => {
      const land = id.split('.')[1];
      if (id === law.id || lands.has(land)) return false;
      lands.add(land);
      return true;
    });
    const mine = this.isChanged ? [MINE] : [];
    // the law on the page is what the reader had in view
    const its = this.isChanged ? [] : [this.law];
    return [...new Set([law.id, ...its, ...firsts])].slice(0, FIRST - mine.length).concat(mine);
  }
  /** The election on the page and those of its Land next to it. */
  #getFirstVotes(): string[] {
    const { land } = this.case;
    const fitting = this.cases.filter((its) => its.land === land && its.offered.includes(this.law));
    const at = fitting.findIndex((its) => its.slug === this.slug);
    const from = Math.max(0, Math.min(at, fitting.length - FIRST));
    return fitting.slice(from, from + FIRST).map((its) => its.slug);
  }

  // ------------------------------------------------------------------
  // The address: mode, election, law, and what stands beside it
  // ------------------------------------------------------------------
  get address(): string {
    const law = this.isChanged ? write(this.law, this.draft) : this.law;
    const others = { change: [], laws: this.lawsShown, votes: this.votesShown }[this.mode];
    return [this.mode, this.slug, law, others.join(',')].join('/').replace(/\/$/, '');
  }
  /** Show what an address names. What it leaves out is filled, what it names wrongly is told. */
  follow(address: string): void {
    if (address === this.address) return;
    this.past = [];
    this.#lastTag = '';
    this.notice = this.#open(address) ? null : 'bad_link';
  }
  #open(address: string): boolean {
    const [mode = '', slug = '', law = '', others = ''] = address.split('/');
    const its = this.cases.find((other) => other.slug === slug);
    const known = MODES.find((name) => name === mode);
    this.mode = known ?? 'change';
    this.slug = its?.slug ?? START;
    const own = this.case.law.id;
    const found = law in this.laws.laws ? { law, draft: this.laws.laws[law].draft } : read(law, this.laws);
    const isFitting = found !== null && this.case.offered.includes(found.law);
    this.law = isFitting ? found.law : own;
    this.draft = copy(isFitting ? found.draft : this.laws.laws[own].draft);
    const list = others.split(',').filter(Boolean);
    this.lawsShown = list.filter((id) => id === MINE || this.case.offered.includes(id));
    this.votesShown = list.filter((name) => this.cases.some((other) => other.slug === name));
    if (this.mode === 'laws' && !this.columns.length) this.lawsShown = this.#getFirstLaws();
    if (this.mode === 'votes' && !this.columns.length) this.votesShown = this.#getFirstVotes();
    if (this.mode === 'votes' && !this.votesShown.includes(this.slug)) {
      this.slug = this.columns[0].slug;
    }
    const isWhole = known !== undefined && its !== undefined && (isFitting || !law);
    return !address || isWhole;
  }

  // ------------------------------------------------------------------
  // Running and drawing
  // ------------------------------------------------------------------
  readonly state = $derived.by<'loading' | 'running' | 'failed' | 'done'>(() => {
    if (this.hasFailed) return 'failed';
    if (!this.#pending) return 'done';
    return this.isReady ? 'running' : 'loading';
  });

  #getQuestion(column: Column): string {
    return `${column.slug} ${JSON.stringify(column.draft)}`;
  }
  /** What a column shows: its result, or the last one while the new one is on its way. */
  show(column: Column): Shown {
    const { outcome } = this.getCase(column.slug);
    if (column.isOfficial) return { outcome, isOld: false };
    const run = this.#runs[column.key];
    const isSame = run?.question === this.#getQuestion(column);
    if (isSame && run.answer.result) return { outcome: run.outcome, isOld: false };
    // the law of the day gives the published result; no need to wait for it
    if (this.#isOwn(this.getCase(column.slug)) && column.law === this.law) {
      return { outcome, isOld: false };
    }
    if (run?.slug === column.slug && run.outcome) return { outcome: run.outcome, isOld: true };
    return { outcome: column.key === MINE ? outcome : null, isOld: true };
  }
  /** The answer to a column, once it is there. */
  getAnswer(column: Column): Answer | null {
    const run = this.#runs[column.key];
    return run?.question === this.#getQuestion(column) ? run.answer : null;
  }
  getTrouble(column: Column): Trouble | null {
    const answer = this.getAnswer(column);
    if (!answer || answer.result) return null;
    return answer.error?.kind ?? 'broken';
  }
  getDrawing(column: Column): { svg: string; outcome: Outcome } | null {
    return this.#drawings[column.key] ?? null;
  }

  /** Run every column that has no answer yet. */
  run(): void {
    const columns = this.columns.map((column) => ({
      column,
      question: this.#getQuestion(column)
    }));
    untrack(() => {
      for (const { column, question } of columns) {
        if (column.isOfficial || this.#runs[column.key]?.question === question) continue;
        void this.#runOne(column, question);
      }
    });
  }
  async #runOne(column: Column, question: string): Promise<void> {
    const engine = getEngine(this.#folder);
    const { winners } = this.getCase(column.slug);
    this.isReady = engine.isReady;
    this.#pending += 1;
    try {
      const draft = prepare($state.snapshot(column.draft) as Draft, this.laws, winners);
      const answer = await engine.run(column.key, column.slug, draft);
      this.hasFailed = false;
      if (!answer) return; // a newer change is on its way
      const last = this.#runs[column.key];
      const kept = last?.slug === column.slug ? last.outcome : null;
      const outcome = answer.result ? toOutcome(answer.result) : kept;
      const run = { question, slug: column.slug, answer, outcome };
      this.#runs = { ...this.#runs, [column.key]: run };
    } catch {
      this.hasFailed = true;
    } finally {
      this.#pending -= 1;
      this.isReady = engine.isReady;
    }
  }

  /** Draw every column in a seating plan. */
  draw(plan: Plan, together: readonly string[]): void {
    const left = plan === 'opposing_benches' ? [...together] : [];
    const shown = this.columns.map((column) => ({ column, outcome: this.show(column).outcome }));
    untrack(() => {
      for (const { column, outcome } of shown) {
        if (outcome) void this.#drawOne(column, outcome, plan, left);
      }
    });
  }
  #wanted: Record<string, string> = {};
  async #drawOne(column: Column, outcome: Outcome, plan: Plan, left: string[]): Promise<void> {
    const seats = outcome.parties.map((its): [string | null, number] => [its.id, its.seats]);
    if (outcome.independent) seats.push([null, outcome.independent]);
    const sides = left.filter((party) => seats.some(([id]) => id === party));
    const wanted = JSON.stringify([column.slug, seats, plan, sides]);
    this.#wanted[column.key] = wanted;
    try {
      const svg =
        plan === 'semicircle'
          ? (outcome.drawing ?? (await this.#getFile(column.slug)))
          : await getEngine(this.#folder).draw(`draw ${column.key}`, seats, plan, sides);
      // a newer drawing may have been asked for meanwhile
      if (svg === null || this.#wanted[column.key] !== wanted) return;
      this.#drawings = { ...this.#drawings, [column.key]: { svg, outcome } };
    } catch {
      this.hasFailed = true;
    }
  }
  /** The drawing of a published result; it lies in a file of its own. */
  #getFile(slug: string): Promise<string> {
    const known = this.#files.get(slug);
    if (known) return known;
    const file = fetch(`${this.#folder}/chambers/${slug}.svg`).then((reply) => {
      if (!reply.ok) throw new Error(`${slug}: ${reply.status}`);
      return reply.text();
    });
    this.#files.set(slug, file);
    file.catch(() => this.#files.delete(slug)); // so that it can be asked for again
    return file;
  }
  /** Ask again for what failed. */
  retry(): void {
    this.hasFailed = false;
    this.run();
  }
}
