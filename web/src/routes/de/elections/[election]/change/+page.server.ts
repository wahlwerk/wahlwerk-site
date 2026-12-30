import type { EntryGenerator, PageServerLoad } from './$types';
import { getChange, getSlugs } from '#lib/elections.ts';

export const entries: EntryGenerator = () => getSlugs().map((election) => ({ election }));

export const load: PageServerLoad = ({ params }) => getChange(params.election);
