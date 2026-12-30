<script lang="ts">
  import { resolve } from '$app/paths';
  import type { PageProps } from './$types';
  import HomePage from '#lib/components/HomePage.svelte';

  let { data }: PageProps = $props();
</script>

<HomePage
  {...data}
  language="de"
  links={{ elections: resolve('/de/elections'), try: resolve('/de/try'), laws: resolve('/de/laws') }}
/>
