<!-- The sign of a group of seats, drawn as the seats themselves are. -->
<script lang="ts">
  import type { Group } from '#lib/seats.ts';

  let { group, isTwoTone, isFaint }: { group: Group; isTwoTone: boolean; isFaint: boolean } = $props();
</script>

<i
  class={{
    hollow: !isTwoTone && group === 'second' && !isFaint,
    pale: !isTwoTone && (group === 'third' || (group === 'second' && isFaint))
  }}
  style={isTwoTone ? `background:var(--seat-${group})` : ''}
></i>

<style>
  i {
    display: inline-block;
    flex: none;
    width: 12px;
    height: 12px;
    border-radius: 50%;
    background: var(--ink);
  }
  .hollow {
    background: none;
    border: 2px solid var(--ink);
  }
  .pale {
    opacity: 0.25;
  }
</style>
