<!-- The sign of a group of seats, drawn as the seats themselves are. -->
<script lang="ts">
  import type { Group } from '#lib/seats.ts';

  let {
    group,
    isTwoTone,
    isFaint,
    isOpen = false
  }: {
    group: Group;
    isTwoTone: boolean;
    isFaint: boolean;
    /** The sign of a seat that is nobody's yet. */
    isOpen?: boolean;
  } = $props();
</script>

<i
  class={{
    open: isOpen,
    hollow: !isTwoTone && group === 'second' && !isFaint,
    pale: !isTwoTone && group === 'third',
    back: group === 'second' && isFaint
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
  /* as a seat that steps back: smaller and greyer */
  .back {
    transform: scale(0.7);
  }
  .back:not([style]) {
    background: color-mix(in srgb, var(--ink) 45%, var(--control));
  }
</style>
