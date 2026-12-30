<!-- The chosen seat: whose it is, how it was won, the votes of everyone else in that unit, and
     how many seats its party has and why. -->
<script lang="ts">
  import { fill, TEXTS, type Language } from '#lib/language.ts';
  import { getDistricts, getSource, type Pick } from '#lib/seats.ts';
  import type { Outcome } from '#lib/types.ts';
  import { getUnitWords } from '#lib/words.ts';

  let {
    pick,
    isKnown = true,
    outcome,
    name,
    slug,
    folder,
    unit,
    places,
    provisions,
    language
  }: {
    pick: Pick | null;
    /** Whether the chamber it was chosen in knows already how the seat is filled. */
    isKnown?: boolean;
    outcome: Outcome | null;
    /** The chamber it was chosen in. */
    name: string;
    /** The election, whose votes in the units lie in a file of their own. */
    slug: string;
    folder: string;
    /** The kind of unit in which one person each is elected. */
    unit: string;
    places: Record<string, string>;
    /** Where the law speaks of a seat of a unit and of one from a list. */
    provisions: { won: string; list: string };
    language: Language;
  } = $props();

  const texts = $derived(TEXTS[language].seat);
  const units = $derived(getUnitWords(unit, language));
  const whole = $derived(new Intl.NumberFormat(language));
  const tenth = $derived(
    new Intl.NumberFormat(language, { minimumFractionDigits: 1, maximumFractionDigits: 1 })
  );
  const party = $derived(outcome?.parties.find((its) => its.id === pick?.party) ?? null);
  const origin = $derived(party && outcome ? outcome.seats[party.id] : null);
  const source = $derived(origin && pick ? getSource(origin, pick.number) : null);
  const won = $derived(source && 'won' in source ? source.won : null);

  /** What is said of the seat itself, each with its name. The name of a unit may still load. */
  const its = $derived.by(() => {
    if (!source || !pick) return [];
    const rows: { name: string; value: string; kind?: 'law' | 'place' }[] = [
      { name: texts.chamber, value: name },
      { name: texts.number, value: String(pick.number) }
    ];
    if ('list' in source) {
      rows.push(
        { name: texts.from_list, value: places[source.list] ?? texts.of_party_list },
        { name: texts.list_number, value: String(source.number) },
        { name: texts.list_seats, value: String(source.all) },
        { name: texts.provision, value: provisions.list, kind: 'law' }
      );
      return rows;
    }
    const { votes, share, lead, margin, has_majority } = source.won;
    const [region, number] = source.won.unit.split('.wk.');
    // a unit without a number is known by its name, which lies with its votes
    if (number === undefined) rows.push({ name: texts.won_in, value: '', kind: 'place' });
    else {
      const parts = [fill(texts.wahlkreis, { number: String(Number(number)) }), places[region]].filter(Boolean);
      rows.push({ name: texts.won_in, value: parts.join(', ') });
    }
    rows.push({ name: texts.provision, value: provisions.won, kind: 'law' });
    if (votes === null || share === null || lead === null || margin === null) return rows;
    return [
      ...rows,
      { name: texts.votes, value: whole.format(votes) },
      { name: texts.share, value: tenth.format(share) },
      { name: texts.lead, value: whole.format(lead) },
      { name: texts.margin, value: tenth.format(margin) },
      { name: texts.win, value: has_majority ? texts.absolute : texts.relative }
    ];
  });
  const facts = $derived.by(() => {
    if (!party || !origin || !outcome) return [];
    const share = outcome.shares[party.id];
    const rows = [
      { name: units.share, value: share === undefined ? '–' : tenth.format(share) }
    ];
    // a law that owes no seats by votes knows neither overhang nor lists
    if (origin.owed !== null) {
      rows.push(
        { name: texts.owed, value: String(origin.owed) },
        { name: texts.overhang, value: String(origin.overhang) },
        { name: texts.levelling, value: String(origin.levelling) }
      );
    }
    rows.push(
      { name: texts.all, value: String(party.seats) },
      { name: units.of_units, value: String(origin.won.length) }
    );
    if (origin.owed !== null) {
      rows.push({ name: texts.of_lists, value: String(party.seats - origin.won.length) });
    }
    return rows;
  });
