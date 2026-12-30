<script lang="ts">
  import { resolve } from '$app/paths';
  import type { PageProps } from './$types';
  import ArchivePage from '#lib/components/ArchivePage.svelte';

  let { data }: PageProps = $props();
</script>

<ArchivePage
  archive={data.archive}
  language="en"
  electionAddress={(election) => resolve('/elections/[election]', { election })}
  lawAddress={(law) => resolve('/laws/[law]', { law })}
/>
