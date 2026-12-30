/** What can be said of a single seat, and by what the seats of a drawing can be told apart. */
import type { Districts, MajorityKind, Origin, Outcome, Plan, Won } from './types.ts';

export interface Pick {
  party: string | null;
  /** Its number among the seats of its party, from 1. */
  number: number;
}

/** By what the seats are told apart. */
export const SHOWN = ['party', 'together', 'origin', 'win', 'close', 'extra'] as const;
export type Shown = (typeof SHOWN)[number];

/** The groups of seats there are then, in the order of the key. Only the party has no groups. */
export type Group = 'first' | 'second' | 'third';
export const GROUPS: Record<Exclude<Shown, 'party'>, readonly Group[]> = {
  together: ['first', 'second'],
  origin: ['first', 'second'],
  win: ['first', 'second', 'third'],
  close: ['first', 'second', 'third'],
  extra: ['first', 'second', 'third']
};

/** A lead of fewer points than this is a close one. */
const CLOSE = 5;

export const PLANS: readonly Plan[] = [
  'semicircle',
  'horseshoe',
  'circle',
  'opposing_benches',
  'classroom'
];

/** How a chamber is drawn. */
export interface Look {
  plan: Plan;
  /** The parties that sit together on the left, in front of the line of their majority. */
  left: readonly string[];
  /** The kind of majority, or a number of seats. */
  majority: MajorityKind | number;
  /** One dot per seat, or one plain shape per party. */
  hasSeats: boolean;
}

/** The seats a majority needs in a chamber. */
export function getNeeded(outcome: Outcome, majority: MajorityKind | number): number {
  return typeof majority === 'number' ? majority : outcome.majorities[majority].needed;
}

export type Source = { won: Won } | { list: string; number: number; all: number };

/** Where a seat comes from: the unit it was won in, or the list it was filled from. */
export function getSource(origin: Origin, number: number): Source | null {
  const won = origin.won[number - 1];
  if (won) return { won };
  let left = number - origin.won.length;
  for (const [unit, seats] of origin.lists) {
    if (left <= seats) return { list: unit, number: left, all: seats };
    left -= seats;
  }
  return null;
}

/** The group a seat belongs to. */
export function getGroup(
  shown: Shown,
  outcome: Outcome,
  together: readonly string[],
  { party, number }: Pick,
  all: number
): Group {
  if (shown === 'party') return 'first';
  if (shown === 'together') return party && together.includes(party) ? 'first' : 'second';
  const origin = party ? outcome.seats[party] : null;
  if (shown === 'extra') {
    // the last seats of a party stand for those beyond what its votes gave it at first
    const overhang = origin?.overhang ?? 0;
    const levelling = origin?.levelling ?? 0;
    if (number > all - levelling) return 'second';
    return number > all - levelling - overhang ? 'first' : 'third';
  }
  const won = origin?.won[number - 1];
  if (shown === 'origin') return won || !origin ? 'first' : 'second';
  if (!won || won.margin === null) return 'third';
  return (shown === 'win' ? won.has_majority : won.margin < CLOSE) ? 'first' : 'second';
}

/** How many seats of a chamber are in each group. */
export function countGroups(
  shown: Shown,
  outcome: Outcome,
  together: readonly string[]
): Record<Group, number> {
  const counts = { first: 0, second: 0, third: 0 };
  const parties = [
    ...outcome.parties.map((party): [string | null, number] => [party.id, party.seats]),
    [null, outcome.independent] as [null, number]
  ];
  for (const [party, all] of parties) {
    for (let number = 1; number <= all; number += 1) {
      counts[getGroup(shown, outcome, together, { party, number }, all)] += 1;
    }
  }
  return counts;
}

const files = new Map<string, Promise<Districts>>();

/** The votes in the units of an election. They are read once, when a seat is chosen. */
export function getDistricts(folder: string, slug: string): Promise<Districts> {
  const known = files.get(slug);
  if (known) return known;
  const file = fetch(`${folder}/districts/${slug}.json`).then((reply) => {
    if (!reply.ok) throw new Error(`${slug}: ${reply.status}`);
    return reply.json() as Promise<Districts>;
  });
  files.set(slug, file);
  file.catch(() => files.delete(slug)); // so that it can be asked for again
  return file;
}
