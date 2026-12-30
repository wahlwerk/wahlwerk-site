/** What several runs are compared by. */
import type { Outcome, Party, Result } from './types.ts';

export function toOutcome(result: Result): Outcome {
  const rows = result.steps.at(-1)?.rows ?? {};
  const shares: Record<string, number> = {};
  for (const [party, row] of Object.entries(rows)) {
    if (row.share !== undefined) shares[party] = row.share;
  }
  const { size, parties, independent, seats, majorities, drawings } = result;
  return { size, parties, independent, seats, majorities, shares, drawing: drawings.formed };
}

/** Every party with a seat in one of the chambers, in the order of the first, then the others. */
export function getParties(outcomes: (Outcome | null)[]): Party[] {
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
