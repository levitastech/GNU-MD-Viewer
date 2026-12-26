// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';
import {
  SEARCH_HIGHLIGHT,
  searchDocument,
  revealMatch,
} from './document-search';
import { renderMarkdown } from '../markdown/engine';
import { sanitizeDocumentHtml } from './sanitize';
const rootFor = (html: string): HTMLElement => {
  const root = document.createElement('article');
  root.innerHTML = html;
  document.body.replaceChildren(root);
  return root;
};
describe('recherche littérale rendue L20', () => {
  it('surligne le résultat sans modifier la sélection du champ', () => {
    const root = rootFor('<p><span>Bon</span>jour</p><p>Bonjour</p>');
    const input = document.createElement('input');
    input.value = 'Bonjour';
    document.body.prepend(input);
    input.focus();
    input.setSelectionRange(2, 5, 'backward');
    const highlights = new Map<string, Set<Range>>();
    vi.stubGlobal('CSS', { highlights });
    vi.stubGlobal(
      'Highlight',
      class extends Set<Range> {
        constructor(range: Range) {
          super([range]);
        }
      },
    );
    const selection = vi.spyOn(window.getSelection()!, 'addRange');
    try {
      const [first, second] = searchDocument(root, input.value).matches;
      const clearFirst = revealMatch(first!);
      expect(highlights.get(SEARCH_HIGHLIGHT)?.has(first!.range)).toBe(true);
      clearFirst?.();
      const clearSecond = revealMatch(second!);
      expect(highlights.get(SEARCH_HIGHLIGHT)?.has(second!.range)).toBe(true);
      expect(document.activeElement).toBe(input);
      expect([
        input.selectionStart,
        input.selectionEnd,
        input.selectionDirection,
      ]).toEqual([2, 5, 'backward']);
      expect(selection).not.toHaveBeenCalled();
      clearSecond?.();
      expect(highlights.has(SEARCH_HIGHLIGHT)).toBe(false);
      expect(root.innerHTML).toBe('<p><span>Bon</span>jour</p><p>Bonjour</p>');
    } finally {
      selection.mockRestore();
      vi.unstubAllGlobals();
    }
  });

  it('conserve le curseur de recherche lorsque la sélection déplace le focus', () => {
    const root = rootFor('<p>École ECOLE</p>');
    const input = document.createElement('input');
    input.value = 'ec';
    document.body.prepend(input);
    input.focus();
    input.setSelectionRange(2, 2);
    const selection = window.getSelection()!;
    const addRange = selection.addRange.bind(selection);
    const spy = vi.spyOn(selection, 'addRange').mockImplementation((range) => {
      input.blur();
      addRange(range);
    });
    try {
      revealMatch(searchDocument(root, 'ec').matches[0]!);
      expect(document.activeElement).toBe(input);
      expect(input.value).toBe('ec');
      expect([input.selectionStart, input.selectionEnd]).toEqual([2, 2]);
      expect(root.innerHTML).toBe('<p>École ECOLE</p>');
    } finally {
      spy.mockRestore();
    }
  });
  it('traverse les spans sans altérer code, attributs ou liens', () => {
    const root = rootFor(
      '<pre><code><span>Con</span>st café</code></pre><p><a data-mdv-link="secret.md">CONST</a></p>',
    );
    const before = root.innerHTML;
    const found = searchDocument(root, 'const').matches;
    expect(found.map((m) => m.range.toString())).toEqual(['Const', 'CONST']);
    const clear = revealMatch(found[0]!);
    expect(window.getSelection()?.toString()).toBe('Const');
    clear?.();
    expect(window.getSelection()?.toString()).toBe('');
    expect(root.innerHTML).toBe(before);
    expect(searchDocument(root, 'secret').matches).toHaveLength(0);
    expect(searchDocument(root, 'caféCONST').matches).toHaveLength(0);
  });
  it('conserve accents, normalise Unicode et ne traite pas les regex', () => {
    const root = rootFor('<p>École e\u0301cole ECOLE [a.*] 😀</p>');
    expect(
      searchDocument(root, 'école').matches.map((m) => m.range.toString()),
    ).toEqual(['École', 'e\u0301cole']);
    expect(
      searchDocument(root, 'ecole').matches.map((m) => m.range.toString()),
    ).toEqual(['ECOLE']);
    expect(searchDocument(root, '[a.*]').matches).toHaveLength(1);
    expect(searchDocument(root, '😀').matches[0]?.range.toString()).toBe('😀');
    expect(searchDocument(root, '').matches).toHaveLength(0);
    expect(searchDocument(root, 'absent').matches).toHaveLength(0);
  });
  it('exclut maths, diagrammes et texte caché, inclut le code', () => {
    const root = rootFor(
      '<p>visible</p><span hidden>secret</span><span aria-hidden="true">secret</span><div class="mdv-mermaid"><pre>secret</pre><svg><text>secret</text></svg></div><span class="mdv-math">secret</span><pre><code>secret</code></pre>',
    );
    expect(searchDocument(root, 'secret').matches).toHaveLength(1);
  });
  it('cherche dans le rendu sanitisé, jamais dans les URL et sources Markdown', () => {
    const root = rootFor(
      sanitizeDocumentHtml(
        renderMarkdown(
          '# Lecture\n\n[bonjour](https://example.test/cache)\n\n```js\nconst x = 1;\n```',
        ).html,
      ),
    );
    expect(searchDocument(root, 'cache').matches).toHaveLength(0);
    expect(searchDocument(root, 'bonjour').matches).toHaveLength(1);
    expect(searchDocument(root, 'const x').matches).toHaveLength(1);
  });
  it('borne les ranges mais compte tous les résultats', () => {
    const root = rootFor('<p>' + 'a '.repeat(6000) + '</p>');
    const result = searchDocument(root, 'a');
    expect(result.total).toBe(6000);
    expect(result.matches).toHaveLength(5000);
    expect(result.matches.at(-1)?.range.toString()).toBe('a');
  });
  it('inclut les sources de fallback visibles mais pas les sorties enrichies', () => {
    const root = rootFor(
      '<div class="mdv-mermaid" data-mdv-fallback="true"><p>Erreur locale</p><pre>visible fallback</pre></div><span class="mdv-math" data-mdv-fallback="true">visible fallback</span><span class="mdv-math"><math>visible fallback</math></span>',
    );
    expect(searchDocument(root, 'visible fallback').total).toBe(2);
    expect(searchDocument(root, 'Erreur locale').total).toBe(1);
  });
});
