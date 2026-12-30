<script lang="ts">
  import { goto } from '$app/navigation';
  import { resolve } from '$app/paths';
  import type { PageProps } from './$types';
  import ChangePage from '#lib/components/ChangePage.svelte';

  let { data }: PageProps = $props();

  const election = $derived(data.election.slug);
</script>

<!-- another election starts anew, with the law that stands in the address -->
{#key election}
  <ChangePage
    {...data}
    language="en"
    folder={resolve('/').replace(/\/$/, '')}
    back={resolve('/elections/[election]', { election })}
    open={(slug, law) =>
      goto(`${resolve('/elections/[election]/change', { election: slug })}#${law}`)}
  />
{/key}
