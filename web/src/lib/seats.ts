/** What can be said of a single seat, and by what the seats of a drawing can be told apart. */
import type { Origin, Outcome } from './types.ts';

export interface Pick {
  party: string | null;
  /** Its number among the seats of its party, from 1. */
  number: number;
}

export type Look = 'full' | 'hollow' | 'pale';

/** By what the seats are told apart. */
export const SHOWN = ['party', 'origin', 'extra', 'together'] as const;
export type Shown = (typeof SHOWN)[number];

export const PLANS = ['semicircle', 'horseshoe', 'circle', 'opposing_benches', 'classroom'] as const;
export type Plan = (typeof PLANS)[number];

/** Where a seat comes from: the Wahlkreis it was won in, or the list it was filled from. */
export function getSource(
  origin: Origin,
  number: number
): { won: Origin['won'][number] } | { list: string } | null {
  const won = origin.won[number - 1];
  if (won) return { won };
  let left = number - origin.won.length;
  for (const [unit, seats] of origin.lists) {
    if (left <= seats) return { list: unit };
    left -= seats;
  }
  return null;
}

/** How a seat is drawn. */
export function getLook(
  shown: Shown,
  outcome: Outcome,
  together: readonly string[],
  party: string | null,
  number: number,
  all: number
): Look {
  if (shown === 'party') return 'full';
  if (shown === 'together') return party && together.includes(party) ? 'full' : 'pale';
  const origin = party ? outcome.seats[party] : null;
  if (!origin) return shown === 'extra' ? 'pale' : 'full';
  if (shown === 'origin') return number > origin.won.length ? 'hollow' : 'full';
  // the last seats of a party stand for those beyond what its votes gave it at first
  const { overhang, levelling } = origin;
  if (number > all - levelling) return 'hollow';
  return number > all - levelling - overhang ? 'full' : 'pale';
}
