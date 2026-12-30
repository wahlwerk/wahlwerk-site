<!-- Choose where: first a country, on a map of all, then a part of it, on the same map seen closer.
     The list beside the map offers the same, for the keyboard and for a finger. -->
<script lang="ts" generics="Item">
  import map from '#data/map.json';
  import { fill, TEXTS, type Language } from '#lib/language.ts';
  import type { Country } from '#lib/regions.ts';

  let {
    countries,
    choice,
    language,
    choose
  }: {
    countries: Country<Item>[];
    /** Nothing, a country (`de`) or a part of it (`de.st`). */
    choice: string;
    language: Language;
    choose: (key: string) => void;
  } = $props();

  /** The side of the drawing. The map in it is in km and is made larger or smaller to fit. */
  const SIDE = 1000;

  const texts = $derived(TEXTS[language]);
  const country = $derived(countries.find(({ key }) => key === choice.split('.')[0]) ?? null);
  /** One step back: from a part to its country, from there to all. */
  const above = $derived(choice.includes('.') ? choice.split('.')[0] : '');
  let pointed = $state('');

  const frame = $derived(
    country ? map.countries.find(({ key }) => getCountry(key) === country.key)!.frame : map.frame
  );
  const scale = $derived(SIDE / frame.size);

  interface Row {
    key: string;
    name: string;
    count: number;
  }
  const rows = $derived<Row[]>(
    country
      ? country.regions.map(({ key, name, items }) => ({ key, name, count: items.length }))
      : countries.map(({ key, name, regions }) => ({
          key,
          name,
          count: regions.reduce((sum, { items }) => sum + items.length, 0)
        }))
  );
  /** The names on the map: those of the countries, or of the parts one can choose. */
  const names = $derived(
    rows.flatMap(({ key, name }) => {
      const area = country
        ? map.parts.find((its) => its.key === key)
        : map.countries.find((its) => getCountry(its.key) === key);
      if (!area) return [];
      const [x, y] = area.label;
      const place = (at: number, from: number): number => ((at - from) / frame.size) * 100;
      return [{ key, name, left: place(x, frame.x), top: place(y, frame.y) }];
    })
  );
  /** The outline drawn strongly: what is chosen, and what the pointer is on. */
  const marked = $derived(
    [choice.includes('.') ? choice : '', pointed].flatMap((key) => {
      const area =
        map.parts.find((its) => its.key === key) ??
        map.countries.find((its) => its.key === key || getCountry(its.key) === key);
      return area ? [area.path] : [];
    })
  );

  function getCountry(key: string): string {
    return key.split('.')[0];
  }
  function isOffered(key: string): boolean {
    return country?.regions.some((region) => region.key === key) ?? false;
  }
  /** What a place of the map stands for, from the element the pointer is on. */
  function getPlace(event: Event): string {
    return (event.target as Element).getAttribute('data-place') ?? '';
  }
  function press(event: MouseEvent): void {
    const place = getPlace(event);
    if (place) choose(place === choice ? above : place);
    // the sea and the land around lead one step back
    else if (choice && !(event.target as Element).hasAttribute('data-empty')) choose(above);
  }
  function leave(event: KeyboardEvent): void {
    if (event.key === 'Escape' && choice) choose(above);
  }
</script>

<svelte:window onkeydown={leave} />

