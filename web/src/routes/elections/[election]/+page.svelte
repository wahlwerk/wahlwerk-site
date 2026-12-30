<script lang="ts">
  import { resolve } from '$app/paths';
  import type { PageProps } from './$types';
  import ElectionPage from '#lib/components/ElectionPage.svelte';

  let { data }: PageProps = $props();
</script>

<!-- every election starts with its own government, plan and law -->
{#key data.election.slug}
  <ElectionPage
    {...data}
    language="en"
    folder={resolve('/').replace(/\/$/, '')}
    all={resolve('/elections')}
    change={`${resolve('/try')}#change/${data.election.slug}`}
  />
{/key}
