/** The shape of the files `build.py` writes and of what `workbench.py` answers. */

export interface Party {
  id: string;
  name: string;
  /** The colour on light and on dark paper. */
  colors: [string, string];
  /** Its seats in the chamber that is formed. */
  seats: number;
  /** Its share of all seats, in per cent. */
  part: number;
}

/** A unit that was won. All but the unit is null where only the winners are on record. */
export interface Won {
  unit: string;
  votes: number | null;
  lead: number | null;
  /** Votes and lead in per cent of the valid votes there. */
  share: number | null;
  margin: number | null;
  /** Whether more than half voted for the winner. */
  has_majority: boolean | null;
}

/** The votes for persons in every unit of an election. */
export interface Districts {
  names: Record<string, string>;
  /** The names of the units that are known by a name and not by a number. */
  places: Record<string, string>;
  colors: Record<string, [string, string]>;
  units: Record<string, { valid: number; rows: [option: string, votes: number, share: number][] }>;
}

/** How the seats of a party came about, in the order in which they are drawn. */
export interface Origin {
  won: Won[];
  /** The unit of a list, '' for one of the whole Land, and the seats from it. */
  lists: [unit: string, seats: number][];
  /** Seats by votes before any overhang, the overhang, and what was added to level it. All
   *  three are null under a law that owes no seats by votes. */
  owed: number | null;
  overhang: number | null;
  levelling: number | null;
}

export type Plan = 'semicircle' | 'horseshoe' | 'circle' | 'opposing_benches' | 'classroom';

export type MajorityKind = 'half' | 'three_fifths' | 'two_thirds';

export interface Majority {
  needed: number;
  /** The groups of parties that reach it and need each of their members. */
  groups: string[][];
}

export type Column =
  | 'votes'
  | 'share'
  | 'won'
  | 'entitlement'
  | 'seats_list'
  | 'overhang'
  | 'given'
  | 'part';

/** The seats of a party after a step, and how many of them are given: won, or filled from a list.
 *  Under null stand the members without a party, as given, and the seats still open. */
export type StepSeats = [party: string | null, seats: number, given: number];

/** What is known of a party after a step. A column that is missing is not known yet. */
export type Row = Partial<Record<Column, number>>;

/** A fact as the engine holds it. */
export interface FactValue {
  type: string;
  /** How many entries a collection has. */
  entries: number | null;
  code: string;
}

export interface StepEntry {
  /** The key of its texts. */
  text: string;
  kind: string;
  phase: string;
  provision: string | null;
  round: number | null;
  /** Rounds of a long loop before this one that are not listed. */
  left_out: number;
  /** Not known before the step that sets it. */
  size: number | null;
  seats: StepSeats[];
  /** The seats each kind of majority needs in the chamber as it stands then. */
  needed: Record<MajorityKind, number> | null;
  changed: Column[];
  rows: Record<string, Row>;
  /** Numbers and names for the places in its text. */
  values: Record<string, number | string | null>;
  writes: string[];
  /** The entry of the trace as code, with all it wrote. */
  entry: string;
  facts: Record<string, FactValue>;
  /** Which table of the lists stands after it. */
  lists: number | null;
}

/** Something a law asks for that the votes do not have, and what stands in for it. */
export interface Assumption {
  kind: 'vote' | 'unit' | 'whole' | 'lists' | 'invalid' | 'size';
  asked: string;
  used: string | null;
}

/** What a run shows: of the election as it was, or under a changed law. */
export interface Result {
  size: number;
  parties: Party[];
  /** Members without a party. */
  independent: number;
  /** What the law asks for and the votes do not have. */
  assumed: Assumption[];
  steps: StepEntry[];
  /** Party, then the unit of its list, then seats. The unit of a list for the whole is ''. */
  lists: Record<string, Record<string, number>>[];
  seats: Record<string, Origin>;
  majorities: Record<MajorityKind, Majority>;
  /** From this step on the parties without seats are out. Null without a threshold. */
  threshold: number | null;
}

