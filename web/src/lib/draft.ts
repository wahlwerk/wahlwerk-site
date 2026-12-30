/** Changing a law: what can be done to a draft, what differs from the law, and its address. */
import type { Draft, Entry, Laws, Node, SettingValue } from './types.ts';

/** A place in a draft: the list a step stands in, and where. */
interface Place {
  list: Entry[];
  at: number;
  phase: string;
  /** The loop it stands in. */
  loop: Entry | null;
}

export type Change =
  | { kind: 'off' | 'on' | 'add' | 'move'; key: string }
  | { kind: 'set'; key: string; name: string; value: SettingValue; before: SettingValue };

export function copy(draft: Draft): Draft {
  return JSON.parse(JSON.stringify(draft)) as Draft;
}

/** Every step of a draft, those inside a loop included. */
export function getEntries(draft: Draft): Entry[] {
  return draft.flatMap((part) => part.steps.flatMap((entry) => [entry, ...(entry.block ?? [])]));
}

/** Whether a step works on votes that were not published for an election. */
export function isGiven(node: Node, winners: 'counted' | 'given'): boolean {
  return winners === 'given' && node.section === 'erststimme';
}

/** A draft as it runs on an election: without the steps whose votes were not published. */
export function prepare(draft: Draft, laws: Laws, winners: 'counted' | 'given'): Draft {
  const its = copy(draft);
  for (const entry of getEntries(its)) {
    if (isGiven(laws.nodes[entry.id], winners)) entry.off = true;
  }
  return its;
}

// ------------------------------------------------------------------
// Changes in one click
// ------------------------------------------------------------------
export const QUICK = ['no_threshold', 'low_threshold', 'no_levelling', 'd_hondt', 'sainte_lague'] as const;
export type Quick = (typeof QUICK)[number];

/** What a quick change sets, as [key, name of the setting or 'off', value]. */
function getQuick(draft: Draft, nodes: Laws['nodes'], quick: Quick): [Entry, string, SettingValue][] {
  const entries = getEntries(draft);
  if (quick === 'no_threshold' || quick === 'low_threshold') {
    return entries
      .filter((its) => nodes[its.id].kind.startsWith('ApplyThreshold'))
      .map((its) => [its, 'share', quick === 'no_threshold' ? 0 : 3]);
  }
  if (quick === 'no_levelling') {
    // this rule forms the chamber of its first round too, so it stays and may add nothing
    return entries
      .filter((its) => its.block)
      .map((its) =>
        nodes[its.id].kind === 'RaiseUntilBalanced' ? [its, 'limit', 0] : [its, 'off', true]
      );
  }
  return entries
    .filter((its) => nodes[its.id].kind === 'ApportionSeats')
    .map((its) => [its, 'method', quick]);
}

function getOwn(entry: Entry, nodes: Laws['nodes'], name: string): SettingValue {
  return nodes[entry.id].settings.find((setting) => setting.name === name)?.value ?? null;
}

/** Whether a quick change is made: 'law' where the law itself says so already, and 'none'
 *  where the law has no rule that it could change. */
export function getQuickState(
  draft: Draft,
  nodes: Laws['nodes'],
  quick: Quick
): 'on' | 'off' | 'law' | 'none' {
  const parts = getQuick(draft, nodes, quick);
  if (!parts.length) return 'none';
  const isSet = parts.every(([entry, name, value]) =>
    name === 'off' ? entry.off : (entry.set[name] ?? getOwn(entry, nodes, name)) === value
  );
  if (!isSet) return 'off';
  const isLaw = parts.every(([entry, name, value]) =>
    name === 'off' ? false : getOwn(entry, nodes, name) === value
  );
  return isLaw ? 'law' : 'on';
}

/** Make a quick change, or take it back if it is made. */
export function toggleQuick(draft: Draft, nodes: Laws['nodes'], quick: Quick): void {
  const isOn = getQuickState(draft, nodes, quick) === 'on';
  for (const [entry, name, value] of getQuick(draft, nodes, quick)) {
    if (name === 'off') entry.off = !isOn;
    else setValue(draft, nodes, entry.key, name, isOn ? getOwn(entry, nodes, name) : value);
  }
}

export function find(draft: Draft, key: string): Place | null {
  for (const part of draft) {
    for (const [at, entry] of part.steps.entries()) {
      if (entry.key === key) return { list: part.steps, at, phase: part.phase, loop: null };
      const inside = entry.block?.findIndex((inner) => inner.key === key) ?? -1;
      if (entry.block && inside >= 0) {
        return { list: entry.block, at: inside, phase: part.phase, loop: entry };
      }
    }
  }
  return null;
}

/** Give a setting to a step and to every equal one of its law. */
export function setValue(
  draft: Draft,
  nodes: Laws['nodes'],
  key: string,
  name: string,
  value: SettingValue
): void {
  const place = find(draft, key);
  if (!place) return;
  const { same } = nodes[place.list[place.at].id];
  for (const entry of getEntries(draft)) {
    if (nodes[entry.id].same !== same) continue;
    const own = nodes[entry.id].settings.find((setting) => setting.name === name);
    if (own?.value === value) delete entry.set[name];
    else entry.set[name] = value;
  }
}

