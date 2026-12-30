import type { PageServerLoad } from './$types';
import { getArchive } from '#lib/elections.ts';

export const load: PageServerLoad = () => ({ archive: getArchive() });
