/** The engine in the browser: it runs beside the page, so that the page never waits for it. */
import type { Answer, Draft } from './types.ts';

/** Rounds that go on for longer have no end. */
const PATIENCE = 20_000;

interface Question {
  slug: string;
  draft: Draft;
  resolve: (answer: Answer | null) => void;
  reject: (error: Error) => void;
}

/** Runs one draft at a time. A newer one replaces the one that waits, and the old gets null. */
class Engine {
  #folder: string;
  #worker: Worker | null = null;
  #running: Question | null = null;
  #waiting: Question | null = null;
  #timer: ReturnType<typeof setTimeout> | undefined;
  #isReady = false;

  constructor(folder: string) {
    this.#folder = folder;
  }

  get isReady(): boolean {
    return this.#isReady;
  }

  /** The answer for a draft, or null if a newer question took its place. */
  ask(slug: string, draft: Draft): Promise<Answer | null> {
    return new Promise((resolve, reject) => {
      this.#waiting?.resolve(null);
      this.#waiting = { slug, draft, resolve, reject };
      this.#start();
      this.#next();
    });
  }

  #start(): void {
    if (this.#worker) return;
    this.#isReady = false;
    this.#worker = new Worker(`${this.#folder}/python/worker.js`, { type: 'module' });
    this.#worker.onmessage = ({ data }) => this.#hear(data as Message);
    this.#worker.onerror = (event) => this.#fail(event.message || 'worker');
  }

  #next(): void {
    if (!this.#isReady || this.#running || !this.#waiting) return;
    this.#running = this.#waiting;
    this.#waiting = null;
    const { slug, draft } = this.#running;
    this.#worker?.postMessage({
      slug,
      votes: `${this.#folder}/votes/${slug}.json`,
      draft: JSON.stringify(draft)
    });
    this.#timer = setTimeout(() => this.#stop(), PATIENCE);
  }

  #hear(message: Message): void {
    if (message.kind === 'failed') {
      this.#fail(message.text);
      return;
    }
    if (message.kind === 'ready') {
      this.#isReady = true;
    } else {
      clearTimeout(this.#timer);
      // a newer question is waiting: this answer is out of date
      this.#running?.resolve(this.#waiting ? null : (JSON.parse(message.text) as Answer));
      this.#running = null;
    }
    this.#next();
  }

  /** Give up a run that does not end, and start again for the next one. */
  #stop(): void {
    this.#running?.resolve({
      problems: [],
      before: {},
      result: null,
      error: { kind: 'endless', message: '' }
    });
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
    for (const question of [this.#running, this.#waiting]) question?.reject(new Error(text));
    this.#running = this.#waiting = null;
  }
}

interface Message {
  kind: 'ready' | 'answer' | 'failed';
  text: string;
}

let engine: Engine | null = null;

/** The one engine of the site; it stays loaded from one election to the next. */
export function getEngine(folder: string): Engine {
  engine ??= new Engine(folder);
  return engine;
}
