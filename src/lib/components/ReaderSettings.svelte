<script lang="ts">
  import type { ReadingPreferences } from '../platform/tauri-preference-service';
  import type { ThemeMode } from '../state/reading-preferences';
  import {
    DEFAULT_TOC_WIDTH,
    MAX_TOC_WIDTH,
    MIN_TOC_WIDTH,
  } from '../state/toc-width';
  import IconButton from './IconButton.svelte';

  let {
    element = $bindable<HTMLDialogElement>(),
    reading,
    onchange,
    onhelp,
  }: {
    element?: HTMLDialogElement;
    reading: ReadingPreferences;
    onchange: (reading: Partial<ReadingPreferences>) => void;
    onhelp: () => void;
  } = $props();
</script>

<dialog
  bind:this={element}
  class="reader-settings"
  aria-labelledby="settings-title"
>
  <header>
    <h2 id="settings-title">Paramètres</h2>
    <IconButton
      icon="close"
      label="Fermer les paramètres"
      onclick={() => element?.close()}
    />
  </header>

  <fieldset class="layout-options">
    <legend>Lecture de plusieurs documents</legend>
    <label>
      <input
        type="radio"
        name="document-layout"
        value="windows"
        checked={reading.documentLayout === 'windows'}
        onchange={() => onchange({ documentLayout: 'windows' })}
      />
      Fenêtres indépendantes
    </label>
    <label>
      <input
        type="radio"
        name="document-layout"
        value="tabs"
        checked={reading.documentLayout === 'tabs'}
        onchange={() => onchange({ documentLayout: 'tabs' })}
      />
      Onglets dans cette fenêtre
    </label>
  </fieldset>

  <div class="settings-fields">
    <label for="reader-theme">Thème de lecture</label>
    <select
      id="reader-theme"
      value={reading.theme}
      onchange={(event) =>
        onchange({ theme: event.currentTarget.value as ThemeMode })}
    >
      <option value="system">Système</option>
      <option value="light">Clair</option>
      <option value="dark">Sombre</option>
    </select>
    <label for="reader-zoom">Zoom de lecture</label>
    <div class="settings-range">
      <input
        type="range"
        id="reader-zoom"
        min="80"
        max="200"
        step="10"
        value={reading.zoom}
        onchange={(event) =>
          onchange({ zoom: event.currentTarget.valueAsNumber })}
      />
      <output for="reader-zoom">{reading.zoom} %</output>
      <IconButton
        icon="reload"
        label={`Réinitialiser le zoom à 100 % (zoom actuel : ${reading.zoom} %)`}
        onclick={() => onchange({ zoom: 100 })}
      />
    </div>
    <label for="toc-visibility">Afficher le sommaire</label>
    <input
      type="checkbox"
      id="toc-visibility"
      checked={reading.tocVisible}
      onchange={(event) =>
        onchange({ tocVisible: event.currentTarget.checked })}
    />
    <label for="toc-width-setting">Largeur du sommaire</label>
    <div class="settings-range">
      <input
        type="range"
        id="toc-width-setting"
        min={MIN_TOC_WIDTH}
        max={MAX_TOC_WIDTH}
        value={reading.tocWidth}
        onchange={(event) =>
          onchange({ tocWidth: event.currentTarget.valueAsNumber })}
      />
      <output for="toc-width-setting">{reading.tocWidth} px</output>
      <IconButton
        icon="reload"
        label="Rétablir la largeur du sommaire"
        onclick={() => onchange({ tocWidth: DEFAULT_TOC_WIDTH })}
      />
    </div>
  </div>

  <button
    type="button"
    onclick={() => {
      element?.close();
      onhelp();
    }}
  >
    Raccourcis clavier
  </button>
</dialog>
