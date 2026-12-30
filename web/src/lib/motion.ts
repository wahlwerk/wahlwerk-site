/** Seats that go to their new places in one calm movement. */

/** How long it takes, in ms, by the clock and not by the number of frames. */
const LENGTH = 420;
/** A page that needs longer than this for a frame, in ms, shows fewer than 24 in a second. */
const SLOW = 42;

export interface Place {
  x: number;
  y: number;
}

/** Where every seat of a drawing stands, by its id, in px from the middle of the drawing. */
export function getPlaces(svg: SVGSVGElement): { places: Map<string, Place>; scale: number } {
  const { width, height } = svg.viewBox.baseVal;
  const box = svg.getBoundingClientRect();
  const scale = Math.min(box.width / width, box.height / height) || 1;
  const places = new Map<string, Place>();
  for (const seat of svg.querySelectorAll('circle')) {
    const x = (seat.cx.baseVal.value - width / 2) * scale;
    places.set(seat.id, { x, y: (seat.cy.baseVal.value - height / 2) * scale });
  }
  return { places, scale };
}

/**
 * Let the seats of a new drawing come from where they stood in the one before.
 *
 * It ends at once by the function it returns, by a pointer that is pressed anywhere, and where
 * the page cannot keep up. `seen` is told where every seat is seen, so that the next movement
 * starts from there.
 */
export function glide(
  svg: SVGSVGElement,
  from: ReadonlyMap<string, Place>,
  seen: Map<string, Place>
): () => void {
  const { places, scale } = getPlaces(svg);
  const line = svg.querySelector<SVGElement>('.dimension');
  const seats = [...svg.querySelectorAll('circle')].map((seat) => {
    const to = places.get(seat.id) as Place;
    return { seat, to, old: from.get(seat.id) ?? null };
  });
  const isStill = seats.every(
    ({ to, old }) => old && Math.hypot(old.x - to.x, old.y - to.y) < 0.5
  );
  let frame = 0;
  let start: number | null = null;
  let last = 0;
  let slow = 0;

  function show(part: number): void {
    // fast at first, and slower towards the end
    const left = (1 - part) ** 3;
    for (const { seat, to, old } of seats) {
      if (!old) {
        seat.style.fillOpacity = seat.style.strokeOpacity = part < 1 ? String(1 - left) : '';
        continue;
      }
      const [x, y] = [(old.x - to.x) * left, (old.y - to.y) * left];
      seat.style.translate = part < 1 ? `${x / scale}px ${y / scale}px` : '';
      seen.set(seat.id, { x: to.x + x, y: to.y + y });
    }
    if (line) line.style.opacity = part < 1 ? String(1 - left) : '';
  }
  function end(): void {
    cancelAnimationFrame(frame);
    removeEventListener('pointerdown', end, true);
    show(1);
  }
  function next(now: number): void {
    start ??= now;
    if (last && now - last > SLOW) slow += 1;
    last = now;
    const part = Math.min(1, (now - start) / LENGTH);
    if (part === 1 || slow > 1) {
      end();
      return;
    }
    show(part);
    frame = requestAnimationFrame(next);
  }

  seen.clear();
  for (const { seat, to } of seats) seen.set(seat.id, to);
  if (!from.size || isStill || matchMedia('(prefers-reduced-motion: reduce)').matches) {
    return () => {};
  }
  show(0);
  addEventListener('pointerdown', end, true);
  frame = requestAnimationFrame(next);
  return end;
}
