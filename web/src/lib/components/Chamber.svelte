<!-- A chamber drawn by the engine, whose seats can be chosen with the pointer or the arrow keys.
     The page changes how a seat looks, never where it stands. -->
<script lang="ts">
  import type { Look, Pick } from '#lib/seats.ts';

  let {
    drawing,
    label,
    look = () => 'full',
    picked = null,
    pick
  }: {
    drawing: string;
    label: string;
    look?: (party: string | null, number: number, all: number) => Look;
    picked?: Pick | null;
    pick?: (pick: Pick) => void;
  } = $props();

  let box = $state<HTMLElement>();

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

  $effect(() => {
    void drawing; // a new drawing has new seats
    for (const { circle, party, number, all } of getSeats()) {
      const kind = look(party, number, all);
      circle.classList.toggle('hollow', kind === 'hollow');
      circle.classList.toggle('pale', kind === 'pale');
      circle.style.setProperty('--own', `var(--ww-party-${party ?? 'unrecorded'})`);
      const isPicked = picked?.party === party && picked.number === number;
      circle.classList.toggle('picked', isPicked);
      if (isPicked) circle.parentElement?.append(circle); // over its neighbours
    }
  });

  /** The seat under the pointer, or the next one where a finger is wider than a seat. */
  function choose(event: MouseEvent): void {
    if (!pick) return;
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
    if (best) pick({ party: best.party, number: best.number });
  }
  function step(event: KeyboardEvent): void {
    const by = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!by || !pick) return;
    event.preventDefault();
    const seats = getSeats().sort((a, b) =>
      a.party === b.party ? a.number - b.number : 0
    );
    const at = seats.findIndex(
      (seat) => seat.party === picked?.party && seat.number === picked.number
    );
    const next = seats[at < 0 ? 0 : (at + by + seats.length) % seats.length];
    pick({ party: next.party, number: next.number });
  }
</script>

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
  .can {
    cursor: pointer;
  }
  .chamber :global(svg) {
    display: block;
    width: 100%;
    height: auto;
  }
  /* words are on the page, in its language; the number of seats stays */
  .chamber :global(.label:not(.total)) {
    display: none;
  }
  .chamber :global(title) {
    pointer-events: none;
  }
  .chamber :global(circle.hollow) {
    fill: var(--paper);
    stroke: var(--own) !important;
    stroke-width: 2px !important;
  }
  .chamber :global(circle.pale) {
    opacity: 0.2;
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
