import type { PageServerLoad } from './$types';
import { getStudy } from '#lib/elections.ts';

export const load: PageServerLoad = () => getStudy();
