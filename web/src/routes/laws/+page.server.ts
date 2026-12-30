import type { PageServerLoad } from './$types';
import { getFamilies } from '#lib/elections.ts';

export const load: PageServerLoad = () => ({ families: getFamilies() });
