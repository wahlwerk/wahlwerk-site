<script lang="ts">
  import { resolve } from '$app/paths';
  import type { PageProps } from './$types';
  import ElectionPage from '#lib/components/ElectionPage.svelte';

  let { data }: PageProps = $props();
</script>

<svelte:head>
  <script>
    // Only the bare address follows the language chosen before; any other link opens as sent.
    // It runs before the first paint, so that no English page is seen first.
    try {
      if (localStorage.getItem('language') === 'de' && !location.hash) location.replace('de/');
    } catch {
      // storage is switched off: the page stays English
    }
  </script>
</svelte:head>

<ElectionPage
  election={data.election}
  language="en"
  change={resolve('/elections/[election]/change', { election: data.election.slug })}
/>
