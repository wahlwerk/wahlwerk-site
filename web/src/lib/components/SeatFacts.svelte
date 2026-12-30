<!-- The chosen seat: whose it is, how it was won, the votes of everyone else in that unit, and
     how many seats its party has and why. -->
<script lang="ts">
  import { fill, TEXTS, type Language } from '#lib/language.ts';
  import { getDistricts, getSource, type Pick } from '#lib/seats.ts';
  import type { Outcome } from '#lib/types.ts';
  import { getUnitWords } from '#lib/words.ts';

  let {
    pick,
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

  const where = $derived.by(() => {
    if (!source) return '';
    if ('list' in source) {
      const values = { number: String(source.number), all: String(source.all) };
      const place = places[source.list];
      return place
        ? fill(texts.from_list_of, { ...values, place })
        : fill(texts.from_list, values);
    }
    const [region, number] = source.won.unit.split('.wk.');
    // a unit without a number is known by its name, which lies with its votes
    if (number === undefined) return null;
    const values = { number: String(Number(number)), place: places[region] ?? '' };
    return fill(values.place ? texts.won_of : texts.won, values);
  });
  const facts = $derived.by(() => {
    if (!party || !origin || !outcome) return [];
    const share = outcome.shares[party.id];
    const rows = [
      { name: units.share, value: share === undefined ? '–' : `${tenth.format(share)} %` }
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
  {#if party && origin && pick}
    <p class="who">
      <span class="dot" style={`background:light-dark(${party.colors[0]},${party.colors[1]})`}
      ></span><b>{party.name}</b>, {fill(texts.number, {
        number: String(pick.number),
        all: String(party.seats)
      })}
    </p>
    <p class="quiet">{name}</p>
    <p>
      {#if where !== null}
        {where}
      {:else if won}
        {#await getDistricts(folder, slug)}
          {texts.loading}
        {:then districts}
          {fill(texts.won_in, { place: districts.places[won.unit] ?? won.unit })}
        {:catch}
          {units.failed}
        {/await}
      {/if}
    </p>
    {#if won && won.votes !== null && won.lead !== null && won.share !== null && won.margin !== null}
      <p>
        {fill(texts.votes, { votes: whole.format(won.votes), share: tenth.format(won.share) })}
        {fill(texts.lead, { lead: whole.format(won.lead), margin: tenth.format(won.margin) })}
        {won.has_majority ? texts.absolute : texts.relative}
      </p>
    {:else if won}
      <p>{texts.no_votes}</p>
    {/if}
    <p class="law">{won ? provisions.won : provisions.list}</p>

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
