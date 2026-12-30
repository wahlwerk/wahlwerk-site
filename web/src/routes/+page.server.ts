import type { PageServerLoad } from './$types';
import { FIRST, getElection } from '#lib/elections.ts';

export const load: PageServerLoad = () => ({ election: getElection(FIRST) });
