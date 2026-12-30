/** What the page of the archive chooses by: the country, the level, the years and what is on record. */
import { groupByRegion, isWhole, type Country } from './regions.ts';
import type { ArchiveEntry } from './types.ts';
import type { Language } from './language.ts';

/** What can be on record for an election besides its votes. */
export const ASPECTS = ['law', 'published', 'worked', 'members', 'head', 'divisions'] as const;
export type Aspect = (typeof ASPECTS)[number];

export const LEVELS = ['whole', 'part'] as const;
export type Level = (typeof LEVELS)[number];

/** The matter of the vote in which a chamber elects a head of government. */
const HEAD = 'election-of-head-of-government';

export function hasAspect(entry: ArchiveEntry, aspect: Aspect): boolean {
  switch (aspect) {
    case 'law':
      return entry.law !== null;
    case 'published':
      return entry.published;
    case 'worked':
      return entry.slug !== null;
    case 'members':
      return entry.members;
    case 'head':
      return entry.divisions.some(({ matter }) => matter === HEAD);
    case 'divisions':
      return entry.divisions.length > 0;
  }
}

export function getLevel(body: string): Level {
  return isWhole(body) ? 'whole' : 'part';
}

export function getCountry(body: string): string {
  return body.split('.')[0];
}

/** What names an election on the page: its body and its day. */
export function getKey({ body, day }: { body: string; day: string }): string {
  return `${body}-${day}`;
}

export function getYear(day: string): number {
  return Number(day.slice(0, 4));
}

/** What is chosen. A country or a level that is not named is left out. */
export interface Chosen {
  countries: readonly string[];
  levels: readonly Level[];
  /** Only elections that have all of these. */
  aspects: readonly Aspect[];
  /** The first year shown. */
  since: number;
}

/** The bodies of the chosen countries and levels, in the order of every list of the site. */
export function chooseBodies(
  entries: readonly ArchiveEntry[],
  chosen: Chosen,
  language: Language
): Country<string>[] {
  const bodies = [...new Set(entries.map(({ body }) => body))].filter(
    (body) => chosen.countries.includes(getCountry(body)) && chosen.levels.includes(getLevel(body))
  );
  return groupByRegion(bodies, (body) => body, language);
}

/** The elections of one body that are chosen, the newest first. */
export function chooseElections(
  entries: readonly ArchiveEntry[],
  body: string,
  chosen: Chosen
): ArchiveEntry[] {
  return entries.filter(
    (entry) =>
      entry.body === body &&
      getYear(entry.day) >= chosen.since &&
      chosen.aspects.every((aspect) => hasAspect(entry, aspect))
  );
}
