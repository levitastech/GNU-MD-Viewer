/** Literal search over rendered text. Ranges never rewrite sanitized markup. */
export interface SearchMatch {
  readonly range: Range;
  readonly target: Element;
}
export interface SearchResults {
  readonly matches: SearchMatch[];
  readonly total: number;
}
export const MAX_SEARCH_RANGES = 5000;
export const SEARCH_HIGHLIGHT = 'mdv-search-current';
const excluded = 'script,style,[hidden],[aria-hidden="true"]';
const boundary = 'p,pre,li,h1,h2,h3,h4,h5,h6,td,th,blockquote';
// NFD preserves accents and matches canonical Unicode equivalents. Fold both
// forms of Greek sigma; no locale-sensitive Turkish casing or accent removal.
const fold = (value: string): string =>
  value.normalize('NFD').toLowerCase().replace(/ς/g, 'σ');
export function searchDocument(
  root: HTMLElement,
  query: string,
): SearchResults {
  if (!query) return { matches: [], total: 0 };
  const needle = fold(query);
  const groups: { owner: Element; nodes: Text[] }[] = [];
  const walker = root.ownerDocument.createTreeWalker(
    root,
    NodeFilter.SHOW_TEXT,
  );
  let current: Node | null;
  while ((current = walker.nextNode())) {
    const node = current as Text;
    const parent = node.parentElement;
    if (!parent || parent.closest(excluded)) continue;
    const enrichment = parent.closest('.mdv-math,.mdv-mermaid');
    if (enrichment && enrichment.getAttribute('data-mdv-fallback') !== 'true')
      continue;
    const owner = parent.closest(boundary) ?? root;
    const last = groups.at(-1);
    if (last?.owner === owner) last.nodes.push(node);
    else groups.push({ owner, nodes: [node] });
  }
  const matches: SearchMatch[] = [];
  let total = 0;
  for (const group of groups) {
    const text = group.nodes.map((node) => fold(node.data)).join('');
    const endpoints: { offset: number; end: boolean; range: Range }[] = [];
    let offset = 0;
    while ((offset = text.indexOf(needle, offset)) !== -1) {
      // Plain e must not match the base of é, including decomposed input.
      if (!/\p{M}/u.test(text[offset + needle.length] ?? '')) {
        total++;
        if (matches.length < MAX_SEARCH_RANGES) {
          const range = root.ownerDocument.createRange();
          matches.push({ range, target: group.owner });
          endpoints.push(
            { offset, end: false, range },
            { offset: offset + needle.length, end: true, range },
          );
        }
      }
      offset += needle.length;
    }
    // Map just the retained range endpoints in one linear scan. Never allocate
    // an object per character (a 20 MB document can contain millions of them).
    let normalized = 0;
    let endpoint = 0;
    for (const node of group.nodes) {
      let raw = 0;
      for (const char of node.data) {
        if (endpoint === endpoints.length) break;
        const next = normalized + fold(char).length;
        while (endpoint < endpoints.length) {
          const point = endpoints[endpoint]!;
          if (point.end ? point.offset > next : point.offset >= next) break;
          if (point.end) point.range.setEnd(node, raw + char.length);
          else point.range.setStart(node, raw);
          endpoint++;
        }
        normalized = next;
        raw += char.length;
      }
      if (endpoint === endpoints.length) break;
    }
  }
  return { matches, total };
}
export interface DocumentSearchState {
  readonly query: string;
  readonly index: number;
}

export function revealMatch(
  match: SearchMatch,
  scroll = true,
): (() => void) | undefined {
  if (scroll)
    match.target.scrollIntoView?.({ block: 'center', behavior: 'instant' });
  const highlights = globalThis.CSS?.highlights;
  if (highlights && typeof Highlight === 'function') {
    highlights.set(SEARCH_HIGHLIGHT, new Highlight(match.range));
    return () => highlights.delete(SEARCH_HIGHLIGHT);
  }

  const document = match.range.startContainer.ownerDocument;
  const active = document?.activeElement;
  const input = active instanceof HTMLInputElement ? active : null;
  const caret = input?.selectionStart;
  const end = input?.selectionEnd;
  const direction = input?.selectionDirection;
  const selection = document?.getSelection();
  if (!selection) return;
  selection.removeAllRanges();
  selection.addRange(match.range);
  // WebKit changes the keyboard selection when a document Range is selected,
  // even while accessibility still reports the search input as focused.
  if (input && caret != null && end != null) {
    input.focus({ preventScroll: true });
    input.setSelectionRange(caret, end, direction ?? undefined);
  }
  return () => {
    if (selection.rangeCount && selection.getRangeAt(0) === match.range) {
      selection.removeRange(match.range);
    }
  };
}
