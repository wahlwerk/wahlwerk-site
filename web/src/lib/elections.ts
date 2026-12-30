/** The elections and laws on record. Read while the pages are written, not in the browser. */
import { error } from '@sveltejs/kit';
import stock from '#data/archive.json';
import first from '#data/first.json';
import data from '#data/laws.json';
import { toOutcome } from './outcome.ts';
import type {
  Archive,
  Case,
  Choice,
  Election,
  Family,
  First,
  LawEntry,
  Laws,
  Listed,
  Party
} from './types.ts';

const files = import.meta.glob<Election>('../data/elections/*.json', {
  eager: true,
  import: 'default'
});
const ELECTIONS = new Map(Object.values(files).map((election) => [election.slug, election]));
const OFFERED: Record<string, string[]> = data.offered;
const LAWS = { laws: data.laws, nodes: data.nodes, methods: data.methods } as unknown as Laws;

export function getElection(slug: string): Election {
  const election = ELECTIONS.get(slug);
  if (!election) error(404, slug);
  return election;
}

/** Every election in the order of the build: by Land or country, the newest first. */
export function getSlugs(): string[] {
  return Object.keys(OFFERED);
}

export function getList(): Listed[] {
  return getSlugs().map((slug) => {
    const { land, body, day, size, parties, formed } = getElection(slug);
    return { slug, land, body, day, size, parties, drawing: formed };
  });
}

/** What the page of an election needs: the election, all others, and the laws to run on it. */
export function getWalk(slug: string): {
  election: Election;
  elections: Choice[];
  laws: { id: string; short: string; docs: string }[];
} {
  const election = getElection(slug);
  return {
    election: { ...election, formed: '' }, // only the list of all shows it
    elections: getSlugs().map((other) => {
      const { land, body, day } = getElection(other);
      return { slug: other, land, body, day, offered: OFFERED[other] };
    }),
    laws: OFFERED[slug].map((id) => ({ id, short: LAWS.laws[id].short, docs: LAWS.laws[id].docs }))
  };
}

/** What the page to try laws needs: every election with its result, and every law. */
export function getStudy(): { cases: Case[]; laws: Laws } {
  const cases = getSlugs().map((slug) => {
    const election = getElection(slug);
    const { land, body, day, law, winners, unit, places, source, government, plan } = election;
    return {
      ...{ slug, land, body, day, winners, unit, places, government, plan },
      law: { id: law.id, short: law.short },
      source: { publisher: source.publisher, url: source.url },
      offered: OFFERED[slug],
      outcome: toOutcome(election)
    };
  });
  return { cases, laws: LAWS };
}

const FAMILIES = data.families as unknown as Record<string, Family>;

/** The laws that have a page, each with its versions. */
export function getFamilies(): { slug: string; id: string; versions: LawEntry[] }[] {
  return Object.entries(FAMILIES).map(([slug, { versions }]) => ({
    slug,
    id: versions[0],
    versions: versions.map((id) => LAWS.laws[id])
  }));
}

/** What the page of the archive shows: every election on record, and the laws with their pages. */
export function getArchive(): Archive {
  const pages = Object.entries(FAMILIES);
  return {
    elections: stock.elections,
    laws: stock.laws.map((law) => ({
      ...law,
      page: pages.find(([, { versions }]) => versions.includes(law.id))?.[0] ?? null
    }))
  };
}

/** What the main page shows: one election under several laws. */
export function getHome(): { first: First; counts: { elections: number; laws: number } } {
  const election = getElection(first.slug);
  const { slug, land, body, day } = election;
  return {
    first: {
      vote: { slug, land, body, day },
      outcome: toOutcome(election),
      runs: first.runs.map((run) => {
        const { short, draft } = LAWS.laws[run.law];
        return { ...run, short, draft, parties: run.parties as unknown as Party[] };
      })
    },
    counts: { elections: getSlugs().length, laws: Object.keys(LAWS.laws).length }
  };
}

/** What the page of a law shows: its versions side by side, and the elections held under it. */
export function getLaw(slug: string): {
  slug: string;
  family: Family;
  laws: Laws;
  elections: (Listed & { law: string })[];
} {
  const family = FAMILIES[slug];
  if (!family) error(404, slug);
  const isPart = (id: string): boolean => family.versions.includes(id.split('/')[0]);
  return {
    slug,
    family,
    laws: {
      laws: Object.fromEntries(Object.entries(LAWS.laws).filter(([id]) => isPart(id))),
      nodes: Object.fromEntries(Object.entries(LAWS.nodes).filter(([id]) => isPart(id))),
      methods: LAWS.methods
    },
    elections: getList()
      .map((listed) => ({ ...listed, law: getElection(listed.slug).law.id }))
      .filter((listed) => isPart(listed.law))
  };
}
