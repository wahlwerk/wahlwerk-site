/** Elections and laws in their order: by country, and in it the whole country before its parts. */
import { TEXTS, type Language } from './language.ts';

/** The second part of an id where it means a whole country. */
const WHOLE = ['union', 'bund'];

/** Whether an id, such as that of a body, belongs to a whole country and not to a part of it. */
export function isWhole(key: string): boolean {
  return WHOLE.includes(key.split('.')[1]);
}

export interface Region<Item> {
  /** The country and its part, as in the id of a body or a law: `de.st`. */
  key: string;
  name: string;
  /** Its name where the country is not said beside it. */
  label: string;
  items: Item[];
}
export interface Country<Item> {
  key: string;
  name: string;
  regions: Region<Item>[];
}

function getText(texts: Record<string, string>, key: string): string {
  if (!(key in texts)) throw new Error(`no text for ${key}`);
  return texts[key];
}

/** Put items in groups by the id of their body or law, such as `de.st.landtag`. In a group they keep
 *  their order. */
export function groupByRegion<Item>(
  items: readonly Item[],
  getId: (item: Item) => string,
  language: Language
): Country<Item>[] {
  const { countries, regions } = TEXTS[language];
  const compare = (one: string, other: string): number => one.localeCompare(other, language);

  const groups = new Map<string, Item[]>();
  for (const item of items) {
    const key = getId(item).split('.', 2).join('.');
    groups.set(key, [...(groups.get(key) ?? []), item]);
  }
  const all = [...groups].map(([key, its]) => {
    const name = getText(regions, key);
    const country = getText(countries, key.split('.')[0]);
    return { key, name, label: `${country}, ${name}`, items: its };
  });
  return [...new Set(all.map(({ key }) => key.split('.')[0]))]
    .map((key) => ({
      key,
      name: getText(countries, key),
      regions: all
        .filter((region) => region.key.split('.')[0] === key)
        .sort(
          (one, other) =>
            Number(isWhole(other.key)) - Number(isWhole(one.key)) || compare(one.name, other.name)
        )
    }))
    .sort((one, other) => compare(one.name, other.name));
}
