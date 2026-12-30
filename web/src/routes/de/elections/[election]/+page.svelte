<script lang="ts">
  import { resolve } from '$app/paths';
  import type { PageProps } from './$types';
  import ElectionPage from '#lib/components/ElectionPage.svelte';

  let { data }: PageProps = $props();
</script>

<ElectionPage
  election={data.election}
  language="de"
  change={resolve('/de/elections/[election]/change', { election: data.election.slug })}
/>
