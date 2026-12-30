<script lang="ts">
  import { resolve } from '$app/paths';
  import type { PageProps } from './$types';
  import LawPage from '#lib/components/LawPage.svelte';

  let { data }: PageProps = $props();
</script>

<LawPage
  {...data}
  language="en"
  address={(election) => resolve('/elections/[election]', { election })}
  tryPage={resolve('/try')}
/>
