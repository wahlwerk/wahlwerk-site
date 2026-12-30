/** The languages of the site. English stands at the root, every other one in its folder. */
import de from '#texts/de.json';
import en from '#texts/en.json';

export type Language = 'en' | 'de';
export type Texts = typeof en;

/** A language that lacks a text does not pass the type check. */
export const TEXTS: Record<Language, Texts> = { en, de };

/** The language of a route or an address: German where it has the folder `de`. */
export function getLanguage(path: string): Language {
  return path.split('/').includes('de') ? 'de' : 'en';
}

/** Fill the `{places}` of a text. A place without a value is an error, never a blank. */
export function fill(text: string, values: Record<string, string>): string {
  return text.replace(/\{(\w+)\}/g, (_, name: string) => {
    const value = values[name];
    if (value === undefined) throw new Error(`no value for {${name}} in "${text}"`);
    return value;
  });
}

/** A provision in the form of the language: Sec. 31, 32 and §§ 31, 32. */
export function cite(provision: string, language: Language): string {
  if (language === 'en') return provision;
  return provision
    .replace(/Sec\. (?=\d+\w*(, | to )\d)/g, '§§ ')
    .replaceAll('Sec. ', '§ ')
    .replaceAll(' to ', ' bis ');
}