</script>

<section aria-live="polite">
  <h2>{texts.title}</h2>
  {#if pick && !isKnown}
    {#if party}
      <p class="who">
        <span class="dot" style={`background:light-dark(${party.colors[0]},${party.colors[1]})`}
        ></span><b>{party.name}</b>
      </p>
    {/if}
    <p>{party ? texts.not_yet : texts.open}</p>
  {:else if party && origin && pick}
    <p class="who">
      <span class="dot" style={`background:light-dark(${party.colors[0]},${party.colors[1]})`}
      ></span><b>{party.name}</b>
    </p>
    <table class="its">
      <tbody>
        {#each its as fact (fact.name)}
          <tr>
            <th scope="row">{fact.name}</th>
            <td class={fact.kind}>
              {#if fact.kind === 'place' && won}
                {#await getDistricts(folder, slug)}
                  {texts.loading}
                {:then districts}
                  {districts.places[won.unit] ?? won.unit}
                {:catch}
                  {units.failed}
                {/await}
              {:else}
                {fact.value}
              {/if}
            </td>
          </tr>
        {/each}
      </tbody>
    </table>
    {#if won && won.votes === null}<p class="quiet">{texts.no_votes}</p>{/if}

    {#if won && won.votes !== null}
      <h3>{units.district}</h3>
      {#await getDistricts(folder, slug)}
        <p class="quiet">{texts.loading}</p>
      {:then districts}
        {const unit = $derived(districts.units[won.unit])}
        <table>
          <thead>
            <tr>
              <th scope="col">{texts.candidate}</th>
              <th scope="col">{texts.vote}</th>
              <th scope="col">%</th>
            </tr>
          </thead>
          <tbody>
            {#each unit.rows as [option, votes, share], at (option)}
              {const colors = $derived(districts.colors[option])}
              <tr class={{ first: at === 0 }}>
                <th scope="row">
                  <span
                    class="dot"
                    style={colors && `background:light-dark(${colors[0]},${colors[1]})`}
                  ></span>{districts.names[option] ?? texts.alone}
                </th>
                <td>{whole.format(votes)}</td>
                <td>{tenth.format(share)}</td>
              </tr>
            {/each}
            <tr class="all">
              <th scope="row">{texts.valid}</th>
              <td>{whole.format(unit.valid)}</td>
              <td>{tenth.format(100)}</td>
            </tr>
          </tbody>
        </table>
      {:catch}
        <p class="bad">{units.failed}</p>
      {/await}
    {/if}

    <h3>{fill(texts.of_party, { party: party.name })}</h3>
    <table>
      <tbody>
        {#each facts as fact (fact.name)}
          <tr><th scope="row">{fact.name}</th><td>{fact.value}</td></tr>
        {/each}
      </tbody>
    </table>
  {:else if pick && outcome}
    <p>{texts.independent}</p>
  {:else}
    <p class="quiet">{texts.none}</p>
  {/if}
</section>

<style>
  p {
    margin: 0 0 6px;
  }
  b,
  .first > *,
  .all > * {
    font-weight: 600;
  }
  h3 {
    margin: 20px 0 4px;
    font-size: var(--size-list);
    font-weight: 600;
  }
  .quiet {
    font-size: var(--size-small);
    color: var(--muted);
  }
  .law {
    color: var(--law);
  }
  .its td {
    overflow-wrap: anywhere;
  }
  .bad {
    color: var(--stop);
  }
  /* narrower and denser than the big tables of the screen */
  section table thead th:nth-child(n) {
    min-width: 0;
    padding: 0 0 4px 8px;
  }
  section table thead th:first-child {
    padding-left: 0;
  }
  section table tbody td {
    padding: 4px 0 4px 8px;
    vertical-align: baseline;
  }
  section table tbody th {
    padding: 4px 0;
    line-height: 1.3;
    white-space: normal;
    overflow-wrap: anywhere;
  }
</style>
