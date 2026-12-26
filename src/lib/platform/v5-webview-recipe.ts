import { convertFileSrc } from '@tauri-apps/api/core';
import { tick } from 'svelte';
import { RESOURCE_PROTOCOL } from './tauri-resource-service';
import { lifecycleCounts } from './lifecycle-diagnostics';
import { SEARCH_HIGHLIGHT } from '../rendering/document-search';

export const runV5Recipe = async (): Promise<void> => {
  const checks: Record<string, boolean> = {};
  const signal = (name: string): void => {
    const image = new Image();
    image.src = convertFileSrc(
      `l09-report-v5-stage-${name}`,
      RESOURCE_PROTOCOL,
    );
  };
  const wait = async (test: () => boolean): Promise<void> => {
    const end = performance.now() + 12000;
    await tick();
    while (!test()) {
      if (performance.now() > end) throw new Error('timeout');
      await new Promise((resolve) => setTimeout(resolve, 25));
    }
    await tick();
  };
  const shortcut = (key: string, shiftKey = false): void => {
    window.dispatchEvent(
      new KeyboardEvent('keydown', {
        key,
        ctrlKey: true,
        shiftKey,
        bubbles: true,
        cancelable: true,
      }),
    );
  };
  const currentMatch = (): AbstractRange | undefined =>
    globalThis.CSS?.highlights?.get(SEARCH_HIGHLIGHT)?.values().next().value;
  const currentText = (): string | undefined =>
    currentMatch()?.toString() ?? window.getSelection()?.toString();
  try {
    await wait(
      () =>
        document.querySelector('.document h1')?.textContent ===
        'Entrée Unicode é',
    );
    checks.cold = true;
    checks.multiple =
      document.querySelector('.notice')?.textContent?.includes('1 fichier') ??
      false;
    await wait(
      () =>
        document.querySelector('.mdv-mermaid svg') !== null &&
        document.querySelector('.katex') !== null &&
        document.querySelector('.hljs-keyword') !== null,
    );
    checks.enriched = true;
    const root = document.querySelector<HTMLElement>('.document')!;
    shortcut('f');
    await wait(() => document.querySelector('#document-query') !== null);
    const input = document.querySelector<HTMLInputElement>('#document-query')!;
    checks.focus = document.activeElement === input;
    input.value = 'const';
    input.setSelectionRange(2, 2);
    input.dispatchEvent(new Event('input', { bubbles: true }));
    await wait(
      () =>
        document
          .querySelector('.document-search output')
          ?.textContent?.includes('/ 3') ?? false,
    );
    checks.search = currentText()?.toLowerCase() === 'const';
    checks.caret =
      document.activeElement === input &&
      input.selectionStart === 2 &&
      input.selectionEnd === 2;
    const first = currentMatch();
    input.dispatchEvent(
      new KeyboardEvent('keydown', {
        key: 'Enter',
        bubbles: true,
        cancelable: true,
      }),
    );
    await wait(
      () =>
        document.querySelector('.document-search output')?.textContent ===
        '2 / 3',
    );
    checks.next =
      !first ||
      (currentMatch() !== first && currentText()?.toLowerCase() === 'const');
    input.dispatchEvent(
      new KeyboardEvent('keydown', {
        key: 'Enter',
        shiftKey: true,
        bubbles: true,
        cancelable: true,
      }),
    );
    await tick();
    checks.previous =
      document.querySelector('.document-search output')?.textContent ===
        '1 / 3' &&
      (!first || currentMatch() === first);
    input.value = 'ecole';
    input.dispatchEvent(new Event('input', { bubbles: true }));
    await wait(
      () =>
        document.querySelector('.document-search output')?.textContent ===
        '0 / 0',
    );
    checks.accents = !currentMatch();
    input.value = 'greeting';
    input.dispatchEvent(new Event('input', { bubbles: true }));
    await wait(
      () =>
        document.querySelector('.document-search output')?.textContent ===
        '1 / 1',
    );
    checks.code = currentText() === 'greeting';
    checks.intact =
      root.querySelector('svg') !== null &&
      root.querySelector('math') !== null &&
      root.querySelector('a[data-mdv-link]') !== null;
    input.dispatchEvent(
      new KeyboardEvent('keydown', {
        key: 'Escape',
        bubbles: true,
        cancelable: true,
      }),
    );
    await wait(() => document.querySelector('#document-query') === null);
    checks.closefocus = document.activeElement === root && !currentMatch();
    shortcut('+');
    await tick();
    checks.zoom =
      document
        .querySelector<HTMLElement>('.viewer-shell')!
        .style.getPropertyValue('--reader-zoom') === '110%';
    shortcut('0');
    shortcut('t', true);
    await tick();
    checks.theme = document.querySelector('.theme-dark') !== null;
    signal('warm-ready');
    await wait(
      () =>
        document.querySelector('.document h1')?.textContent ===
        'Ouverture à chaud',
    );
    checks.warm = true;
    signal('warm-observed');
    await wait(() => document.querySelector('.error-notice') !== null);
    checks.errorpreserves =
      document.querySelector('.document h1')?.textContent ===
      'Ouverture à chaud';
    signal('error-observed');
    await wait(
      () =>
        document.querySelector('.document h1')?.textContent ===
        'Entrée Unicode é',
    );
    checks.reopened = true;
    shortcut('f');
    await wait(() => document.querySelector('#document-query') !== null);
    const reloadQuery =
      document.querySelector<HTMLInputElement>('#document-query')!;
    reloadQuery.value = 'greeting';
    reloadQuery.dispatchEvent(new Event('input', { bubbles: true }));
    await wait(
      () =>
        document.querySelector('.document-search output')?.textContent ===
        '1 / 1',
    );
    signal('reload-ready');
    await wait(
      () =>
        document.querySelector('.document h1')?.textContent ===
        'Rechargement combiné',
    );
    await wait(
      () =>
        reloadQuery.value === '' &&
        document.querySelector('.document-search output')?.textContent ===
          '0 / 0',
    );
    checks.reloadsearch = !currentMatch();
    await wait(
      () =>
        document.querySelector('.mdv-mermaid svg') !== null &&
        document.querySelector('.katex') !== null &&
        document.querySelector('.hljs-keyword') !== null,
    );
    checks.reloadrich = true;
    reloadQuery.dispatchEvent(
      new KeyboardEvent('keydown', {
        key: 'Escape',
        bubbles: true,
        cancelable: true,
      }),
    );
    signal('reload-observed');
    await wait(
      () =>
        document.querySelector('.document h1')?.textContent ===
        'Entrée Unicode é',
    );
    checks.reloadrestored = true;
    for (let i = 0; i < 50; i++) {
      shortcut('w');
      await wait(() => document.querySelector('.document') === null);
      shortcut('o');
      await wait(
        () =>
          document.querySelector('.document h1')?.textContent ===
          'Entrée Unicode é',
      );
    }
    await wait(() => lifecycleCounts().enrichment === 0);
    checks.cycles =
      lifecycleCounts().watch === 1 &&
      lifecycleCounts().section === 1 &&
      lifecycleCounts().search === 0;
    shortcut('w');
    await wait(() => document.querySelector('.document') === null);
    checks.cleanup = Object.values(lifecycleCounts()).every(
      (count) => count === 0,
    );
    signal('cycles-observed');
  } catch (error) {
    console.error(error);
    checks.completed = false;
  }
  const image = new Image();
  image.src = convertFileSrc(
    `l09-report-v5_${Object.entries(checks)
      .map(([name, ok]) => `${name}-${ok ? 'ok' : 'fail'}`)
      .join('_')}`,
    RESOURCE_PROTOCOL,
  );
};
