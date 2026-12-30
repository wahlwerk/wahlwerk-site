/** The elections on record. Read while the pages are written, not in the browser. */
import { error } from '@sveltejs/kit';
import type { Election } from './types.ts';

const files = import.meta.glob<Election>('../data/elections/*.json', {
  eager: true,
  import: 'default'
});
const ELECTIONS = new Map(Object.values(files).map((election) => [election.slug, election]));

/** The election the site opens with. */
export const FIRST = 'sachsen-anhalt-2021';

export function getElection(slug: string): Election {
  const election = ELECTIONS.get(slug);
  if (!election) error(404, slug);
  return election;
}

export function getSlugs(): string[] {
  return [...ELECTIONS.keys()];
}
