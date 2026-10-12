import { convertFileSrc } from '@tauri-apps/api/core';
import { tick } from 'svelte';
import { TauriPreferenceService } from './tauri-preference-service';
import { RESOURCE_PROTOCOL } from './tauri-resource-service';

// Test-only WebKit layout recipe; excluded from the normal release branch.
export async function runLayoutRecipe(): Promise<void> {
  const checks: Record<string, boolean> = {};
  const report = (name: string): void => {
    const image = new Image();
    image.src = convertFileSrc(`l09-report-layout-${name}`, RESOURCE_PROTOCOL);
  };
  const wait = async (predicate: () => boolean): Promise<void> => {
    const deadline = performance.now() + 12000;
    await tick();
    while (!predicate()) {
      if (performance.now() > deadline) throw new Error('timeout');
      await new Promise((resolve) => setTimeout(resolve, 40));
    }
    await tick();
  };
  const pref = new TauriPreferenceService();
  try {
    const restore = (await pref.load()).reading.tocWidth === 400;
    if (restore) {
      checks.restored = document.querySelector('.document') === null;
      document.querySelector<HTMLButtonElement>('.open-recent')!.click();
    } else
      document.querySelector<HTMLButtonElement>('.actions .primary')!.click();
    await wait(
      () => document.querySelectorAll('.mdv-mermaid svg').length === 2,
    );
    await document.fonts.ready;
    const separator = document.querySelector<HTMLElement>('.toc-resizer')!;
    const pane = document.querySelector<HTMLElement>('.toc-pane')!;
    checks.sidebar = getComputedStyle(separator).display !== 'none';
    if (restore)
      checks.widthrestored =
        Math.abs(pane.getBoundingClientRect().width - 400) < 2;
    const table = document.querySelector<HTMLElement>('.document table')!;
    checks.table =
      table.scrollWidth > table.clientWidth &&
      Array.from(table.querySelectorAll('th,td')).every(
        (cell) => cell.getBoundingClientRect().width >= 8 * 8,
      );
    table.scrollLeft = table.scrollWidth;
    checks.tablescroll = table.scrollLeft > 0;
    table.scrollLeft = 0;
    checks.noglobaloverflow =
      document.documentElement.scrollWidth ===
        document.documentElement.clientWidth &&
      document.querySelector<HTMLElement>('.reader')!.scrollWidth ===
        document.querySelector<HTMLElement>('.reader')!.clientWidth;
    checks.edges = Array.from(
      document.querySelectorAll('.flowchart-link'),
    ).every((edge) => getComputedStyle(edge).fill === 'none');
    const nodes = Array.from(
      document.querySelectorAll<SVGGElement>('.mdv-mermaid .node'),
    );
    checks.labels =
      nodes.length >= 9 &&
      nodes.every((node) => {
        const box = node.querySelector('rect')!.getBoundingClientRect();
        const label = node.querySelector('text')!.getBoundingClientRect();
        return (
          label.left >= box.left - 1 &&
          label.right <= box.right + 1 &&
          label.top >= box.top - 1 &&
          label.bottom <= box.bottom + 1
        );
      });
    checks.diagramoverflow =
      document.querySelector<HTMLElement>('.mdv-mermaid')!.scrollWidth >
      document.querySelector<HTMLElement>('.mdv-mermaid')!.clientWidth;
    const actors = Array.from(
      document.querySelectorAll<SVGTextElement>('.mdv-mermaid text.actor'),
    );
    const actorRects = Array.from(
      document.querySelectorAll<SVGRectElement>('.mdv-mermaid rect.actor'),
    ).map((rect) => rect.getBoundingClientRect());
    checks.actors =
      actors.length > 0 &&
      actors.every((actor) => {
        const text = actor.getBoundingClientRect();
        return (
          getComputedStyle(actor).stroke === 'none' &&
          actorRects.some(
            (rect) =>
              text.left >= rect.left &&
              text.right <= rect.right &&
              text.top >= rect.top &&
              text.bottom <= rect.bottom,
          )
        );
      });
    checks.markers = Array.from(document.querySelectorAll('marker')).every(
      (marker) =>
        marker.hasAttribute('markerWidth') &&
        marker.hasAttribute('markerHeight'),
    );
    checks.inert = !document.querySelector(
      '.mdv-mermaid style,.mdv-mermaid [style],.mdv-mermaid foreignObject,.mdv-mermaid script,.mdv-mermaid [href]',
    );
    report(
      'debug_' +
        encodeURIComponent(
          JSON.stringify({
            table: [table.clientWidth, table.scrollWidth],
            nodes: nodes.map((n) => ({
              label: n.querySelector('text')?.outerHTML,
              transform: n.querySelector('.label')?.getAttribute('transform'),
              rect: n.querySelector('rect')?.outerHTML,
            })),
          }),
        ),
    );
    if (!restore) {
      separator.focus();
      separator.dispatchEvent(
        new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }),
      );
      await wait(() => pane.getBoundingClientRect().width > 320);
      checks.keyboard = true;
      separator.dispatchEvent(
        new KeyboardEvent('keydown', { key: 'Home', bubbles: true }),
      );
      await wait(() => pane.getBoundingClientRect().width === 192);
      checks.minimum = true;
      // Native XTest driver drags the visible separator to 400 px.
      const handle = separator.getBoundingClientRect();
      report(
        `ready-drag-x-${Math.round(handle.left + handle.width / 2)}-y-${Math.round(handle.top + 20)}`,
      );
      await wait(() => pane.getBoundingClientRect().width === 400);
      await wait(() => separator.getAttribute('aria-valuenow') === '400');
      await wait(() => !pane.classList.contains('resizing'));
      const deadline = performance.now() + 5000;
      while ((await pref.load()).reading.tocWidth !== 400) {
        if (performance.now() > deadline) throw new Error('width not saved');
        await new Promise((r) => setTimeout(r, 50));
      }
      checks.dragpersisted = true;
      document.querySelector<HTMLElement>('.mdv-mermaid')!.scrollIntoView();
      report('ready-screenshot');
      await wait(() => window.innerWidth === 961);
      const oldDiagram = document.querySelector('.mdv-mermaid svg')!.id;
      const theme =
        document.querySelector<HTMLSelectElement>('.actions select')!;
      theme.value = 'dark';
      theme.dispatchEvent(new Event('change', { bubbles: true }));
      await wait(
        () => document.querySelector('.mdv-mermaid svg')!.id !== oldDiagram,
      );
      await wait(
        () => document.querySelectorAll('.mdv-mermaid svg').length === 2,
      );
      checks.dark =
        document.querySelector('.theme-dark') !== null &&
        Array.from(document.querySelectorAll('.flowchart-link')).every(
          (edge) => getComputedStyle(edge).fill === 'none',
        );
      document
        .querySelectorAll<HTMLElement>('.mdv-mermaid')[1]!
        .scrollIntoView();
      report('ready-dark');
      await wait(() => window.innerWidth === 640);
      checks.stacked =
        getComputedStyle(separator).display === 'none' &&
        pane.getBoundingClientRect().top <
          document.querySelector('.document')!.getBoundingClientRect().top;
      for (let i = 0; i < 10; i++)
        document
          .querySelector<HTMLButtonElement>('[aria-label="Augmenter le zoom"]')!
          .click();
      await tick();
      checks.smallzoom =
        document
          .querySelector<HTMLElement>('.viewer-shell')!
          .style.getPropertyValue('--reader-zoom') === '200%' &&
        table.scrollWidth > table.clientWidth &&
        document.querySelector<HTMLElement>('.reader')!.scrollWidth ===
          document.querySelector<HTMLElement>('.reader')!.clientWidth;
      table.scrollIntoView();
      report('ready-small');
      await wait(() => window.innerWidth === 960);
      checks.widthafterresize =
        Math.abs(pane.getBoundingClientRect().width - 400) < 2;
    }
  } catch (error) {
    checks.exception = false;
    report('error_' + encodeURIComponent(String(error)));
  }
  report(
    Object.entries(checks)
      .map(([key, ok]) => `${key}-${ok ? 'ok' : 'fail'}`)
      .join('_'),
  );
}
