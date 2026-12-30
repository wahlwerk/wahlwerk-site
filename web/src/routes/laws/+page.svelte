<script lang="ts">
  import { resolve } from '$app/paths';
  import type { PageProps } from './$types';
  import LawsPage from '#lib/components/LawsPage.svelte';

  let { data }: PageProps = $props();
</script>

<LawsPage
  families={data.families}
  language="en"
  address={(law) => resolve('/laws/[law]', { law })}
/>
