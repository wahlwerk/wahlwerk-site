<!-- The sign of a group of seats, drawn as the seats themselves are. -->
<script lang="ts">
  import type { Group } from '#lib/seats.ts';

  let {
    group,
    isTwoTone,
    isSecondSmall,
    isOpen = false
  }: {
    group: Group;
    isTwoTone: boolean;
    isSecondSmall: boolean;
    /** The sign of a seat that is nobody's yet. */
    isOpen?: boolean;
  } = $props();
</script>

<i
  class={{
    open: isOpen,
    hollow: !isTwoTone && group === 'second' && !isSecondSmall,
    pale: !isTwoTone && group === 'third',
    back: group === 'second' && isSecondSmall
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
  .open {
    border-color: var(--control);
  }
  .pale {
    opacity: 0.25;
  }
  /* as a seat that steps back: smaller */
  .back {
    scale: 0.7;
  }
</style>