/** What is compared of a run: all of it but the way there. */
export interface Outcome
  extends Pick<Result, 'size' | 'parties' | 'independent' | 'assumed' | 'seats' | 'majorities'> {
  /** The share of the votes of each party, in per cent. */
  shares: Record<string, number>;
}

/** An election with its published result, as the page to try laws needs it. */
export interface Case extends Vote {
  law: { id: string; short: string };
  winners: 'counted' | 'given';
  unit: string;
  places: Record<string, string>;
  source: { publisher: string; url: string };
  government: Government | null;
  /** How the seats stand when the page opens. */
  plan: Plan;
  /** The laws that can be run on it, its own first. */
  offered: string[];
  outcome: Outcome;
}

/** The parties of the first government after an election, and where it was read. */
export interface Government {
  parties: string[];
  url: string;
  publisher: string;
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
  /** The seats as they were published. */
  official: Record<string, number>;
  plan: Plan;
  /** The chamber as it fills, each drawing once, and for every step the place of its own. */
  drawings: string[];
  drawn: number[];
  /** The chamber for the list of all elections. */
  formed: string;
  government: Government | null;
  /** Whether the winners of the units are worked out or given. */
  winners: 'counted' | 'given';
  /** The kind of unit in which one person each is elected: a Wahlkreis, a constituency. */
  unit: string;
  /** The names of the units that have lists, empty where there are none. */
  places: Record<string, string>;
  built: string;
}

/** An election whose steps can be shown, and the laws that can be run on it. */
export interface Choice extends Vote {
  offered: string[];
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
  /** Whether it finds the winners of the units, which some records only name. */
  is_for_persons: boolean;
  phases: string[];
  settings: Setting[];
  /** The first equal step of its law; equal steps are set together. */
  same: string;
  reads: string[];
  writes: string[];
}

/** A version of a law. */
export interface LawEntry {
  short: string;
  title: string;
  version: string;
  source: string;
  from: string | null;
  until: string | null;
  docs: string;
  draft: Draft;
}

/** The versions of one law, step beside step. */
export interface Family {
  versions: string[];
  rows: { phase: string; inside: boolean; steps: (string | null)[]; differs: boolean }[];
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
  laws: Record<string, LawEntry>;
  nodes: Record<string, Node>;
  methods: string[];
}

/** The election of the main page under several laws, its own first. */
export interface First {
  vote: Vote;
  outcome: Outcome;
  runs: {
    law: string;
    short: string;
    draft: Draft;
    size: number;
    parties: Party[];
    independent: number;
    drawing: string;
  }[];
}

/** A vote in a chamber, as far as the page of the archive names it. */
export interface DivisionEntry {
  day: string;
  /** What was decided, as the key of its law: `election-of-head-of-government`. */
  matter: string;
  /** Its subject in the words of the chamber. */
  subject: string;
}

/** An election of the archive with what is on record for it. Its votes always are. */
export interface ArchiveEntry {
  body: string;
  day: string;
  /** Its page, where the site works out its seats and they equal the published ones. */
  slug: string | null;
  /** The law of the engine that was in force on its day, by its short name or else its title. */
  law: { id: string; short: string } | null;
  source: { publisher: string; url: string };
  /** Whether the published seats are on record. */
  published: boolean;
  /** Whether it is on record who held each seat during the term. */
  members: boolean;
  /** The votes of the chamber it formed. */
  divisions: DivisionEntry[];
}

/** A law an election is held under, and when it was in force. A day of `null` is not on record. */
export interface LawSpan {
  id: string;
  short: string;
  body: string;
  from: string | null;
  until: string | null;
  /** The last part of the address of its page, where it has one. */
  page: string | null;
}

export interface Archive {
  elections: ArchiveEntry[];
  laws: LawSpan[];
}
