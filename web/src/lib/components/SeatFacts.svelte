<!-- The chosen seat: whose it is, how it was won, and how many seats its party has and why. -->
<script lang="ts">
  import { fill, TEXTS, type Language } from '#lib/language.ts';
  import { getSource, type Pick } from '#lib/seats.ts';
  import type { Outcome } from '#lib/types.ts';

  let {
    pick,
    outcome,
    name,
    places,
    provisions,
    language
  }: {
    pick: Pick | null;
    outcome: Outcome | null;
    /** The chamber it was chosen in. */
    name: string;
    places: Record<string, string>;
    /** Where the law speaks of a seat of a Wahlkreis and of one from a list. */
    provisions: { won: string; list: string };
    language: Language;
  } = $props();

  const texts = $derived(TEXTS[language].seat);
  const whole = $derived(new Intl.NumberFormat(language));
  const party = $derived(outcome?.parties.find((its) => its.id === pick?.party) ?? null);
  const origin = $derived(party && outcome ? outcome.seats[party.id] : null);
  const source = $derived(origin && pick ? getSource(origin, pick.number) : null);
  const text = $derived.by(() => {
    if (!source) return '';
    if ('list' in source) {
      const place = places[source.list];
      return place ? fill(texts.from_list_of, { place }) : texts.from_list;
    }
    const { unit, votes, lead } = source.won;
    const parts = unit.split('.wk.');
    const values = { number: String(Number(parts[1])), place: places[parts[0]] ?? '' };
    const where = fill(values.place ? texts.won_of : texts.won, values);
    if (votes === null || lead === null) return `${where} ${texts.no_votes}`;
    return `${where} ${fill(texts.votes, { votes: whole.format(votes), lead: whole.format(lead) })}`;
  });
</script>

<section aria-live="polite">
  <h2>{texts.title}</h2>
  {#if party && origin && pick}
    <p class="who">
      <span class="dot" style={`background:light-dark(${party.colors[0]},${party.colors[1]})`}
      ></span><b>{party.name}</b>, {fill(texts.number, {
        number: String(pick.number),
        all: String(party.seats)
      })}
    </p>
    <p class="in">{name}</p>
    <p>{text}</p>
    <p class="law">{source && 'won' in source ? provisions.won : provisions.list}</p>
    <table>
      <tbody>
        <tr><th scope="row">{texts.owed}</th><td>{origin.owed}</td></tr>
        <tr><th scope="row">{texts.overhang}</th><td>{origin.overhang}</td></tr>
        <tr><th scope="row">{texts.levelling}</th><td>{origin.levelling}</td></tr>
        <tr><th scope="row">{texts.all}</th><td>{party.seats}</td></tr>
      </tbody>
    </table>
  {:else if pick && outcome}
    <p>{texts.independent}</p>
  {:else}
    <p class="quiet">{texts.none}</p>
  {/if}
</section>

<style>
  section {
    /* the room of the longest answer, so that the first click moves nothing below */
    min-height: 410px;
  }
  p {
    margin: 0 0 4px;
  }
  b {
    font-weight: 600;
  }
  .in,
  .quiet {
    font-size: var(--size-small);
    color: var(--muted);
  }
  .in {
    margin-bottom: 8px;
  }
  .law {
    color: var(--law);
  }
  table {
    margin: 12px 0 8px;
  }
  td {
    padding: 2px 0;
  }
  th {
    padding: 2px 0;
    line-height: 1.3;
    white-space: normal;
  }
  @media (max-width: 1160px) {
    section {
      min-height: 0;
    }
  }
</style>
