<script lang="ts">
  import {
    clampTocWidth,
    DEFAULT_TOC_WIDTH,
    MIN_TOC_WIDTH,
  } from '../state/toc-width';
  import type { HeadingEntry } from '../contracts/document';

  interface Props {
    width?: number;
    onwidth?: (width: number) => void;
    onwidthcommit?: () => void;
    headings: readonly HeadingEntry[];
    onselect: (heading: HeadingEntry) => void;
    active: string | null;
    visible?: boolean;
    onvisible?: (visible: boolean) => void;
  }

  let {
    width = DEFAULT_TOC_WIDTH,
    onwidth = () => {},
    onwidthcommit = () => {},
    headings,
    onselect,
    active,
    visible = true,
    onvisible = () => {},
  }: Props = $props();
  let pane = $state<HTMLElement>();
  let actualWidth = $state(DEFAULT_TOC_WIDTH);
  let maxWidth = $state(600);
  let drag = $state<{
    id: number;
    start: number;
    width: number;
    saved: number;
  } | null>(null);
  $effect(() => {
    const element = pane;
    if (!element) return;
    const observer = new ResizeObserver(() => {
      actualWidth = Math.round(element.getBoundingClientRect().width);
      maxWidth = clampTocWidth(600, element.parentElement!.clientWidth);
    });
    observer.observe(element);
    observer.observe(element.parentElement!);
    return () => observer.disconnect();
  });
  const resize = (value: number): void => {
    if (pane) onwidth(clampTocWidth(value, pane.parentElement!.clientWidth));
  };
  const startResize = (event: PointerEvent): void => {
    if (event.button !== 0 || drag) return;
    event.preventDefault();
    const handle = event.currentTarget as HTMLElement;
    handle.focus({ preventScroll: true });
    handle.setPointerCapture(event.pointerId);
    drag = {
      id: event.pointerId,
      start: event.clientX,
      width: actualWidth,
      saved: width,
    };
  };
  const endResize = (event: PointerEvent, cancel = false): void => {
    if (!drag || event.pointerId !== drag.id) return;
    const saved = drag.saved;
    drag = null;
    const handle = event.currentTarget as HTMLElement;
    if (handle.hasPointerCapture(event.pointerId))
      handle.releasePointerCapture(event.pointerId);
    if (cancel) onwidth(saved);
    else onwidthcommit();
  };
  const resizeKey = (event: KeyboardEvent): void => {
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    const value = {
      ArrowLeft: actualWidth - 16,
      ArrowRight: actualWidth + 16,
      Home: MIN_TOC_WIDTH,
      End: maxWidth,
    }[event.key];
    if (value === undefined) return;
    event.preventDefault();
    resize(value);
    onwidthcommit();
  };
</script>

{#if headings.length > 0}
  <div class="toc-pane" class:resizing={drag !== null} bind:this={pane}>
    <nav
      id="table-of-contents"
      class="table-of-contents"
      aria-label="Table des matières"
    >
      <button
        type="button"
        aria-expanded={visible}
        onclick={() => {
          onvisible(!visible);
        }}>Sommaire {visible ? '−' : '+'}</button
      >
      {#if visible}
        <ol>
          {#each headings as heading (heading.id)}
            <li style:--heading-level={heading.level}>
              <button
                type="button"
                aria-current={heading.id === active ? 'location' : undefined}
                onclick={() => onselect(heading)}
              >
                {heading.text || 'Section sans titre'}
              </button>
            </li>
          {/each}
        </ol>
      {/if}
    </nav>
    <!-- WAI-ARIA window splitter: focusable separator with arrow-key resizing. -->
    <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
    <div
      class="toc-resizer"
      role="separator"
      aria-label="Largeur du sommaire"
      aria-orientation="vertical"
      aria-controls="table-of-contents"
      aria-valuemin={MIN_TOC_WIDTH}
      aria-valuemax={maxWidth}
      aria-valuenow={actualWidth}
      aria-valuetext={`${actualWidth} pixels`}
      tabindex="0"
      title="Glisser pour ajuster · Flèches gauche/droite · Double-clic pour réinitialiser"
      onpointerdown={startResize}
      onpointermove={(event) => {
        if (drag && event.pointerId === drag.id)
          resize(drag.width + event.clientX - drag.start);
      }}
      onpointerup={(event) => endResize(event)}
      onpointercancel={(event) => endResize(event, true)}
      onlostpointercapture={(event) => endResize(event)}
      onkeydown={resizeKey}
      ondblclick={() => {
        onwidth(DEFAULT_TOC_WIDTH);
        onwidthcommit();
      }}
    ></div>
  </div>
{/if}
