/** Pointing at a party: its votes, its seats and its numbers stay, and all others step back.
 *
 *  What belongs to a party carries its id in `data-party`; in a drawing it is the group of its seats.
 *  A button that only names a party carries it in `data-names`: it points too, but never fades. */

const SEATS = 'party-';
/** Between two seats there is a gap, in which nothing should flicker. */
const WAIT = 150;

function getParty(target: EventTarget | null): string | null {
  if (!(target instanceof Element)) return null;
  const its = target.closest<HTMLElement | SVGElement>(
    `[data-party], [data-names], g[id^="${SEATS}"]`
  );
  return its?.dataset.party || its?.dataset.names || its?.id.slice(SEATS.length) || null;
}

/** Let everything in an element answer to the party that is pointed at. */
export function pointAtParty(root: HTMLElement): () => void {
  // one rule for the page, so that a drawing that arrives meanwhile follows it as well
  const rule = document.createElement('style');
  document.head.append(rule);
  let shown: string | null = null;
  let timer: ReturnType<typeof setTimeout> | undefined;

  function show(party: string | null): void {
    clearTimeout(timer);
    if (party === shown) return;
    shown = party;
    const name = party && CSS.escape(party);
    rule.textContent = name
      ? `[data-party]:not([data-party="${name}"]), g[id^="${SEATS}"]:not(#${SEATS}${name}) { opacity: 0.2; }`
      : '';
  }
  function enter(event: PointerEvent): void {
    if (event.pointerType === 'touch') return;
    const party = getParty(event.target);
    if (party) show(party);
    else {
      clearTimeout(timer);
      timer = setTimeout(() => show(null), WAIT);
    }
  }
  function leave(event: PointerEvent): void {
    if (event.pointerType !== 'touch') show(null);
  }
  /** A finger does not hover: a tap points, and the next one elsewhere lets go. */
  function tap(event: PointerEvent): void {
    if (event.pointerType !== 'touch') return;
    const isButton = event.target instanceof Element && event.target.closest('button');
    show(isButton ? null : getParty(event.target));
  }
  root.addEventListener('pointerover', enter);
  root.addEventListener('pointerleave', leave);
  document.addEventListener('pointerdown', tap);
  return () => {
    root.removeEventListener('pointerover', enter);
    root.removeEventListener('pointerleave', leave);
    document.removeEventListener('pointerdown', tap);
    clearTimeout(timer);
    rule.remove();
  };
}
