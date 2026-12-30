<script lang="ts">
  import { resolve } from '$app/paths';
  import type { PageProps } from './$types';
  import TryPage from '#lib/components/TryPage.svelte';

  let { data }: PageProps = $props();
</script>

<TryPage {...data} language="de" folder={resolve('/').replace(/\/$/, '')} />