/** Put a step of any law after another one, and return its key. */
export function insert(draft: Draft, laws: Laws, after: string, id: string): string | null {
  const place = find(draft, after);
  if (!place) return null;
  const taken = new Set(getEntries(draft).map((entry) => entry.key));
  let number = 1;
  while (taken.has(`${id}+${number}`)) number += 1;
  const key = `${id}+${number}`;
  const source = find(laws.laws[id.split('/')[0]].draft, id);
  if (!source) return null;
  const entry = copy([{ phase: '', steps: [source.list[source.at]] }])[0].steps[0];
  entry.key = key;
  for (const [at, inner] of (entry.block ?? []).entries()) inner.key = `${key}.${at}`;
  place.list.splice(place.at + 1, 0, entry);
  return key;
}

/** The steps of all laws that could stand after a place, each once. */
export function getFitting(
  laws: Laws,
  phase: string,
  isInLoop: boolean,
  known: ReadonlySet<string>
): Node[] {
  const found = new Map<string, Node>();
  const loops = new Set(
    Object.values(laws.laws)
      .flatMap((law) => getEntries(law.draft))
      .filter((entry) => entry.block)
      .map((entry) => entry.id)
  );
  for (const node of Object.values(laws.nodes)) {
    if ((isInLoop && loops.has(node.id)) || !node.phases.includes(phase)) continue;
    if (!node.reads.every((fact) => known.has(fact))) continue;
    const look = JSON.stringify([node.kind, node.settings, node.writes, node.reads]);
    if (!found.has(look)) found.set(look, node);
  }
  return [...found.values()];
}

/** What differs from the law. Of steps in another order as few as possible are named. */
export function getChanges(base: Draft, draft: Draft, nodes: Laws['nodes']): Change[] {
  const before = new Map(getEntries(base).map((entry) => [entry.key, entry]));
  const changes: Change[] = [];
  const told = new Set<string>();
  const moved = new Set(
    draft.flatMap((part, at) => [
      ...getMoved(base[at].steps, part.steps),
      ...part.steps.flatMap((entry) => {
        const its = before.get(entry.key)?.block;
        return its && entry.block ? getMoved(its, entry.block) : [];
      })
    ])
  );
  for (const entry of getEntries(draft)) {
    const { key, id } = entry;
    const old = before.get(key);
    const isInside = !old && /\+\d+\.\d+$/.test(key);
    if (!old && !isInside) changes.push({ kind: 'add', key });
    if (entry.off !== (old?.off ?? false)) changes.push({ kind: entry.off ? 'off' : 'on', key });
    if (moved.has(key)) changes.push({ kind: 'move', key });
    for (const [name, value] of Object.entries(entry.set)) {
      const same = `${nodes[id].same} ${name}`;
      if (told.has(same)) continue; // equal steps are set together
      told.add(same);
      const setting = nodes[id].settings.find((its) => its.name === name);
      changes.push({ kind: 'set', key, name, value, before: setting?.value ?? null });
    }
  }
  return changes;
}

/** The steps that have to be moved to get from one order to the other. */
function getMoved(before: Entry[], after: Entry[]): string[] {
  const order = new Map(before.map((entry, at) => [entry.key, at]));
  const kept = after.filter((entry) => order.has(entry.key)).map((entry) => entry.key);
  const places = kept.map((key) => order.get(key) as number);
  // the longest run of steps that still stand in their order did not move
  const best: number[][] = [];
  for (const [at, place] of places.entries()) {
    const longest = best
      .filter((_, other) => places[other] < place)
      .reduce<number[]>((a, b) => (b.length > a.length ? b : a), []);
    best.push([...longest, at]);
  }
  const stay = new Set(best.reduce<number[]>((a, b) => (b.length > a.length ? b : a), []));
  return kept.filter((_, at) => !stay.has(at));
}

// ------------------------------------------------------------------
// The address
// ------------------------------------------------------------------
type Short = [id: string, off: 0 | 1, set: Record<string, SettingValue>, block: Short[] | null];

/** A changed law as a piece of an address, so that it can be sent. */
export function write(law: string, draft: Draft): string {
  const shorten = (entry: Entry): Short => [
    entry.key.replace(`${law}/`, ''),
    entry.off ? 1 : 0,
    entry.set,
    entry.block?.map(shorten) ?? null
  ];
  const text = JSON.stringify([law, draft.map((part) => part.steps.map(shorten))]);
  return btoa(text).replaceAll('+', '-').replaceAll('/', '_').replaceAll('=', '');
}

/** The law and the draft of an address. One that does not fit the laws on record is null. */
export function read(text: string, laws: Laws): { law: string; draft: Draft } | null {
  try {
    const [law, parts] = JSON.parse(atob(text.replaceAll('-', '+').replaceAll('_', '/'))) as [
      string,
      Short[][]
    ];
    const lengthen = ([short, off, set, block]: Short, inside?: string): Entry => {
      const key = short.includes('/') ? short : `${law}/${short}`;
      const id = inside ?? key.replace(/\+\d+$/, '');
      const node = laws.nodes[id];
      const isKnown = Object.keys(set).every((name) =>
        node.settings.some((setting) => setting.name === name)
      );
      if (!isKnown) throw new Error('a setting the step does not have');
      return {
        id,
        key,
        off: off === 1,
        set,
        block:
          block?.map((inner) =>
            lengthen(inner, inner[0].replace(/\+\d+/, '').replace(/^(?!.*\/)/, `${law}/`))
          ) ?? null
      };
    };
    const phases = laws.laws[law].draft;
    if (parts.length !== phases.length) return null;
    return {
      law,
      draft: phases.map((part, at) => ({
        phase: part.phase,
        steps: parts[at].map((entry) => lengthen(entry))
      }))
    };
  } catch {
    return null; // cut off, or from another version of the site; the page says so
  }
}