<div class="places">
  <figure>
    <div class="map">
      <svg
        viewBox="0 0 {SIDE} {SIDE}"
        aria-hidden="true"
        class={{ close: country }}
        onclick={press}
        onpointerover={(event) => (pointed = getPlace(event))}
        onpointerleave={() => (pointed = '')}
      >
        <g style:transform="scale({scale}) translate({-frame.x}px, {-frame.y}px)">
          <path class="around" d={map.around} />
          {#each map.countries as { key, path } (key)}
            {#if getCountry(key) !== country?.key || !map.parts.some((its) => getCountry(its.key) === country?.key)}
              <path
                class="offered"
                d={path}
                data-place={getCountry(key) === country?.key ? key : getCountry(key)}
              />
            {/if}
          {/each}
          {#each map.parts as { key, path, names: own } (key)}
            {#if getCountry(key) === country?.key}
              {#if isOffered(key)}
                <path class="offered" d={path} data-place={key} />
              {:else}
                <path class="empty" d={path} data-empty>
                  <title>{fill(texts.index.none, { name: own[language] })}</title>
                </path>
              {/if}
            {/if}
          {/each}
          {#each marked as path, at (at)}
            <path class="marked" d={path} />
          {/each}
        </g>
      </svg>
      {#key country?.key}
        {#each names as { key, name, left, top } (key)}
          <span class={['label', { chosen: key === choice }]} style:left="{left}%" style:top="{top}%" aria-hidden="true">{name}</span>
        {/each}
      {/key}
    </div>
    <figcaption><a href="https://www.naturalearthdata.com/">{texts.index.source}</a></figcaption>
  </figure>
  <div class="list">
    <button class={['back', { hidden: !country }]} onclick={() => choose('')}>{texts.index.all}</button>
    <h2>{country?.name ?? texts.index.choose}</h2>
    <ul>
      {#each rows as { key, name, count } (key)}
        <li>
          <button
            class="row"
            aria-pressed={country ? key === choice : undefined}
            onclick={() => choose(key === choice ? above : key)}
            onpointerenter={() => (pointed = key)}
            onpointerleave={() => (pointed = '')}
          >
            <span class="name">{name}</span>
            <span class="count">
              {count === 1 ? texts.index.count_one : fill(texts.index.count, { count: String(count) })}
            </span>
          </button>
        </li>
      {/each}
    </ul>
  </div>
</div>

<style>
  .places {
    display: grid;
    grid-template-columns: minmax(0, 480px) minmax(0, 360px);
    gap: 40px;
    margin-top: 24px;
  }
  figure {
    margin: 0;
  }
  .map {
    position: relative;
    overflow: hidden;
    aspect-ratio: 1;
  }
  svg {
    display: block;
    width: 100%;
    height: 100%;
  }
  g {
    transform-origin: 0 0;
    transition: transform 0.42s ease-out;
  }
  path {
    stroke: var(--paper);
    stroke-width: 1px;
    stroke-linejoin: round;
    vector-effect: non-scaling-stroke;
  }
  .around {
    fill: var(--line);
    opacity: 0.5;
  }
  .empty {
    fill: var(--line);
  }
  .offered {
    fill: var(--land);
    cursor: pointer;
  }
  svg.close {
    cursor: zoom-out;
  }
  svg.close .empty {
    cursor: default;
  }
  svg.close .offered {
    cursor: pointer;
  }
  .marked {
    fill: none;
    stroke: var(--ink);
    stroke-width: 2px;
    pointer-events: none;
  }
  .label {
    position: absolute;
    translate: -50% -50%;
    font-size: var(--size-small);
    line-height: 1.2;
    white-space: nowrap;
    pointer-events: none;
    /* a rim, so that the name can be read where it crosses an outline */
    text-shadow:
      0 0 2px var(--paper),
      0 0 2px var(--paper),
      0 0 3px var(--paper),
      0 0 3px var(--paper);
    animation: appear 0.2s 0.3s backwards;
  }
  .label.chosen {
    font-weight: 600;
  }
  @keyframes appear {
    from {
      opacity: 0;
    }
  }
  figcaption {
    margin-top: 8px;
    font-size: var(--size-small);
    color: var(--muted);
  }
  h2 {
    margin: 0 0 8px;
    font-size: var(--size-section);
  }
  .back {
    min-height: 44px;
    text-decoration: underline;
    text-underline-offset: 3px;
    text-decoration-thickness: 1px;
  }
  .back.hidden {
    visibility: hidden;
  }
  ul {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  li:not(:last-child) {
    border-bottom: 1px solid var(--line);
  }
  .row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    width: 100%;
    min-height: 44px;
    text-align: left;
  }
  .row:hover .name {
    text-decoration: underline;
    text-underline-offset: 3px;
    text-decoration-thickness: 1px;
  }
  .row[aria-pressed='true'] .name {
    font-weight: 600;
  }
  .count {
    font-size: var(--size-list);
    color: var(--muted);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  @media (max-width: 760px) {
    .places {
      grid-template-columns: minmax(0, 480px);
      gap: 8px;
    }
    /* room for the longest list, so that the elections below stay where they are */
    .list {
      min-height: 270px;
    }
  }
  @media (prefers-reduced-motion: reduce) {
    g {
      transition: none;
    }
    .label {
      animation: none;
    }
  }
</style>
