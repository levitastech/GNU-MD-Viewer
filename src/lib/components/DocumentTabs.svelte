<script lang="ts">
  import { tick } from 'svelte';
  import IconButton from './IconButton.svelte';

  let {
    tabs,
    active,
    onselect,
    onclose,
  }: {
    tabs: readonly { id: number; label: string }[];
    active: number;
    onselect: (id: number) => void;
    onclose: (id: number) => void;
  } = $props();

  const handleKey = (event: KeyboardEvent, index: number): void => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey)
      return;
    if (event.key === 'Delete') {
      event.preventDefault();
      onclose(tabs[index]!.id);
      return;
    }
    const next = {
      ArrowLeft: (index - 1 + tabs.length) % tabs.length,
      ArrowRight: (index + 1) % tabs.length,
      Home: 0,
      End: tabs.length - 1,
    }[event.key];
    if (next === undefined) return;
    event.preventDefault();
    const id = tabs[next]!.id;
    onselect(id);
    void tick().then(() =>
      document.getElementById(`reader-tab-${id}`)?.focus(),
    );
  };
</script>

<div class="reader-tabs" role="tablist" aria-label="Documents ouverts">
  {#each tabs as tab, index (tab.id)}
    <div
      role="presentation"
      class="reader-tab"
      class:selected={tab.id === active}
    >
      <button
        type="button"
        role="tab"
        id={`reader-tab-${tab.id}`}
        aria-selected={tab.id === active}
        aria-controls={`reader-panel-${tab.id}`}
        tabindex={tab.id === active ? 0 : -1}
        title={tab.label}
        onclick={() => onselect(tab.id)}
        onkeydown={(event) => handleKey(event, index)}>{tab.label}</button
      >
      <IconButton
        icon="close"
        label={`Fermer l’onglet ${tab.label}`}
        tabindex={-1}
        onclick={() => onclose(tab.id)}
      />
    </div>
  {/each}
</div>
{#each tabs as tab (tab.id)}
  {#if tab.id !== active}
    <div
      hidden
      role="tabpanel"
      id={`reader-panel-${tab.id}`}
      aria-labelledby={`reader-tab-${tab.id}`}
    ></div>
  {/if}
{/each}
