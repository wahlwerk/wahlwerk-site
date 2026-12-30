<script lang="ts">
  import { resolve } from '$app/paths';
  import type { PageProps } from './$types';
  import TryPage from '#lib/components/TryPage.svelte';

  let { data }: PageProps = $props();
</script>

<TryPage {...data} language="en" folder={resolve('/').replace(/\/$/, '')} />
