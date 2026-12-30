import type { EntryGenerator, PageServerLoad } from './$types';
import { getFamilies, getLaw } from '#lib/elections.ts';

export const entries: EntryGenerator = () => getFamilies().map(({ slug }) => ({ law: slug }));

export const load: PageServerLoad = ({ params }) => getLaw(params.law);
