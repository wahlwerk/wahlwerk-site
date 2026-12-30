import type { Handle } from '@sveltejs/kit/hooks';
import { getLanguage } from '#lib/language.ts';

/** Write the language of the page into its `<html lang>`. */
export const handle: Handle = ({ event, resolve }) =>
  resolve(event, {
    transformPageChunk: ({ html }) => html.replace('%lang%', getLanguage(event.route.id ?? event.url.pathname))
  });
