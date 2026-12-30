import type { EntryGenerator, PageServerLoad } from './$types';
import { getElection, getSlugs } from '#lib/elections.ts';

export const entries: EntryGenerator = () => getSlugs().map((election) => ({ election }));

export const load: PageServerLoad = ({ params }) => ({ election: getElection(params.election) });
