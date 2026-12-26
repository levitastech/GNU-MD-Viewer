<script lang="ts">
  import { invoke } from '@tauri-apps/api/core';
  import type { AppError, DocumentSelection } from './lib/contracts/document';
  import { onDestroy, onMount, tick } from 'svelte';
  import {
    TauriPreferenceService,
    type ReadingPreferences,
    type Recent,
  } from './lib/platform/tauri-preference-service';
  import { watchDocument } from './lib/state/watch-document';
  import {
    capturePosition,
    restorePosition,
    type ReadingPosition,
  } from './lib/rendering/reading-position';
  import type { Component } from 'svelte';
  import type { ResourceService } from './lib/contracts/document';

  import { APP_NAME, APP_VERSION, BOOTSTRAP_MESSAGE } from './lib/app/metadata';
  import { keyboardCommand, type Command } from './lib/app/commands';
  import DocumentSearch from './lib/components/DocumentSearch.svelte';
  import DocumentTabs from './lib/components/DocumentTabs.svelte';
  import IconButton from './lib/components/IconButton.svelte';
  import ReaderSettings from './lib/components/ReaderSettings.svelte';
  import type { DocumentSearchState } from './lib/rendering/document-search';
  import ActionBar from './lib/components/ActionBar.svelte';
  import DocumentView from './lib/components/DocumentView.svelte';
  import TableOfContents from './lib/components/TableOfContents.svelte';
  import { DEFAULT_TOC_WIDTH } from './lib/state/toc-width';
  import type { HeadingEntry } from './lib/contracts/document';
  import { MarkdownRenderService } from './lib/markdown/engine';
  import { navigateDocument } from './lib/rendering/document-navigation';
  import {
    changeReadingZoom,
    isDarkTheme,
    observeSystemTheme,
    type DocumentLayout,
    type ThemeMode,
  } from './lib/state/reading-preferences';
  import { TauriDocumentService } from './lib/platform/tauri-document-service';
  import {
    isExternalHttpUrl,
    TauriExternalLinkService,
  } from './lib/platform/tauri-link-service';
  import { TauriResourceService } from './lib/platform/tauri-resource-service';
  import { OpenCoordinator } from './lib/state/open-coordinator';
  import {
    INITIAL_VIEWER_STATE,
    ViewerController,
    type ViewerState,
  } from './lib/state/viewer-controller';

  let destroyed = false;
  let Harness: Component | null = null;
  let state: ViewerState = INITIAL_VIEWER_STATE;
  interface ReaderTab {
    id: number;
    controller: ViewerController;
    position: ReadingPosition | null;
    savedSession: NonNullable<ViewerState['active']>['sessionId'] | null;
    search: DocumentSearchState | null;
  }
  let nextTabId = 0;
  let tabs: ReaderTab[] = [];
  let activeTab: ReaderTab | null = null;
  let pendingTab: ReaderTab | null = null;
  let failedOpen: ViewerState | null = null;
  let settingsDialog: HTMLDialogElement | undefined;
  const documents = new TauriDocumentService();
  const renderer = new MarkdownRenderService();
  let stopEntries: (() => void) | null = null;
  let stopWatch: (() => void) | null = null;
  let watchedSession: string | null = null;
  let unsubscribe: (() => void) | null = null;
  let linkNotice = '';
  let theme: ThemeMode = 'system';
  let systemDark = false;
  let stopSystemTheme: (() => void) | null = null;
  let zoom = 100;
  let tocVisible = true;
  let tocWidth = DEFAULT_TOC_WIDTH;
  let documentLayout: DocumentLayout = 'windows';
  let recentFiles: readonly Recent[] = [];
  let preferenceNotice = '';
  let preferencesWritable = true;
  const preferences = new TauriPreferenceService();
  let saves: Promise<void> = Promise.resolve();
  const refreshRecents = async (): Promise<void> => {
    try {
      const view = await preferences.load();
      recentFiles = view.recents;
      preferenceNotice = view.notice ?? '';
      preferencesWritable = view.writable;
    } catch {
      preferenceNotice = 'Préférences locales indisponibles.';
    }
  };
  const persistReading = (reading: Partial<ReadingPreferences>): void => {
    saves = saves
      .then(() => preferences.save(reading))
      .catch(() => {
        preferenceNotice = 'Préférences non enregistrées.';
      });
  };
  const forgetRecent = async (id?: string): Promise<void> => {
    try {
      if (id) await preferences.forget(id);
      else await preferences.clear();
      await refreshRecents();
    } catch {
      preferenceNotice =
        'Historique non modifié : configuration inaccessible ou plus récente.';
    }
  };
  let searchVisible = false;
  let openingNewWindow = false;
  let helpVisible = false;
  let activeSection: string | null = null;
  const links = new TauriExternalLinkService();
  const resources: ResourceService = new TauriResourceService();

  $: showTabs =
    state.active !== null && (documentLayout === 'tabs' || tabs.length > 1);
  $: busy =
    state.phase === 'opening' || openingNewWindow || pendingTab !== null;
  $: tabLabels = tabs.flatMap(({ id, controller }) =>
    controller.current.active
      ? [{ id, label: controller.current.active.displayName }]
      : [],
  );
  $: visibleError = failedOpen?.error ?? state.error;
  $: ignoredPaths = failedOpen?.ignoredPaths ?? state.ignoredPaths;

  const createTab = (): ReaderTab => ({
    id: ++nextTabId,
    controller: new ViewerController(
      documents,
      new OpenCoordinator(documents, renderer, resources),
    ),
    position: null,
    savedSession: null,
    search: null,
  });
  const readingContainer = () => document.querySelector<HTMLElement>('.reader');
  const restoreTabPosition = (
    tab: ReaderTab,
    position: ReadingPosition | null,
  ): void => {
    const session = tab.controller.current.active?.sessionId;
    void tick().then(() => {
      if (activeTab !== tab || state.active?.sessionId !== session) return;
      const reader = readingContainer();
      if (position) restorePosition(reader, position);
      else if (reader && !state.active?.initialAnchor) reader.scrollTop = 0;
    });
  };
  const activateTab = (tab: ReaderTab): void => {
    if (activeTab === tab) return;
    if (activeTab && state.active) {
      activeTab.position = capturePosition(readingContainer());
      activeTab.savedSession = state.active.sessionId;
    }

    unsubscribe?.();
    stopWatch?.();
    stopWatch = null;
    watchedSession = null;
    activeSection = null;
    state = INITIAL_VIEWER_STATE;
    activeTab = tab;
    const saved = tab.savedSession === tab.controller.current.active?.sessionId;
    if (!saved) tab.search = null;
    searchVisible = tab.search !== null;
    linkNotice = '';
    failedOpen = null;

    const controller = tab.controller;
    unsubscribe = controller.subscribe((next) => {
      const previous = state.active;
      const session = next.active?.sessionId ?? null;
      const changedDocument = session !== watchedSession;
      if (changedDocument && previous) {
        const position =
          next.active?.displayName === previous.displayName
            ? capturePosition(readingContainer())
            : null;
        restoreTabPosition(tab, position);
      }

      state = next;
      if (!changedDocument) return;
      tabs = [...tabs];
      stopWatch?.();
      watchedSession = session;
      if (session) {
        void refreshRecents();
        stopWatch = watchDocument(
          () =>
            controller.current.phase === 'ready'
              ? documents.poll(session)
              : Promise.resolve(false),
          () => controller.reload(),
          (error) => controller.reportWatchError(error, session),
        );
      } else {
        stopWatch = null;
      }
    });
    restoreTabPosition(tab, saved ? tab.position : null);
  };

  const focusTab = (id: number): void => {
    void tick().then(() => {
      if (activeTab?.id !== id) return;
      (
        document.getElementById(`reader-tab-${id}`) ??
        document.getElementById('open-document')
      )?.focus();
    });
  };

  const openReading = async (
    open: (controller: ViewerController) => Promise<void>,
  ): Promise<void> => {
    if (!activeTab || pendingTab || openingNewWindow) return;
    failedOpen = null;
    linkNotice = '';
    if (documentLayout !== 'tabs' || !activeTab.controller.current.active) {
      await open(activeTab.controller);
      return;
    }
    const tab = createTab();
    pendingTab = tab;
    try {
      await open(tab.controller);
      const result = tab.controller.current;
      if (destroyed || !result.active) {
        if (!destroyed && result.error) failedOpen = result;
        return;
      }
      // A vacant reader may have been closed while the new file was opening.
      if (activeTab && !activeTab.controller.current.active)
        tabs = tabs.filter((existing) => existing !== activeTab);
      tabs = [...tabs, tab];
      activateTab(tab);
      focusTab(tab.id);
    } finally {
      if (!tabs.includes(tab)) await tab.controller.close();
      pendingTab = null;
    }
  };

  const selectTab = (id: number): void => {
    const tab = tabs.find((entry) => entry.id === id);
    if (tab) activateTab(tab);
  };

  const cycleTabs = (delta: number): void => {
    if (tabs.length < 2) return;
    const current = tabs.findIndex((tab) => tab === activeTab);
    const next = tabs[(current + delta + tabs.length) % tabs.length]!;
    activateTab(next);
    focusTab(next.id);
  };

  const closeTab = (id: number): void => {
    const index = tabs.findIndex((tab) => tab.id === id);
    if (index < 0) return;
    const tab = tabs[index]!;
    tabs = tabs.filter((entry) => entry !== tab);
    if (!tabs.length) tabs = [createTab()];
    if (tab === activeTab) {
      const neighbour = tabs[Math.min(index, tabs.length - 1)]!;
      activateTab(neighbour);
      focusTab(neighbour.id);
    } else if (activeTab) {
      focusTab(activeTab.id);
    }
    void tab.controller.close();
  };

  onMount(async () => {
    if (import.meta.env.VITE_L04_HARNESS === '1') {
      Harness = (await import('./lib/platform/L04WebviewHarness.svelte'))
        .default;
      return;
    }
    if (import.meta.env.VITE_L09_HARNESS === '1') {
      Harness = (await import('./lib/platform/L09WebviewHarness.svelte'))
        .default;
      return;
    }

    try {
      const view = await preferences.load();
      theme = view.reading.theme;
      zoom = view.reading.zoom;
      tocVisible = view.reading.tocVisible;
      tocWidth = view.reading.tocWidth;
      documentLayout = view.reading.documentLayout;
      recentFiles = view.recents;
      preferenceNotice = view.notice ?? '';
      preferencesWritable = view.writable;
    } catch {
      preferenceNotice = 'Préférences locales indisponibles.';
    }
    if (destroyed) return;
    stopSystemTheme = observeSystemTheme(
      window.matchMedia('(prefers-color-scheme: dark)'),
      (dark) => {
        systemDark = dark;
      },
    );
    const tab = createTab();
    tabs = [tab];
    activateTab(tab);
    let stopped = false;
    let polling = false;
    const pollEntries = async (): Promise<void> => {
      if (stopped || polling || pendingTab || openingNewWindow) return;
      polling = true;
      try {
        const entry = await invoke<{
          selection: DocumentSelection | null;
          error: AppError | null;
          ignoredPaths: number;
        } | null>('take_native_entry');
        if (entry && !stopped)
          void openReading((controller) =>
            controller.openSelection(
              () =>
                entry.error
                  ? Promise.reject(entry.error)
                  : Promise.resolve(entry.selection),
              entry.ignoredPaths,
            ),
          );
      } catch {
        if (!stopped) linkNotice = 'Entrées système indisponibles.';
      } finally {
        polling = false;
      }
    };
    const entryTimer = window.setInterval(() => void pollEntries(), 200);
    stopEntries = () => {
      stopped = true;
      window.clearInterval(entryTimer);
    };
    void pollEntries();
    if (import.meta.env.VITE_LAYOUT_HARNESS === '1') {
      const { runLayoutRecipe } =
        await import('./lib/platform/layout-webview-recipe');
      void runLayoutRecipe();
    }
    if (import.meta.env.VITE_V5_HARNESS === '1') {
      const { runV5Recipe } = await import('./lib/platform/v5-webview-recipe');
      void runV5Recipe();
    }
    if (import.meta.env.VITE_V4_HARNESS === '1') {
      const { runV4Recipe } = await import('./lib/platform/v4-webview-recipe');
      void runV4Recipe();
    }
    if (import.meta.env.VITE_V3_HARNESS === '1') {
      const { runV3Recipe } = await import('./lib/platform/v3-webview-recipe');
      void runV3Recipe();
    }
  });

  onDestroy(() => {
    destroyed = true;
    stopEntries?.();
    stopWatch?.();
    stopSystemTheme?.();
    unsubscribe?.();
    for (const tab of tabs) void tab.controller.close();
    void pendingTab?.controller.close();
  });

  const runCommand = (command: Command): void => {
    switch (command) {
      case 'open':
        openDocument();
        break;
      case 'open-new-window':
        openAdditionalReading();
        break;
      case 'next-tab':
        cycleTabs(1);
        break;
      case 'previous-tab':
        cycleTabs(-1);
        break;
      case 'close':
        closeDocument();
        break;
      case 'search':
        if (state.active && activeTab) {
          activeTab.search ??= { query: '', index: 0 };
          searchVisible = true;
          void tick().then(() =>
            document
              .querySelector<HTMLInputElement>('#document-query')
              ?.focus(),
          );
        }
        break;
      case 'reload':
        void activeTab?.controller.reload();
        break;
      case 'toc':
        toggleToc();
        break;
      case 'theme':
        selectTheme(theme === 'dark' ? 'light' : 'dark');
        break;
      case 'zoom-in':
        changeZoom(10);
        break;
      case 'zoom-out':
        changeZoom(-10);
        break;
      case 'zoom-reset':
        zoom = 100;
        persistReading({ zoom });
        break;
      case 'help':
        helpVisible = !helpVisible;
        break;
    }
  };
  const closeSearch = (): void => {
    searchVisible = false;
    if (activeTab) activeTab.search = null;
    window.getSelection()?.removeAllRanges();
    document.querySelector<HTMLElement>('.document')?.focus();
  };
  const handleShortcut = (event: KeyboardEvent): void => {
    if (settingsDialog?.open) return;
    const command = keyboardCommand(
      event,
      /Mac|iPhone|iPad/.test(window.navigator.platform),
    );
    if (
      (command === 'next-tab' || command === 'previous-tab') &&
      tabs.length < 2
    )
      return;
    if (command) {
      event.preventDefault();
      runCommand(command);
    }
  };
  const openDocument = (): void => {
    if (!busy) void openReading((controller) => controller.openFromDialog());
  };
  const openAdditionalReading = (): void => {
    if (documentLayout === 'tabs') openDocument();
    else void openInNewWindow();
  };
  const openInNewWindow = async (): Promise<void> => {
    if (busy) return;
    openingNewWindow = true;
    failedOpen = null;
    linkNotice = '';
    try {
      await invoke('open_in_new_window');
    } catch (error) {
      linkNotice =
        typeof error === 'object' && error && 'message' in error
          ? String(error.message)
          : 'Impossible de lancer une nouvelle fenêtre.';
    } finally {
      openingNewWindow = false;
    }
  };

  const closeDocument = (): void => {
    if (activeTab) closeTab(activeTab.id);
  };

  const updateReading = (reading: Partial<ReadingPreferences>): void => {
    theme = reading.theme ?? theme;
    zoom = reading.zoom ?? zoom;
    tocVisible = reading.tocVisible ?? tocVisible;
    tocWidth = reading.tocWidth ?? tocWidth;
    documentLayout = reading.documentLayout ?? documentLayout;
    persistReading(reading);
  };

  const changeZoom = (delta: number): void => {
    zoom = changeReadingZoom(zoom, delta);
    persistReading({ zoom });
  };

  const selectTheme = (mode: ThemeMode): void => {
    theme = mode;
    persistReading({ theme });
  };

  const toggleToc = (): void => {
    if (!state.active?.headings.length) return;
    if (tocVisible && document.activeElement?.closest('.toc-pane'))
      document.getElementById('toggle-toc')?.focus();
    tocVisible = !tocVisible;
    persistReading({ tocVisible });
  };

  const activateLink = (element: HTMLElement): void => {
    const target = element.dataset.mdvLink ?? '';
    const kind = element.dataset.mdvLinkKind;
    if (kind !== 'external' || !isExternalHttpUrl(target)) {
      if (kind === 'local' && target.startsWith('#')) {
        const container = document.querySelector<HTMLElement>('.document');
        linkNotice =
          container && navigateDocument(container, target)
            ? ''
            : 'Section introuvable.';
        return;
      }
      if (kind === 'local' && !target.startsWith('#')) {
        linkNotice = '';
        void activeTab?.controller
          .openRelative(target)
          .catch((error: unknown) => {
            linkNotice =
              error instanceof Error ? error.message : 'Lien local refusé.';
          });
        return;
      }
      linkNotice =
        kind === 'local'
          ? 'Ancre locale introuvable.'
          : 'Ce lien a été refusé par la politique de sécurité.';
      return;
    }
    if (
      !window.confirm(
        `Ouvrir ce lien dans le navigateur système ?\n\n${target}`,
      )
    ) {
      return;
    }
    void links.open(target).catch((error: unknown) => {
      linkNotice =
        error && typeof error === 'object' && 'message' in error
          ? String(error.message)
          : "Le lien externe n'a pas pu être ouvert.";
    });
  };

  const navigateToHeading = (heading: HeadingEntry): void => {
    const container = document.querySelector<HTMLElement>('.document');
    if (container && navigateDocument(container, `#${heading.id}`))
      activeSection = heading.id;
  };
