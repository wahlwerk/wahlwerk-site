import type { EntryGenerator, PageServerLoad } from './$types';
import { getSlugs, getWalk } from '#lib/elections.ts';

export const entries: EntryGenerator = () => getSlugs().map((election) => ({ election }));

export const load: PageServerLoad = ({ params }) => getWalk(params.election);
