/** The engine in the browser: it runs beside the page, so that the page never waits for it. */
import type { Answer, Draft } from './types.ts';

/** Rounds that go on for longer have no end. */
const PATIENCE = 20_000;
/** How many answers are kept, so that going back is at once. */
const KEPT = 80;

type Message =
  | { kind: 'run'; slug: string; votes: string; draft: string }
  /** A function of the workbench, and what it is asked in JSON. */
  | { kind: 'draw' | 'list_groups'; question: string };

export type SeatCount = [party: string | null, seats: number];

interface Question {
  key: string;
  /** The place on the page it is for. A newer question for the same place replaces it. */
  place: string;
  message: Message;
  resolve: (text: string | null) => void;
  reject: (error: Error) => void;
}

/** What a run that was stopped answers. */
const ENDLESS: Answer = {
  problems: [],
  before: {},
  result: null,
  error: { kind: 'endless', message: '' }
};

/** Answers one question after the other. */
class Engine {
  #folder: string;
  #worker: Worker | null = null;
  #running: Question | null = null;
  #waiting: Question[] = [];
  #answers = new Map<string, string>();
  #timer: ReturnType<typeof setTimeout> | undefined;
  #isReady = false;

  constructor(folder: string) {
    this.#folder = folder;
  }

  get isReady(): boolean {
    return this.#isReady;
  }

  /** Run a draft on an election. Null if a newer question took its place. */
  async run(place: string, slug: string, draft: Draft): Promise<Answer | null> {
    const text = await this.#ask(place, {
      kind: 'run',
      slug,
      votes: `${this.#folder}/votes/${slug}.json`,
      draft: JSON.stringify(draft)
    });
    return text === null ? null : (JSON.parse(text) as Answer);
  }

  /** Draw a chamber. Null if a newer question took its place. */
  draw(
    place: string,
    question: {
      seats: SeatCount[];
      plan: string;
      left: string[];
      majority: number | null;
      has_seats: boolean;
      width: number;
    }
  ): Promise<string | null> {
    return this.#ask(place, { kind: 'draw', question: JSON.stringify(question) });
  }

  /** The groups of parties that hold so many seats and need each of their members. */
  async listGroups(seats: SeatCount[], needed: number): Promise<string[][] | null> {
    const question = JSON.stringify({ seats, needed });
    const text = await this.#ask('groups', { kind: 'list_groups', question });
    return text === null ? null : (JSON.parse(text) as string[][]);
  }

  #ask(place: string, message: Message): Promise<string | null> {
    const key = JSON.stringify(message);
    return new Promise((resolve, reject) => {
      const old = this.#waiting.findIndex((question) => question.place === place);
      if (old >= 0) this.#waiting.splice(old, 1)[0].resolve(null);
      const known = this.#answers.get(key);
      if (known !== undefined) {
        resolve(known);
        return;
      }
      this.#waiting.push({ key, place, message, resolve, reject });
      this.#start();
      this.#next();
    });
  }

  #start(): void {
    if (this.#worker) return;
    this.#isReady = false;
    this.#worker = new Worker(`${this.#folder}/python/worker.js`, { type: 'module' });
    this.#worker.onmessage = ({ data }) => this.#hear(data as Reply);
    this.#worker.onerror = (event) => this.#fail(event.message || 'worker');
  }

  #next(): void {
    if (!this.#isReady || this.#running) return;
    const question = this.#waiting.shift();
    if (!question) return;
    this.#running = question;
    this.#worker?.postMessage(question.message);
    this.#timer = setTimeout(() => this.#stop(), PATIENCE);
  }

  #hear(reply: Reply): void {
    if (reply.kind === 'failed') {
      this.#fail(reply.text);
      return;
    }
    if (reply.kind === 'ready') {
      this.#isReady = true;
    } else if (this.#running) {
      clearTimeout(this.#timer);
      const { key, resolve } = this.#running;
      this.#answers.set(key, reply.text);
      if (this.#answers.size > KEPT) {
        this.#answers.delete(this.#answers.keys().next().value as string);
      }
      resolve(reply.text);
      this.#running = null;
    }
    this.#next();
  }

  /** Give up a run that does not end, and start again for the next one. */
  #stop(): void {
    this.#running?.resolve(JSON.stringify(ENDLESS));
    this.#running = null;
    this.#worker?.terminate();
    this.#worker = null;
    this.#start();
  }

  #fail(text: string): void {
    clearTimeout(this.#timer);
    this.#worker?.terminate();
    this.#worker = null;
    this.#isReady = false;
    for (const question of [this.#running, ...this.#waiting]) question?.reject(new Error(text));
    this.#running = null;
    this.#waiting = [];
  }
}

interface Reply {
  kind: 'ready' | 'answer' | 'failed';
  text: string;
}

let engine: Engine | null = null;

/** The one engine of the site; it stays loaded from one page to the next. */
export function getEngine(folder: string): Engine {
  engine ??= new Engine(folder);
  return engine;
}
