/** What a page says about elections and steps, in the language of the page. */
import { cite, fill, TEXTS, type Language } from './language.ts';
import type { Outcome, SettingValue, StepEntry, Vote } from './types.ts';

/** A text by a key that comes from the data. The build has checked that it is there. */
function look<Value>(part: Record<string, Value>, key: string): Value {
  const value = part[key];
  if (value === undefined) throw new Error(`no text for ${key}`);
  return value;
}

export function getDay(day: string, language: Language): string {
  const text = new Intl.DateTimeFormat(language === 'de' ? 'de-DE' : 'en-GB', {
    dateStyle: 'long',
    timeZone: 'UTC'
  }).format(new Date(day));
  // the day stays with its month at the end of a line
  return text.replace(' ', '\u00a0');
}

export function getTitle(vote: Vote, language: Language): string {
  return `${look(TEXTS[language].bodies, vote.body)}, ${getDay(vote.day, language)}`;
}

/** The words for the kind of unit in which one person each is elected. */
export function getUnitWords(
  unit: string,
  language: Language
): (typeof TEXTS)[Language]['units']['wahlkreis'] {
  return look(TEXTS[language].units, unit);
}

/** Whether a law gives seats by votes, and so can have lists, overhang and levelling. */
export function hasSeatsByVotes(outcome: Outcome): boolean {
  return Object.values(outcome.seats).some((origin) => origin.owed !== null);
}

export function getPhase(phase: string, language: Language): string {
  return look(TEXTS[language].phases, phase);
}

/** The title of a step, by the key of its text. */
export function getStepTitle(text: string, language: Language): string {
  return look(TEXTS[language].steps as Record<string, { title: string }>, text).title;
}

/** What a step did, with its numbers. It holds markup of our own; names are escaped. */
export function getStepText(entry: StepEntry, language: Language): string {
  const format = new Intl.NumberFormat(language);
  const values = Object.fromEntries(
    Object.entries(entry.values)
      .filter(([, value]) => value !== null)
      .map(([name, value]) => {
        if (typeof value === 'number') return [name, format.format(value)];
        const word = name === 'method' ? getMethod(String(value), language) : String(value);
        return [name, word.replace(/[&<>]/g, (sign) => `&#${sign.charCodeAt(0)};`)];
      })
  );
  const { text } = look(TEXTS[language].steps as Record<string, { text: string }>, entry.text);
  return fill(text, values);
}

export function getMethod(method: string, language: Language): string {
  return look(TEXTS[language].methods, method);
}

export function getRule(kind: string, language: Language): string {
  return look(TEXTS[language].rules, kind);
}

export function getFact(fact: string, language: Language): string {
  return look(TEXTS[language].facts, fact);
}

export function getSetting(name: string, language: Language): string {
  return look(TEXTS[language].settings, name);
}

/** The value of a setting in words. */
export function getValue(name: string, value: SettingValue, language: Language): string {
  const texts = TEXTS[language].change;
  if (value === null) return texts.none;
  if (typeof value === 'boolean') return value ? texts.yes : texts.no;
  if (typeof value === 'string') return getMethod(value, language);
  const number = new Intl.NumberFormat(language).format(value);
  return name === 'share' ? `${number}\u00a0%` : number;
}

/** A provision with the law it stands in. One that ends in the year of a statute names its own:
 *  s. 1 (1) PCA 1986 stands in another Act than the law that cites it. */
export function getProvision(provision: string | null, law: string, language: Language): string {
  if (!provision) return law;
  const form = cite(provision, language);
  return / \d{4}$/.test(provision) ? form : `${form} ${law}`;
}

/** From when until when a law held. */
export function getPeriod(
  law: { from: string | null; until: string | null },
  language: Language
): string {
  const texts = TEXTS[language].laws;
  const parts = [
    law.from && fill(texts.from, { day: getDay(law.from, language) }),
    law.until && fill(texts.until, { day: getDay(law.until, language) })
  ].filter(Boolean);
  return parts.join(' ') || texts.no_dates;
}
