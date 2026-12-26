<script lang="ts">
  import type { HTMLButtonAttributes } from 'svelte/elements';
  import Icon, { type IconName } from './Icon.svelte';

  let {
    icon,
    label,
    class: classes,
    ...attributes
  }: HTMLButtonAttributes & { icon: IconName; label: string } = $props();
</script>

<button
  {...attributes}
  type="button"
  class={['icon-button', classes]}
  aria-label={label}
  title={label}><Icon name={icon} /></button
>