</script>

<svelte:window
  onkeydown={handleShortcut}
  onfocus={() => {
    if (activeTab) void refreshRecents();
  }}
/>

<svelte:head>
  <title>{APP_NAME}</title>
</svelte:head>

{#if Harness}
  <Harness />
{:else}
  <div
    class:theme-dark={isDarkTheme(theme, systemDark)}
    class="viewer-shell"
    aria-busy={state.phase === 'opening'}
    style:--reader-zoom={`${zoom}%`}
  >
    <ActionBar
      title={state.active?.displayName ?? null}
      {busy}
      {showTabs}
      {documentLayout}
      onopen={openDocument}
      onopennew={openAdditionalReading}
      onextend={() => {
        linkNotice = '';
        void activeTab?.controller.openFromDialog(true);
      }}
      onclose={closeDocument}
      onreload={() => activeTab?.controller.reload()}
      onsearch={() => runCommand('search')}
      onsettings={() => settingsDialog?.showModal()}
    />

    <ReaderSettings
      bind:element={settingsDialog}
      reading={{ theme, zoom, tocVisible, tocWidth, documentLayout }}
      onchange={updateReading}
      onhelp={() => {
        helpVisible = true;
      }}
    />

    {#if showTabs && activeTab}
      <DocumentTabs
        tabs={tabLabels}
        active={activeTab.id}
        onselect={selectTab}
        onclose={closeTab}
      />
    {/if}

    {#if helpVisible}
      <aside class="notice shortcut-help" aria-label="Raccourcis clavier">
        <p>
          Ctrl (Cmd sur macOS) : O ouvrir · N nouvelle lecture · W fermer · F
          rechercher · R recharger · T table des matières · Maj+T thème · +/−
          zoom · 0 réinitialiser. Recherche : Entrée suivant, Maj+Entrée
          précédent, Échap fermer. Ctrl+Tab change d’onglet. F1 aide.
        </p>
        <button
          type="button"
          onclick={() => {
            helpVisible = false;
          }}>Fermer l’aide</button
        >
      </aside>
    {/if}
    {#if searchVisible && state.active && activeTab}
      {#key activeTab.id}
        <DocumentSearch
          initial={activeTab.search ?? { query: '', index: 0 }}
          onchange={(search) => {
            if (activeTab) activeTab.search = search;
          }}
          onclose={closeSearch}
        />
      {/key}
    {/if}
    {#if ignoredPaths > 0}
      <aside class="notice" role="status">
        {ignoredPaths} fichier(s) supplémentaire(s) ignoré(s).
      </aside>
    {/if}
    {#if visibleError}
      <aside class="notice error-notice" role="alert">
        <span>{visibleError.message}</span>
        <IconButton
          icon="close"
          label="Fermer le message"
          onclick={() => {
            failedOpen = null;
            activeTab?.controller.dismissError();
          }}
        />
      </aside>
    {/if}
    {#if linkNotice}
      <aside class="notice" role="status">{linkNotice}</aside>
    {/if}

    {#if preferenceNotice}<aside class="notice" role="status">
        {preferenceNotice}
      </aside>{/if}
    {#if recentFiles.length > 0}
      <details
        class="recent-documents"
        ontoggle={(event) => {
          if (event.currentTarget.open) void refreshRecents();
        }}
      >
        <summary>Documents récents</summary>
        <ul>
          {#each recentFiles as recent (recent.id)}<li>
              <button
                type="button"
                class="open-recent"
                disabled={busy}
                onclick={() =>
                  openReading((controller) => controller.openRecent(recent.id))}
                >{recent.label}</button
              >
              <IconButton
                icon="close"
                label={`Retirer ${recent.label} des récents`}
                disabled={!preferencesWritable}
                onclick={() => forgetRecent(recent.id)}
              />
            </li>{/each}
        </ul>
        <IconButton
          icon="trash"
          label="Effacer l’historique"
          class="clear-recents"
          disabled={!preferencesWritable}
          onclick={() => forgetRecent()}
        />
      </details>
    {/if}
    <div
      class="reader"
      class:toc-collapsed={!tocVisible}
      id={showTabs && activeTab ? `reader-panel-${activeTab.id}` : 'app-title'}
      role={showTabs ? 'tabpanel' : 'main'}
      aria-labelledby={showTabs && activeTab
        ? `reader-tab-${activeTab.id}`
        : undefined}
      style:--toc-width={`${tocWidth}px`}
    >
      {#if state.active}
        <TableOfContents
          width={tocWidth}
          onwidth={(width) => {
            tocWidth = width;
          }}
          onwidthcommit={() => persistReading({ tocWidth })}
          headings={state.active.headings}
          onselect={navigateToHeading}
          active={activeSection}
          visible={tocVisible}
          ontoggle={toggleToc}
        />
        {#key state.active.sessionId}
          <DocumentView
            html={state.active.html}
            enrichments={state.active.enrichments}
            dark={isDarkTheme(theme, systemDark)}
            initialAnchor={state.active.initialAnchor}
            onanchorerror={() => {
              linkNotice = 'Section introuvable.';
            }}
            documentId={state.active.documentId}
            label={state.active.displayName}
            onactivate={activateLink}
            resources={state.active.resources}
            resourceService={resources}
            sessionId={state.active.sessionId}
            onsection={(id) => {
              activeSection = id;
            }}
          />
        {/key}
      {:else}
        <section class="empty-state">
          <p class="eyebrow">Lecteur Markdown hors ligne</p>
          <h1>{APP_NAME}</h1>
          <p>{BOOTSTRAP_MESSAGE}</p>
          <button
            type="button"
            class="primary empty-action"
            onclick={openDocument}
          >
            Choisir un document Markdown
          </button>
          <p class="version">Version {APP_VERSION} — non publiée</p>
        </section>
      {/if}
    </div>
  </div>
{/if}
