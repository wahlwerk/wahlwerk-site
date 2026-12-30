<!-- A chamber drawn by the engine, whose seats can be chosen with the pointer or the arrow keys.
     The page changes how a seat looks, never where it stands. When a new drawing puts the same
     seats elsewhere, they go there in one movement. -->
<script lang="ts">
  import { glide, type Place } from '#lib/motion.ts';
  import type { Group, Pick } from '#lib/seats.ts';

  let {
    drawing,
    label,
    election = '',
    group = () => 'first',
    isTwoTone = false,
    isSecondSmall = false,
    raised = [],
    picked = null,
    can = () => true,
    pick
  }: {
    drawing: string;
    label: string;
    /** Seats of two elections are not the same ones, so between them nothing moves. */
    election?: string;
    /** The group of a seat; it says how the seat looks. */
    group?: (pick: Pick, all: number) => Group;
    /** Whether the groups have colours of their own in place of those of the parties. */
    isTwoTone?: boolean;
    /** Whether the seats of the second group are only smaller, in the colour they have. */
    isSecondSmall?: boolean;
    /** The parties that are put together. Their seats stand on one ground; where each party is
     *  one shape, theirs are lifted and stand a little apart from the others. */
    raised?: readonly string[];
    picked?: Pick | null;
    /** Whether something is known of a seat, so that it can be chosen. */
    can?: (pick: Pick) => boolean;
    /** Takes the chosen seat, or null when it is let go. */
    pick?: (pick: Pick | null) => void;
  } = $props();

  let box = $state<HTMLElement>();

  /** How far the ground of a group reaches around a seat, in radii of the seat. Two seats stand
   *  2.5 radii apart, so the grounds of neighbours overlap. */
  const REACH = 1.5;
  /** How far the edge of the ground is smoothed, in radii of a seat: the dents between two
   *  neighbours fill up, and a gap as wide as a seat stays open. */
  const SMOOTH = 0.85;
  const SVG = 'http://www.w3.org/2000/svg';
  let count = 0;

  /** An element of a drawing with its attributes. */
  function make(name: string, attributes: Record<string, string>): SVGElement {
    const element = document.createElementNS(SVG, name);
    for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
    return element;
  }

  /** One shape under some seats of the drawing, with a smooth outline. It replaces the one before.
   *  A disc lies under every seat; blurred and cut off at half its strength, the discs of
   *  neighbours run into one shape that follows the seats, also around a bend. */
  function layGround(seats: SVGCircleElement[]): void {
    box?.querySelector('g.ground')?.remove();
    const first = box?.querySelector('g[id^="party-"]');
    if (!seats.length || !first) return;
    const radius = seats[0].r.baseVal.value;
    const id = `ground-${(count += 1)}`;
    const filter = make('filter', { id, x: '-20%', y: '-20%', width: '140%', height: '140%' });
    filter.append(
      make('feGaussianBlur', { in: 'SourceGraphic', stdDeviation: String(radius * SMOOTH) }),
      // the colour stays; only where the blur is at least half as strong is there ground
      make('feColorMatrix', { values: '1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 30 -15' }),
      make('feDropShadow', { dx: '0', dy: String(radius * 0.15), stdDeviation: String(radius * 0.35) })
    );
    const discs = make('path', {
      filter: `url(#${id})`,
      d: seats
        .map((seat) => {
          const [x, y] = [seat.cx.baseVal.value, seat.cy.baseVal.value];
          const reach = seat.r.baseVal.value * REACH;
          return `M${x - reach},${y}a${reach},${reach} 0 1,0 ${2 * reach},0a${reach},${reach} 0 1,0 ${-2 * reach},0`;
        })
        .join('')
    });
    const ground = make('g', { class: 'ground' });
    ground.append(filter, discs);
    first.before(ground);
  }

  /** How far the shapes of the parties put together move away from the others, as a part of
   *  the width of the drawing. */
  const LIFT = 0.02;

  /** The middle of what some shapes cover together. */
  function getMiddle(shapes: SVGGraphicsElement[]): [number, number] {
    const boxes = shapes.map((shape) => shape.getBBox());
    const left = Math.min(...boxes.map((its) => its.x));
    const right = Math.max(...boxes.map((its) => its.x + its.width));
    const top = Math.min(...boxes.map((its) => its.y));
    const bottom = Math.max(...boxes.map((its) => its.y + its.height));
    return [(left + right) / 2, (top + bottom) / 2];
  }

  /** Where each party is one shape: lift those of some parties, as one block, away from the
   *  middle of the chamber. The number on a shape goes with it. */
  function liftShapes(parties: readonly string[]): void {
    const svg = box?.querySelector('svg');
    const shapes = [...(svg?.querySelectorAll<SVGGElement>('g[id^="party-"]') ?? [])].filter(
      (shape) => !shape.querySelector('circle')
    );
    if (!svg || !shapes.length) return;
    const lifted = shapes.filter((shape) => parties.includes(shape.id.slice('party-'.length)));
    let move = '';
    if (lifted.length && lifted.length < shapes.length) {
      const [all, its] = [getMiddle(shapes), getMiddle(lifted)];
      const away = Math.hypot(its[0] - all[0], its[1] - all[1]);
      const far = (LIFT * svg.viewBox.baseVal.width) / (away || 1);
      move = `${(its[0] - all[0]) * far}px ${(its[1] - all[1]) * far}px`;
    }
    for (const shape of shapes) {
      const isLifted = move !== '' && lifted.includes(shape);
      shape.classList.toggle('lifted', isLifted);
      const number = svg.querySelector<SVGElement>(`text.party-on-${shape.id.slice('party-'.length)}`);
      for (const part of [shape, number]) part?.style.setProperty('translate', isLifted ? move : '');
    }
  }

  /** Every seat of the drawing in its order, with its party and its number in it. */
  function getSeats(): { circle: SVGCircleElement; party: string | null; number: number; all: number }[] {
    return [...(box?.querySelectorAll('g[id^="party-"]') ?? [])].flatMap((group) => {
      const name = group.id.slice('party-'.length);
      const circles = [...group.querySelectorAll('circle')];
      return circles.map((circle) => ({
        circle,
        party: name === 'unrecorded' ? null : name,
        number: Number(/\d+$/.exec(circle.id)?.[0]), // its place in the file can change
        all: circles.length
      }));
    });
  }

  const seen = new Map<string, Place>();
  let before = '';
  // only another drawing starts a movement: news of the chamber beside it would cut this one off
  const now = $derived(drawing);
  const its = $derived(election);
  $effect(() => {
    void now;
    const svg = box?.querySelector('svg');
    if (!svg) return;
    const from = new Map(its === before ? seen : []);
    before = its;
    return glide(svg, from, seen);
  });
  $effect(() => {
    void drawing; // a new drawing has new seats
    // the gap between two seats is half as wide as a seat's radius, and the line lies in it; it is
    // never wider than the line under the chosen page of the site
    const radius = box?.querySelector('circle')?.r.baseVal.value;
    if (radius) box?.style.setProperty('--line-width', `${Math.min(2, Math.max(1.2, 0.2 * radius))}px`);
    const front: SVGCircleElement[] = [];
    const seats = getSeats();
    for (const { circle, party, number, all } of seats) {
      const its = group({ party, number }, all);
      if (party && raised.includes(party)) front.push(circle);
      circle.classList.toggle('hollow', !isTwoTone && its === 'second' && !isSecondSmall);
      circle.classList.toggle('pale', !isTwoTone && its === 'third');
      circle.classList.toggle('back', its === 'second' && isSecondSmall);
      circle.classList.toggle('toned', isTwoTone);
      circle.classList.toggle('open', can({ party, number }));
      circle.style.setProperty(
        '--own',
        isTwoTone ? `var(--seat-${its})` : `var(--ww-party-${party ?? 'unrecorded'})`
      );
      const isPicked = picked?.party === party && picked.number === number;
      circle.classList.toggle('picked', isPicked);
      if (isPicked) circle.parentElement?.append(circle); // over its neighbours
    }
    // a ground only tells apart where some seats stand on it and others do not
    layGround(front.length < seats.length ? front : []);
    liftShapes(raised);
  });

  /** The seat under the mouse, or the next one where a finger is wider than a seat. Beside the
      seats a click lets go of the chosen one. */
  function choose(event: MouseEvent): void {
    if (!pick) return;
    const isMouse = (event as PointerEvent).pointerType === 'mouse';
    if (isMouse && !(event.target as Element).closest('circle')) {
      if (picked) pick(null);
      return;
    }
    let best: ReturnType<typeof getSeats>[number] | null = null;
    let least = Infinity;
    for (const seat of getSeats()) {
      const { left, top, width } = seat.circle.getBoundingClientRect();
      const away = Math.hypot(event.clientX - left - width / 2, event.clientY - top - width / 2);
      if (away < least && away < width + 6) {
        least = away;
        best = seat;
      }
    }
    if (best && can(best)) pick({ party: best.party, number: best.number });
    else if (picked) pick(null);
  }
  /** A click on a free place of the page lets go too. What can be used, what stands on the right
      about the seat, and text that is being marked keep it. */
  function leave(event: MouseEvent): void {
    if (!picked || !pick || !(event.target instanceof Element)) return;
    if (event.target.closest('.chamber, aside, a, button, input, select, label, summary')) return;
    if (getSelection()?.isCollapsed === false) return;
    pick(null);
  }
  function step(event: KeyboardEvent): void {
    if (event.key === 'Escape' && picked) pick?.(null);
    const by = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!by || !pick) return;
    event.preventDefault();
    const seats = getSeats().filter(can).sort((a, b) =>
      a.party === b.party ? a.number - b.number : 0
    );
    if (!seats.length) return;
    const at = seats.findIndex(
      (seat) => seat.party === picked?.party && seat.number === picked.number
    );
    const next = seats[at < 0 ? 0 : (at + by + seats.length) % seats.length];
    pick({ party: next.party, number: next.number });
  }
