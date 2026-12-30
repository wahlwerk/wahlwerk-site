import type { PageServerLoad } from './$types';
import { getHome } from '#lib/elections.ts';

export const load: PageServerLoad = () => getHome();
