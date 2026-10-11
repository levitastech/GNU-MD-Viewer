import type {
  AppError,
  EnrichmentBlock,
  DeclaredResource,
  DocumentId,
  DocumentService,
  DocumentSelection,
  HeadingEntry,
  SessionId,
  SafeHtml,
} from '../contracts/document';
import { sanitizeDocumentHtml } from '../rendering/sanitize';
import { splitDocumentLink } from '../rendering/document-link';
import { OpenCoordinator } from './open-coordinator';

export interface ViewerDocument {
  readonly initialAnchor?: string;
  readonly documentId: DocumentId;
  readonly sessionId: SessionId;
  readonly displayName: string;
  readonly html: SafeHtml;
  readonly enrichments: readonly EnrichmentBlock[];
  readonly headings: readonly HeadingEntry[];
  readonly resources: readonly DeclaredResource[];
  readonly headingCount: number;
  readonly diagnosticCount: number;
}

export interface ViewerState {
  readonly phase: 'empty' | 'opening' | 'ready';
  readonly active: ViewerDocument | null;
  readonly error: AppError | null;
  readonly ignoredPaths: number;
}

export const INITIAL_VIEWER_STATE: ViewerState = {
  phase: 'empty',
  active: null,
  error: null,
  ignoredPaths: 0,
};

type Listener = (state: ViewerState) => void;

export class ViewerController {
  private state: ViewerState = INITIAL_VIEWER_STATE;
  private readonly listeners = new Set<Listener>();
  private request = 0;

  constructor(
    private readonly documents: DocumentService,
    private readonly coordinator: OpenCoordinator,
  ) {}

  get current(): ViewerState {
    return this.state;
  }

  subscribe(listener: Listener): () => void {
    this.listeners.add(listener);
    listener(this.state);
    return () => this.listeners.delete(listener);
  }

  async openRecent(id: string): Promise<void> {
    return this.openFromDialog(false, id);
  }

  async openFromDialog(extendRoot = false, recentId?: string): Promise<void> {
    const session = this.state.active?.sessionId;
    if (extendRoot && !session) return;
    return this.openSelection(() =>
      recentId
        ? this.documents.selectRecent(recentId)
        : extendRoot && session
          ? this.documents.selectRoot(session)
          : this.documents.selectDocument(),
    );
  }

  async openSelection(
    acquire: () => Promise<DocumentSelection | null>,
    ignoredPaths = 0,
  ): Promise<void> {
    const request = ++this.request;
    this.coordinator.cancelPending();
    this.update({
      ...this.state,
      phase: 'opening',
      error: null,
      ignoredPaths,
    });

    try {
      const selection = await acquire();
      if (request !== this.request) return;
      if (!selection) {
        this.update({
          ...this.state,
          phase: this.state.active ? 'ready' : 'empty',
        });
        return;
      }

      const outcome = await this.coordinator.open(selection);
      if (request !== this.request || outcome.status === 'superseded') return;

      if (outcome.status === 'failed') {
        this.update({
          ...this.state,
          phase: this.state.active ? 'ready' : 'empty',
          error: outcome.error,
        });
        return;
      }

      this.update({
        phase: 'ready',
        active: {
          documentId: outcome.active.snapshot.documentId,
          sessionId: outcome.active.snapshot.sessionId,
          displayName: outcome.active.snapshot.displayName,
          html: sanitizeDocumentHtml(outcome.active.render.html),
          enrichments: outcome.active.render.enrichments,
          headings: outcome.active.render.headings,
          resources: outcome.active.render.resources,
          headingCount: outcome.active.render.headings.length,
          diagnosticCount: outcome.active.render.diagnostics.length,
        },
        error: null,
        ignoredPaths: outcome.ignoredPaths + ignoredPaths,
      });
    } catch (error) {
      if (request !== this.request) return;
      this.update({
        ...this.state,
        phase: this.state.active ? 'ready' : 'empty',
        error: normalizeError(error),
      });
    }
  }

  async close(): Promise<void> {
    const request = ++this.request;
    await this.coordinator.close();
    if (request === this.request) this.update(INITIAL_VIEWER_STATE);
  }

  async reload(): Promise<void> {
    if (this.state.phase === 'opening') return;
    return this.openRelative('', true);
  }

  reportWatchError(error: unknown, sessionId: SessionId): void {
    if (
      this.state.active?.sessionId === sessionId &&
      this.state.phase !== 'opening'
    )
      this.update({ ...this.state, error: normalizeError(error) });
  }

  async openRelative(target: string, reload = false): Promise<void> {
    const active = this.coordinator.active;
    if (!active) return;
    const request = ++this.request;
    this.coordinator.cancelPending();
    this.update({ ...this.state, phase: 'opening', error: null });
    try {
      const { path, anchor } = reload
        ? { path: '', anchor: undefined }
        : splitDocumentLink(target);
      const selection = reload
        ? await this.documents.selectReload(active.snapshot.sessionId)
        : await this.documents.selectRelative(active.snapshot.sessionId, path);
      if (request !== this.request) return;
      const outcome = await this.coordinator.open(selection);
      if (request !== this.request || outcome.status === 'superseded') return;
      if (outcome.status === 'failed') {
        this.update({
          ...this.state,
          phase: this.state.active ? 'ready' : 'empty',
          error: outcome.error,
        });
        return;
      }
      this.update({
        phase: 'ready',
        active: {
          initialAnchor: anchor,
          documentId: outcome.active.snapshot.documentId,
          sessionId: outcome.active.snapshot.sessionId,
          displayName: outcome.active.snapshot.displayName,
          html: sanitizeDocumentHtml(outcome.active.render.html),
          enrichments: outcome.active.render.enrichments,
          headings: outcome.active.render.headings,
          resources: outcome.active.render.resources,
          headingCount: outcome.active.render.headings.length,
          diagnosticCount: outcome.active.render.diagnostics.length,
        },
        error: null,
        ignoredPaths: outcome.ignoredPaths,
      });
    } catch (error) {
      if (request !== this.request) return;
      this.update({
        ...this.state,
        phase: this.state.active ? 'ready' : 'empty',
        error: normalizeError(error),
      });
    }
  }

  dismissError(): void {
    this.update({ ...this.state, error: null });
  }

  private update(state: ViewerState): void {
    this.state = state;
    for (const listener of this.listeners) listener(state);
  }
}

const normalizeError = (error: unknown): AppError => {
  if (
    error &&
    typeof error === 'object' &&
    'code' in error &&
    'message' in error &&
    typeof error.code === 'string' &&
    typeof error.message === 'string'
  ) {
    return error as AppError;
  }
  return {
    code: 'access_denied',
    message: "L'ouverture du document a échoué.",
  };
};
