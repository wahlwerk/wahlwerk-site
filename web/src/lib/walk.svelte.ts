/** The way of an election from the votes to the seats: the law and the step that are chosen, and
 *  the chamber as it stands after that step. */
import { untrack } from 'svelte';
import { prepare } from './draft.ts';
import { getEngine, type SeatCount } from './engine.ts';
import type { Look } from './seats.ts';
import type { Election, Laws, MajorityKind, Plan, Result, StepSeats } from './types.ts';

/** A chamber that is drawn, with the seats it was drawn from. */
export interface Picture {
  svg: string;
  /** The plan it is drawn in. Its room follows the drawing, not the choice, which comes earlier. */
  plan: Plan;
  seats: StepSeats[];
  /** Whether it is the chamber after the last step. */
  isLast: boolean;
}

/** The width a chamber of shapes is drawn for, so that its numbers can be read. */
const WIDTH_WIDE = 640;
const WIDTH_PHONE = 360;

/** The laws as drafts lie in a file of their own, read when another law is chosen. */
async function loadLaws(): Promise<Laws> {
  return (await import('#data/laws.json')).default as unknown as Laws;
}

export class Walk {
  readonly election: Election;
  #folder: string;
  #offered: readonly string[];

  /** The law that is chosen, and the one whose result is shown while the new one is run. */
  law = $state('');
  #lawShown = $state('');
  /** Null for the last step: the page opens with the result. */
  #chosen = $state<number | null>(null);
  #results = $state.raw<Record<string, Result>>({});
  picture = $state.raw<Picture>({ svg: '', plan: 'semicircle', seats: [], isLast: true });
  #groups = $state.raw<{ result: Result; needed: number; groups: string[][] } | null>(null);
  /** Counts the questions the engine has not answered. */
  #pending = $state(0);
  isReady = $state(false);
  notice = $state<'blocked' | 'bad_link' | 'failed' | null>(null);
  #wanted = '';
  #again: (() => void) | null = null;

  constructor(election: Election, offered: readonly string[], folder: string) {
    this.election = election;
    this.#offered = offered;
    this.#folder = folder;
    this.law = this.#lawShown = election.law.id;
    this.picture = this.#getOwnPicture(election.steps.length - 1);
  }

