<script lang="ts">
  import { trackLifecycle } from '../platform/lifecycle-diagnostics';
  import { onMount } from 'svelte';
  import {
    searchDocument,
    revealMatch,
    type DocumentSearchState,
    type SearchMatch,
  } from '../rendering/document-search';
  import IconButton from './IconButton.svelte';
  let {
    initial,
    onchange,
    onclose,
  }: {
    initial: DocumentSearchState;
    onchange: (state: DocumentSearchState) => void;
    onclose: () => void;
  } = $props();
  let query = $state('');
  let matches = $state<SearchMatch[]>([]);
  let index = $state(-1);
  let total = $state(0);
  let timer: number | undefined;
  let revealPending = false;
  const schedule = (scroll = false): void => {
    revealPending ||= scroll;
    window.clearTimeout(timer);
    timer = window.setTimeout(() => {
      timer = undefined;
      calculate(revealPending ? 0 : index, revealPending);
      revealPending = false;
    }, 100);
  };
  let previousRoot: HTMLElement | null = null;
  let clearMatch: (() => void) | undefined;
  const showMatch = (scroll: boolean): void => {
    clearMatch?.();
    const match = matches[index];
    clearMatch = match ? revealMatch(match, scroll) : undefined;
    onchange({ query, index });
  };
  const calculate = (preferredIndex: number, scroll: boolean): void => {
    const root = document.querySelector<HTMLElement>('.document');
    if (root !== previousRoot) {
      query = '';
      previousRoot = root;
    }
    const result = root
      ? searchDocument(root, query)
      : { matches: [], total: 0 };
    matches = result.matches;
    total = result.total;
    index = matches.length
      ? Math.min(matches.length - 1, Math.max(0, preferredIndex))
      : -1;
    showMatch(scroll);
  };
  const move = (delta: number): void => {
    if (!matches.length) return;
    index = (index + delta + matches.length) % matches.length;
    showMatch(true);
  };
  onMount(() => {
    const release = trackLifecycle('search');
    previousRoot = document.querySelector<HTMLElement>('.document');
    query = initial.query;
    calculate(initial.index, false);
    const observer = new window.MutationObserver(() => schedule());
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
    bind:value={query}
    oninput={(event) => {
      query = event.currentTarget.value;
      onchange({ query, index: 0 });
      schedule(true);
    }}
    onkeydown={(event) => {
      if (event.isComposing) return;
      if (event.key === 'Enter') {
        event.preventDefault();
        if (timer !== undefined) {
          window.clearTimeout(timer);
          timer = undefined;
          calculate(revealPending ? 0 : index, revealPending);
          revealPending = false;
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
  <IconButton
    icon="up"
    disabled={!matches.length}
    onclick={() => move(-1)}
    label="Résultat précédent"
  />
  <IconButton
    icon="down"
    disabled={!matches.length}
    onclick={() => move(1)}
    label="Résultat suivant"
  />
  <IconButton icon="close" label="Fermer la recherche" onclick={onclose} />
</div>