</script>

<svelte:window onclick={leave} />

{#if pick}
  <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
  <div class="chamber can" role="group" aria-label={label} tabindex="0" bind:this={box} onclick={choose} onkeydown={step}>
    <!-- eslint-disable-next-line svelte/no-at-html-tags -- drawn by the engine -->
    {@html drawing}
  </div>
{:else}
  <div class="chamber" role="group" aria-label={label} bind:this={box}>
    <!-- eslint-disable-next-line svelte/no-at-html-tags -- drawn by the engine -->
    {@html drawing}
  </div>
{/if}

<style>
  .chamber {
    display: flex;
    justify-content: center;
  }
  /* only a seat can be clicked, so only a seat says so */
  .can :global(circle.open) {
    cursor: pointer;
  }
  .can :global(circle.open:hover) {
    stroke: var(--ink) !important;
    stroke-width: 2px !important;
  }
  .chamber :global(svg) {
    display: block;
    /* a ground or a lifted shape may reach a little over the edge */
    overflow: visible;
    width: 100%;
    height: auto;
  }
  /* words are on the page, in its language; the number of seats stays */
  .chamber :global(.label:not(.total, .count)) {
    display: none;
  }
  .chamber :global(.dimension) {
    stroke: var(--ink) !important;
    stroke-width: var(--line-width, 2px) !important;
    stroke-linejoin: round;
    stroke-linecap: round;
  }
  /* the number of a shape stays readable where the line runs behind it */
  .chamber :global(svg:has(.count) .dimension) {
    stroke-width: 2px !important;
    /* seen on the shape of every party, the black ones too */
    filter: drop-shadow(0 0 1px var(--paper)) drop-shadow(0 0 1px var(--paper));
  }
  .chamber :global(title) {
    pointer-events: none;
  }
  .chamber :global(circle.hollow) {
    fill: var(--paper);
    stroke: var(--own) !important;
    stroke-width: 2px !important;
  }
  .chamber :global(circle.toned) {
    fill: var(--own) !important;
  }
  .chamber :global(circle.pale) {
    opacity: 0.2;
  }
  /* a seat that steps back keeps its colour and is smaller */
  .chamber :global(circle.back) {
    transform-box: fill-box;
    transform-origin: center;
    scale: 0.7;
  }
  /* the shapes of the parties put together, lifted off the page like the ground of seats */
  .chamber :global(g.lifted) {
    filter: drop-shadow(0 1px 3px color-mix(in srgb, var(--ink) 40%, transparent));
  }
  /* what the others stand on: one shape, lifted off the page by its shadow */
  .chamber :global(g.ground) {
    pointer-events: none;
  }
  .chamber :global(g.ground path) {
    /* a little off the paper in both themes: darker on light, lighter on dark */
    fill: color-mix(in srgb, var(--surface) 90%, var(--ink));
  }
  .chamber :global(g.ground feDropShadow) {
    flood-color: var(--ink);
    flood-opacity: 0.4;
  }
  .chamber :global(circle.picked) {
    opacity: 1;
    transform-box: fill-box;
    transform-origin: center;
    transform: scale(1.7);
    stroke: var(--paper) !important;
    stroke-width: 1.5px !important;
  }
  .chamber :global(circle.picked.hollow) {
    stroke: var(--own) !important;
  }
</style>
