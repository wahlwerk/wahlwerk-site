import type { PageServerLoad } from './$types';
import { getList } from '#lib/elections.ts';

export const load: PageServerLoad = () => ({ elections: getList() });
