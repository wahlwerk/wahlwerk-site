/** The elections and laws on record. Read while the pages are written, not in the browser. */
import { error } from '@sveltejs/kit';
import data from '#data/laws.json';
import type { Election, Laws, Listed, Vote } from './types.ts';

const files = import.meta.glob<Election>('../data/elections/*.json', {
  eager: true,
  import: 'default'
});
const ELECTIONS = new Map(Object.values(files).map((election) => [election.slug, election]));
const OFFERED: Record<string, string[]> = data.offered;
const LAWS = { laws: data.laws, nodes: data.nodes, methods: data.methods } as unknown as Laws;

/** The election the site opens with. */
export const FIRST = 'sachsen-anhalt-2021';

export function getElection(slug: string): Election {
  const election = ELECTIONS.get(slug);
  if (!election) error(404, slug);
  return election;
}

/** Every election in the order of the build: by Land, the newest first. */
export function getSlugs(): string[] {
  return Object.keys(OFFERED);
}

export function getList(): Listed[] {
  return getSlugs().map((slug) => {
    const { land, body, day, size, parties, drawings } = getElection(slug);
    return { slug, land, body, day, size, parties, drawing: drawings.formed };
  });
}

/** What the page needs on which the law of an election can be changed. */
export function getChange(slug: string): {
  election: Election;
  laws: Laws;
  offered: string[];
  votes: Vote[];
} {
  const { steps, drawings, ...rest } = getElection(slug);
  return {
    election: { ...rest, steps, drawings: { formed: drawings.formed } },
    laws: LAWS,
    offered: OFFERED[slug],
    votes: getSlugs().map((other) => {
      const { land, body, day } = getElection(other);
      return { slug: other, land, body, day };
    })
  };
}
