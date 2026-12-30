/** The shape of the files `build.py` writes and of what `workbench.py` answers. */

export interface Party {
  id: string;
  name: string;
  /** The colour on light and on dark paper. */
  colors: [string, string];
  /** Its seats in the chamber that is formed. */
  seats: number;
}

export type Column =
  | 'votes'
  | 'share'
  | 'won'
  | 'entitlement'
  | 'seats_list'
  | 'overhang';

/** What is known of a party after a step. A column that is missing is not known yet. */
export type Row = Partial<Record<Column, number>>;

export interface StepEntry {
  /** The key of its texts. */
  text: string;
  kind: string;
  phase: string;
  provision: string | null;
  round: number | null;
  /** Not known before the step that sets it. */
  size: number | null;
  changed: Column[];
  rows: Record<string, Row>;
  /** Numbers and names for the places in its text. */
  values: Record<string, number | string | null>;
  writes: string[];
  /** Which table of the lists stands after it. */
  lists: number | null;
}

/** What a run shows: of the election as it was, or under a changed law. */
export interface Result {
  size: number;
  parties: Party[];
  /** Members without a party. */
  independent: number;
  steps: StepEntry[];
  /** Party, then the unit of its list, then seats. The unit of a list for the whole is ''. */
  lists: Record<string, Record<string, number>>[];
  /** One drawing per size of the chamber, and the one with the parties. */
  drawings: Record<string, string>;
}

/** What says which election it is. */
export interface Vote {
  slug: string;
  land: string;
  body: string;
  day: string;
}

export interface Election extends Vote, Result {
  law: { id: string; short: string; docs: string };
  source: { publisher: string; url: string; licence: string };
  /** Whether the winners of the Wahlkreise are worked out or given. */
  winners: 'counted' | 'given';
  /** The names of the units that have lists, empty where there are none. */
  places: Record<string, string>;
  /** From this step on the parties without seats are out. */
  threshold: number;
  built: string;
}

/** An election in the list of all. */
export interface Listed extends Vote {
  size: number;
  parties: Party[];
  drawing: string;
}

export type SettingValue = number | boolean | string | null;

export interface Setting {
  name: string;
  kind: 'whole' | 'share' | 'yes' | 'method';
  value: SettingValue;
  /** Whether the law can do without it. */
  optional: boolean;
}

/** A step as a law has it. */
export interface Node {
  id: string;
  kind: string;
  text: string;
  provision: string | null;
  law: string;
  section: string | null;
  phases: string[];
  settings: Setting[];
  /** The first equal step of its law; equal steps are set together. */
  same: string;
  reads: string[];
  writes: string[];
}

/** A step in a draft. */
export interface Entry {
  id: string;
  key: string;
  off: boolean;
  set: Record<string, SettingValue>;
  block: Entry[] | null;
}

export interface Part {
  phase: string;
  steps: Entry[];
}

/** A law as it is being changed. */
export type Draft = Part[];

export interface Missing {
  fact: string | null;
  why: 'off' | 'later' | 'blocked' | 'none' | 'empty';
  /** The step that would give it. */
  by: string | null;
}

export interface Answer {
  problems: { key: string | null; missing: Missing[] }[];
  /** The facts known before each step. */
  before: Record<string, string[]>;
  result: Result | null;
  error: { kind: 'tie' | 'stopped' | 'endless'; message: string } | null;
}

export interface Laws {
  laws: Record<string, { short: string; draft: Draft }>;
  nodes: Record<string, Node>;
  methods: string[];
}
