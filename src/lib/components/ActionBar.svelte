<script lang="ts">
  import type { ThemeMode } from '../state/reading-preferences';
  interface Props {
    title: string | null;
    busy: boolean;
    onopen: () => void;
    onopennew: () => void;
    openingNewWindow: boolean;
    showToc: boolean;
    tocVisible: boolean;
    ontoc: () => void;
    onextend: () => void;
    onclose: () => void;
    onreload: () => void;
    onzoom: (delta: number) => void;
    ontheme: (theme: ThemeMode) => void;
    onresetzoom: () => void;
    onsearch: () => void;
    onhelp: () => void;
    theme: ThemeMode;
    zoom: number;
  }

  let {
    title,
    busy,
    onopen,
    onopennew,
    openingNewWindow,
    showToc,
    tocVisible,
    ontoc,
    onextend,
    onclose,
    onreload,
    onzoom,
    ontheme,
    onresetzoom,
    onsearch,
    onhelp,
    theme,
    zoom,
  }: Props = $props();
</script>

<header class="action-bar">
  <div class="brand" aria-label="GNU-MD Viewer">
    <span class="brand-mark" aria-hidden="true">M↓</span>
    <span>GNU-MD Viewer</span>
  </div>
  <p class="document-name" title={title ?? undefined}>
    {title ?? 'Aucun document ouvert'}
  </p>
  <div class="actions">
    {#if showToc}
      <button
        id="toggle-toc"
        type="button"
        aria-controls="table-of-contents"
        aria-expanded={tocVisible}
        title={tocVisible ? 'Masquer le sommaire' : 'Afficher le sommaire'}
        onclick={ontoc}>Sommaire {tocVisible ? '−' : '+'}</button
      >
    {/if}
    <select
      aria-label="Thème de lecture"
      value={theme}
      onchange={(event) => ontheme(event.currentTarget.value as ThemeMode)}
    >
      <option value="system">Système</option>
      <option value="light">Clair</option>
      <option value="dark">Sombre</option>
    </select>
    <button
      type="button"
      onclick={() => onzoom(-10)}
      disabled={zoom <= 80}
      aria-label="Réduire le zoom">A−</button
    >
    <button
      type="button"
      onclick={onresetzoom}
      aria-label={`Réinitialiser le zoom à 100 % (zoom actuel : ${zoom} %)`}
      >{zoom} %</button
    >
    <button
      type="button"
      onclick={() => onzoom(10)}
      disabled={zoom >= 200}
      aria-label="Augmenter le zoom">A+</button
    >
    <button
      type="button"
      class="primary"
      onclick={onopen}
      disabled={busy || openingNewWindow}
    >
      {busy ? 'Ouverture…' : 'Ouvrir'}
    </button>
    <button
      type="button"
      onclick={onopennew}
      disabled={busy || openingNewWindow}
    >
      Nouvelle fenêtre…
    </button>
    <button type="button" onclick={onhelp}>Aide</button>
    {#if title}
      <button type="button" onclick={onsearch} class="search-document"
        >Rechercher</button
      >
      <button
        type="button"
        class="reload-document"
        disabled={busy}
        onclick={onreload}>Recharger</button
      >
      <button
        type="button"
        onclick={onextend}
        disabled={busy}
        aria-label="Étendre le dossier autorisé">Dossier autorisé…</button
      >
      <button type="button" onclick={onclose} disabled={busy}>Fermer</button>
    {/if}
  </div>
</header>
