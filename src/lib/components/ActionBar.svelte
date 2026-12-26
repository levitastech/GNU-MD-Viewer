<script lang="ts">
  import type { DocumentLayout } from '../state/reading-preferences';
  import IconButton from './IconButton.svelte';

  let {
    title,
    busy,
    showTabs,
    documentLayout,
    onopen,
    onopennew,
    onextend,
    onclose,
    onreload,
    onsearch,
    onsettings,
  }: {
    title: string | null;
    busy: boolean;
    showTabs: boolean;
    documentLayout: DocumentLayout;
    onopen: () => void;
    onopennew: () => void;
    onextend: () => void;
    onclose: () => void;
    onreload: () => void;
    onsearch: () => void;
    onsettings: () => void;
  } = $props();
</script>

<header class="action-bar">
  <div class="brand" aria-label="GNU-MD Viewer">
    <span class="brand-mark" aria-hidden="true">M↓</span>
    <span>GNU-MD Viewer</span>
  </div>
  <p class="document-name" title={!showTabs ? (title ?? undefined) : undefined}>
    {showTabs ? '' : (title ?? 'Aucun document ouvert')}
  </p>
  <div class="actions">
    <IconButton
      id="open-document"
      icon="open"
      class="primary"
      label={busy ? 'Ouverture…' : 'Ouvrir'}
      onclick={onopen}
      disabled={busy}
    />
    <IconButton
      icon={documentLayout === 'tabs' ? 'tab' : 'window'}
      label={documentLayout === 'tabs' ? 'Nouvel onglet…' : 'Nouvelle fenêtre…'}
      onclick={onopennew}
      disabled={busy}
    />
    {#if title}
      <IconButton
        icon="search"
        label="Rechercher"
        class="search-document"
        onclick={onsearch}
      />
      <IconButton
        icon="reload"
        label="Recharger"
        class="reload-document"
        onclick={onreload}
        disabled={busy}
      />
      <IconButton
        icon="folder"
        label="Étendre le dossier autorisé"
        onclick={onextend}
        disabled={busy}
      />
      {#if !showTabs}
        <IconButton icon="close" label="Fermer le document" onclick={onclose} />
      {/if}
    {/if}
    <IconButton icon="settings" label="Paramètres" onclick={onsettings} />
  </div>
</header>
