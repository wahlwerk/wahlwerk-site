/** The shape of the files `build.py` writes to `src/data/elections/`. */

export interface Party {
  id: string;
  name: string;
  /** The colour on light and on dark paper. */
  colors: [string, string];
  /** Its seats in the chamber that is formed. */
  seats: number;
}

/** What is known of a party after a step. A column that is missing is not known yet. */
export type Row = Partial<Record<Column, number>>;

export type Column =
  | 'votes'
  | 'share'
  | 'won'
  | 'entitlement'
  | 'seats_list'
  | 'overhang';

export interface StepEntry {
  /** The key of its texts. */
  text: string;
  kind: string;
  phase: string;
  provision: string;
  round: number | null;
  size: number;
  changed: Column[];
  rows: Record<string, Row>;
  /** Numbers and names for the places in its text. */
  values: Record<string, number | string>;
  writes: string[];
}

export interface Election {
  slug: string;
  day: string;
  law: { id: string; short: string; docs: string };
  source: { publisher: string; url: string; licence: string };
  parties: Party[];
  steps: StepEntry[];
  /** One drawing per size of the chamber, and the one with the parties. */
  drawings: Record<string, string>;
  /** From this step on the parties without seats are out. */
  threshold: number;
  built: string;
}
