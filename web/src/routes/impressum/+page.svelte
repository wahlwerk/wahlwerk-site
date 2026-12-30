<script lang="ts">
  import type { PageProps } from './$types';
  import ImpressumPage from '#lib/components/ImpressumPage.svelte';

  let { data }: PageProps = $props();
</script>

<ImpressumPage sources={data.sources} language="en" />