  readonly isOwn = $derived.by(() => this.#lawShown === this.election.law.id);
  readonly result = $derived.by<Result>(() =>
    this.isOwn ? this.election : this.#results[this.#lawShown]
  );
  /** Whether what is shown belongs to the law before. */
  readonly isOld = $derived(this.law !== this.#lawShown);
  readonly last = $derived(this.result.steps.length - 1);
  readonly at = $derived(Math.min(this.#chosen ?? this.last, this.last));
  readonly step = $derived(this.result.steps[this.at]);
  readonly isLast = $derived(this.at === this.last);
  readonly state = $derived.by<'loading' | 'running' | 'done'>(() => {
    if (!this.#pending) return 'done';
    return this.isReady ? 'running' : 'loading';
  });

  get lawShown(): string {
    return this.#lawShown;
  }

  // ------------------------------------------------------------------
  // Choosing
  // ------------------------------------------------------------------
  setStep(place: number): void {
    this.#chosen = Math.max(0, Math.min(this.last, place));
  }
  /** Take another law. The step stays where the law has the same one. */
  async setLaw(law: string, step: number | null = null): Promise<void> {
    this.law = law;
    this.notice = null;
    if (law === this.election.law.id || this.#results[law]) {
      this.#show(law, step);
      return;
    }
    await this.#ask(() => void this.setLaw(law, step), async () => {
      const laws = await loadLaws();
      const draft = prepare(laws.laws[law].draft, laws, this.election.winners);
      const answer = await getEngine(this.#folder).run('walk', this.election.slug, draft);
      if (!answer || this.law !== law) return; // another law was chosen meanwhile
      if (!answer.result) {
        this.law = this.#lawShown;
        this.notice = 'blocked';
        return;
      }
      this.#results = { ...this.#results, [law]: answer.result };
      this.#show(law, step);
    });
  }
  #show(law: string, step: number | null): void {
    const before = this.isLast ? null : this.step.text;
    this.#lawShown = law;
    const same = this.result.steps.findIndex((entry) => entry.text === before);
    this.#chosen = step ?? (same < 0 ? null : same);
  }

  // ------------------------------------------------------------------
  // The address: `step-8`, or `de.st.lwg.2021/step-8` under another law
  // ------------------------------------------------------------------
  get address(): string {
    const step = `step-${this.at + 1}`;
    return this.law === this.election.law.id ? step : `${this.law}/${step}`;
  }
  /** Show what an address names. What it names wrongly is told. */
  follow(address: string): void {
    if (!address || address === this.address) return;
    const [, law, , number] = /^([\w.]*?)(\/?step-(\d+))?$/.exec(address) ?? [];
    const step = number === undefined ? null : Number(number) - 1;
    if (law === undefined || (law && !this.#offered.includes(law)) || (step !== null && step < 0)) {
      this.notice = 'bad_link';
      return;
    }
    void this.setLaw(law || this.election.law.id, step);
  }

  // ------------------------------------------------------------------
  // Drawing
  // ------------------------------------------------------------------
  /** The chamber the build has drawn: under its own law, as the page opens. */
  #getOwnPicture(at: number): Picture {
    const { drawings, drawn, plan, steps } = this.election;
    const isLast = at === steps.length - 1;
    return { svg: drawings[drawn[at]], plan, seats: steps[at].seats, isLast };
  }
  #isAsOpened({ plan, left, majority, hasSeats }: Look): boolean {
    const government = this.election.government?.parties ?? [];
    return (
      this.isOwn &&
      hasSeats &&
      plan === this.election.plan &&
      majority === 'half' &&
      left.length === government.length &&
      left.every((party) => government.includes(party))
    );
  }
  /** Draw the chamber after the chosen step. */
  draw(look: Look): void {
    const { at, step, isLast } = this;
    if (this.#isAsOpened(look)) {
      this.#wanted = '';
      this.picture = this.#getOwnPicture(at);
      return;
    }
    const { seats } = step;
    const counts = seats.map(([party, count]): SeatCount => [party, count]);
    const total = counts.reduce((sum, [, count]) => sum + count, 0);
    const left = look.left.filter((id) => counts.some(([party, count]) => party === id && count));
    const needed =
      typeof look.majority === 'number' ? look.majority : step.needed?.[look.majority];
    const width = innerWidth > 820 ? WIDTH_WIDE : WIDTH_PHONE;
    const question = {
      ...{ seats: counts, plan: look.plan, left, has_seats: look.hasSeats },
      // no line where nobody was chosen, or where all seats together are not enough
      majority: left.length && needed && needed < total ? needed : null,
      width: look.hasSeats ? 440 : width
    };
    const wanted = JSON.stringify(question);
    this.#wanted = wanted;
    untrack(() => {
      void this.#ask(() => this.draw(look), async () => {
        const svg = await getEngine(this.#folder).draw('draw walk', question);
        // a newer drawing may have been asked for meanwhile
        if (svg !== null && this.#wanted === wanted) {
          this.picture = { svg, plan: look.plan, seats, isLast };
        }
      });
    });
  }

  /** Ask for the possible majorities of a fixed number of seats. */
  askGroups(majority: MajorityKind | number): void {
    const { result } = this;
    if (typeof majority !== 'number') return;
    const seats = result.parties.map((its): SeatCount => [its.id, its.seats]);
    untrack(() => {
      void this.#ask(() => this.askGroups(majority), async () => {
        const groups = await getEngine(this.#folder).listGroups(seats, majority);
        if (groups) this.#groups = { result, needed: majority, groups };
      });
    });
  }
  /** The possible majorities in the result; null while they are on their way. */
  getGroups(majority: MajorityKind | number): string[][] | null {
    if (typeof majority !== 'number') return this.result.majorities[majority].groups;
    const its = this.#groups;
    return its?.result === this.result && its.needed === majority ? its.groups : null;
  }

  /** Ask the engine something, and say so while it works and when it cannot. */
  async #ask(again: () => void, act: () => Promise<void>): Promise<void> {
    const engine = getEngine(this.#folder);
    this.isReady = engine.isReady;
    this.#pending += 1;
    try {
      await act();
      if (this.notice === 'failed') this.notice = null;
    } catch {
      this.notice = 'failed';
      this.#again = again;
    } finally {
      this.#pending -= 1;
      this.isReady = engine.isReady;
    }
  }
  /** Ask again for what failed. */
  retry(): void {
    this.notice = null;
    this.#again?.();
  }
}
