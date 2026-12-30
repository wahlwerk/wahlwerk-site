/** What several runs are compared by. */
import type { Outcome, Party, Result } from './types.ts';

export function toOutcome(result: Result): Outcome {
  const rows = result.steps.at(-1)?.rows ?? {};
  const shares: Record<string, number> = {};
  for (const [party, row] of Object.entries(rows)) {
    if (row.share !== undefined) shares[party] = row.share;
  }
  const { size, parties, independent, assumed, seats, majorities } = result;
  return { size, parties, independent, assumed, seats, majorities, shares };
}

/** Every party with a seat in one of the chambers, in the order of the first, then the others. */
export function getParties(outcomes: (Pick<Outcome, 'parties'> | null)[]): Party[] {
  const found = new Map<string, Party>();
  for (const outcome of outcomes) {
    for (const party of outcome?.parties ?? []) {
      if (!found.has(party.id)) found.set(party.id, party);
    }
  }
  return [...found.values()];
}

/** The seats several parties hold together. */
export function sumSeats(outcome: Outcome, together: readonly string[]): number {
  return outcome.parties
    .filter((party) => together.includes(party.id))
    .reduce((sum, party) => sum + party.seats, 0);
}

/** Where the chambers and the numbers under them stand, all in per cent of the width. */
export interface Layout {
  isMirrored: boolean;
  /** The columns: the names of the parties, and one for each chamber. */
  template: string;
  /** The width of the names, and of one chamber. */
  names: number;
  each: number;
  /** The column of each chamber, and its middle. */
  places: number[];
  middles: number[];
  /** The columns, and the middle, of what stands over all chambers. */
  all: string;
  middle: number;
  /** Narrower than this, in px, it scrolls. */
  least: number;
}

/** Two chambers can stand left and right of the names; otherwise the names come first. */
export function getLayout(number: number, isMirrored: boolean): Layout {
  if (isMirrored) {
    const [each, names] = [34, 32];
    return {
      ...{ isMirrored, each, names, places: [1, 3], middles: [each / 2, 100 - each / 2] },
      ...{ template: `${each}% ${names}% ${each}%`, all: '1 / -1', middle: 50, least: 590 }
    };
  }
  const names = number > 3 ? 16 : 19;
  const each = (100 - names) / number;
  const chambers = Array.from({ length: number }, (_, at) => at);
  return {
    ...{ isMirrored, each, names, places: chambers.map((at) => at + 2) },
    middles: chambers.map((at) => names + each * (at + 0.5)),
    template: `${names}% repeat(${number}, ${each}%)`,
    ...{ all: '2 / -1', middle: (100 + names) / 2, least: 130 + 150 * number }
  };
}
