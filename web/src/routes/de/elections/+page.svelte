<script lang="ts">
  import { resolve } from '$app/paths';
  import type { PageProps } from './$types';
  import IndexPage from '#lib/components/IndexPage.svelte';

  let { data }: PageProps = $props();
</script>

<IndexPage
  elections={data.elections}
  language="de"
  address={(election) => resolve('/de/elections/[election]', { election })}
/>
