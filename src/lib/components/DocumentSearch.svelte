<script lang="ts">
  import { trackLifecycle } from '../platform/lifecycle-diagnostics';
  import { onMount } from 'svelte';
  import {
    searchDocument,
    revealMatch,
    type SearchMatch,
  } from '../rendering/document-search';
  let { onclose }: { onclose: () => void } = $props();
  let query = $state('');
  let matches = $state<SearchMatch[]>([]);
  let index = $state(-1);
  let total = $state(0);
  let input: HTMLInputElement;
  let timer: number | undefined;
  const schedule = (): void => {
    window.clearTimeout(timer);
    timer = window.setTimeout(() => {
      timer = undefined;
      calculate();
    }, 100);
  };
  let root: HTMLElement | null = null;
  let previousRoot: HTMLElement | null = null;
  let clearMatch: (() => void) | undefined;
  const showMatch = (): void => {
    clearMatch?.();
    const match = matches[index];
    clearMatch = match ? revealMatch(match) : undefined;
  };
  const calculate = (): void => {
    root = document.querySelector<HTMLElement>('.document');
    if (root !== previousRoot) {
      query = '';
      previousRoot = root;
    }
    const result = root
      ? searchDocument(root, query)
      : { matches: [], total: 0 };
    matches = result.matches;
    total = result.total;
    index = matches.length ? 0 : -1;
    showMatch();
  };
  const move = (delta: number): void => {
    if (!matches.length) return;
    index = (index + delta + matches.length) % matches.length;
    showMatch();
  };
  onMount(() => {
    const release = trackLifecycle('search');
    input.focus();
    calculate();
    const observer = new window.MutationObserver(schedule);
    observer.observe(document.querySelector('.reader')!, {
      childList: true,
      subtree: true,
      characterData: true,
    });
    return () => {
      window.clearTimeout(timer);
      observer.disconnect();
      clearMatch?.();
      release();
    };
  });
</script>

<div
  class="document-search"
  role="search"
  aria-label="Recherche dans le document"
>
  <label for="document-query">Rechercher</label>
  <input
    id="document-query"
    bind:this={input}
    bind:value={query}
    oninput={(event) => {
      query = event.currentTarget.value;
      schedule();
    }}
    onkeydown={(event) => {
      if (event.isComposing) return;
      if (event.key === 'Enter') {
        event.preventDefault();
        if (timer !== undefined) {
          window.clearTimeout(timer);
          timer = undefined;
          calculate();
        }
        move(event.shiftKey ? -1 : 1);
      }
      if (event.key === 'Escape') {
        event.preventDefault();
        onclose();
      }
    }}
  />
  <output aria-live="polite">{index + 1} / {total}</output>
  {#if total > matches.length}<span
      >Navigation limitée aux {matches.length} premiers résultats.</span
    >{/if}
  <button
    type="button"
    disabled={!matches.length}
    onclick={() => move(-1)}
    aria-label="Résultat précédent">Précédent</button
  >
  <button
    type="button"
    disabled={!matches.length}
    onclick={() => move(1)}
    aria-label="Résultat suivant">Suivant</button
  >
  <button type="button" onclick={onclose} aria-label="Fermer la recherche"
    >Fermer</button
  >
</div>
