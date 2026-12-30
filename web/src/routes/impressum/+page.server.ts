import type { PageServerLoad } from './$types';
import { getArchive } from '#lib/elections.ts';

/** Everyone who published a result of the archive, once each, by name. */
export const load: PageServerLoad = () => {
  const sources = new Map(
    getArchive().elections.map(({ source }) => [source.publisher, source] as const)
  );
  return { sources: [...sources.values()].sort((a, b) => a.publisher.localeCompare(b.publisher)) };
};
