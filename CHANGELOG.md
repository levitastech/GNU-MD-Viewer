# Changelog

This changelog follows a format inspired by Keep a Changelog. Entries record
user-visible changes by version and are maintained by hand.

[French changelog](CHANGELOG_FR.md)

## [Unreleased]

## [0.5.1+alpha] - 2026-12-29 — Linux preview

The application reports `0.5.1+alpha`. The `v0.5.1` tag is reserved for the
stable release. See the [Linux build guide](docs/BUILD_LINUX_PREVIEW.md) for
package versions and the release procedure.

### Added

- A persistent setting to choose between tabs and separate windows. Each tab
  retains its search, position, and reading session. Tabs support keyboard
  navigation and can be closed individually.
- A **Settings** panel accessible from the gear icon, with the document opening
  mode, theme, zoom, and table of contents settings.

### Changed

- Toolbar and search actions use icons with accessible names and tooltips.
- The table of contents toggle sits on the panel itself. A small icon remains
  on its left edge so the panel can be reopened.

## [0.5.0-unreleased]

### Added

- **New Window…** (Ctrl/Cmd+N) opens a document in a separate process with its own
  reading session.
- The first window opens at 1350 × 950 logical pixels, within the available
  screen space. Later launches restore the last closed window's size and
  maximized state.
- The table of contents collapses to the left using its toggle or Ctrl/Cmd+T.
  Collapsing it frees up space for reading.

### Changed

- Each invocation of `gnu-mdv` starts a separate window. The **Open** command,
  local links, and drag and drop use the current window.
- Windows share preferences and recent documents. Concurrent writes preserve
  updates from other processes.

## [0.4.0-unreleased]

### Added

- Portable qualification packs for Ubuntu (G3/L25) and the reference Ryzen system
  (L24), with test scenarios, artifact checksums, and ZIP report export.
- A Linux startup measurement tool and an exploratory run under Xvfb.

### Changed

- Prepared qualification of the DEB and AppImage on Ubuntu 24.04.5, covering
  installation, offline rendering, removal, and accessibility.
- The Ubuntu AppImage includes third-party notices and the common license texts
  they reference. Reports identify the 0.3.0 test packages by checksum.

### Fixed

- Search highlighting in WebKit preserves focus and the caret. Test procedures
  check that highlights are cleared when search closes or the document reloads.

### Security

- Updated markdown-it, DOMPurify, Mermaid, and the Rust dependencies used for
  file reading and validation. Audit results are recorded in L23.

## [0.3.0] - 2026-10-07 — in development, unpublished

### Added

- The table of contents can be resized by dragging its right edge or using the
  keyboard. The width persists across launches. Double-clicking restores the
  default.
- Command-line options (`--help`, `--version`, and `--`), handoff to the active
  instance, native drag and drop, and file associations for all four Markdown
  extensions.
- Literal search in rendered text and code with case-insensitive matching,
  accent-sensitive matching, previous and next navigation, and a result count.
  Highlighting preserves the original HTML.
- Ctrl/Cmd shortcuts, a keyboard help screen, search focus management, and
  reduced-motion support. Internal Linux DEB, RPM, and AppImage packaging.
- Persistent local preferences for theme and zoom, along with up to twenty
  recent files. Recent entries can be reopened, removed, or cleared.
- Automatic reloading after external changes or atomic file replacement. A
  failed reload preserves the reading position and last valid document. A
  manual **Reload** command is also available.
- On-demand syntax highlighting for JavaScript, TypeScript, JSON, HTML/XML,
  CSS, Bash, Python, and Rust. Code remains copyable and has a fallback and a
  bounded cache.
- KaTeX math with bundled fonts, local error handling, and bounded macros.
  Math uses explicit delimiters, leaving single dollar signs unchanged.
- P3/V4 Mermaid rendering with deferred work, a bounded queue, preserved
  sources and errors, and support for flowcharts and sequence diagrams.

### Fixed

- Wide tables scroll horizontally, preserving readable columns. Mermaid
  connections render without black fills, labels are centered in their
  frames, and arrow dimensions are preserved.
- Typing into search under WebKit keeps focus and the caret after selecting a
  match. The accessible zoom control announces the current zoom level.
- Mermaid text labels survive SVG sanitization while forbidden containers
  and active content are still removed.
- Search accepts IME composition without intercepting Enter during composition.
- The AppImage launcher handles CLI options and paths relative to the launch
  directory in FUSE mode, including when forwarding to the active instance.
  Extraction mode requires an absolute document path.
- A slow close no longer replaces a document opened in the meantime.
  Canceled reads release resources before parsing, and queued Mermaid jobs
  receive their session's cancellation signal.

## [0.2.0] - 2026-10-04 — P2 reader, unpublished

### Added

- Local URI paths decoded once, cross-document fragments, and native selection
  of an authorized parent or project folder for the session.
- Light, dark, and system themes. Reading zoom from 80% to 200% in 10-point
  steps, with a reset to 100%, applies without reparsing the document.
- Document anchors with keyboard focus, an active table of contents section,
  and a collapsible panel. Anchor navigation keeps the WebView on the same page.
- Read-only task lists with accessible names, footnotes with local links
  preserved through sanitization, and GitHub-style alerts.
- Distinct reading cues and borders for all five GitHub alert types. Nested
  tasks and repeated footnote references remain navigable together.
- Initial P2/V2 reader with a native file picker, bounded read-only UTF-8
  loading, a standalone Markdown engine, sanitized rendering, and an interface
  that retains the last valid document when opening fails.
- Tables, strikethrough, autolinks, deterministic Unicode heading IDs, escaped
  code, and placeholders for remote images in the initial Markdown profile.

### Changed

- Rust owns the file dialog and uses an opaque, single-use selection token.
  Native paths stay out of the DOM. Rust revalidates confirmed HTTP(S) links
  before opening them in the system browser.

### Fixed

- The active table of contents section updates correctly during rapid scrolling
  and between widely spaced headings while preserving focus and text selection.
- Decomposed Unicode anchors and multiline Setext headings work. A heading
  with the same name no longer intercepts a footnote link.
- Arabic and mixed-direction paragraphs follow their natural reading direction
  in narrow windows. Code and interface direction stay unchanged.

### Security

- Session roots can extend to an ancestor chosen through the native dialog,
  within limits that exclude the disk root and home directory. New sessions
  receive fresh image tokens even when the Markdown is identical. Invalid
  encodings, query strings, Windows separators, and absolute paths are rejected.
- Relative Markdown navigation retains the initial root across document changes,
  checks the open handle on Linux, and revokes selections when a session
  closes. Relative-link failures preserve the visible document and report
  the reason.
- Oversized, non-UTF-8, special, substituted, and misleadingly named files are
  rejected. Raw HTML, unsafe protocols, and remote loads remain inert before
  insertion.

This entry records the P2 reader milestone. It was untagged and unpublished,
with no installer or platform support commitment. P2/G2 closed on the Linux
matrix after V3. Changes awaiting a version assignment remain under
`[Unreleased]`.

## [0.1.0] - 2026-10-04 — P1 foundation, unpublished

### Added

- Initial documentation, GitHub project policies, and contribution guidelines.
- V0 groundwork with a stack matrix, source provenance audit, security policies,
  local-reading architecture decisions, and L00/L01 closure reports.
- A deterministic Markdown corpus, hostile fixtures, and a performance
  protocol with explicit acceptance criteria.
- A buildable Tauri 2 and Svelte 5 foundation with a minimal window, exact
  lockfiles, TypeScript and Rust checks, and a Linux release build without
  an installer.
- The `gnu-mdv` binary, the provisional `com.levitastech.gnu-mdv` identifier,
  and a minimal Tauri configuration.
- A minimal Svelte interface showing the project's identity and version, with
  original icons generated locally from the project SVG.
- Pinned local tooling for pnpm, Vite, strict TypeScript, ESLint, Prettier,
  Vitest, rustfmt, Clippy, and version consistency tests.
- The L03 bootstrap report, notices for resolved dependencies, and tracking
  of transitive GLib/GTK advisories from the Rust audit.
- File opening, rendering, and resource contracts, plus L04 prototypes for
  sanitization, enrichment limits, and Linux resource handling.

### Changed

- Replaced the abbreviated MIT notice with the full license text and retained
  the existing attribution pending confirmation of the copyright holder.
- Made `package.json` the version source and checked it against the Tauri and
  Rust manifests.
- Extended the CSP only for tokenized local images. Resource IPC commands are
  limited to the main window and revalidated in Rust.

### Security

- Restricted the release CSP to exclude CDNs and remote content and to keep
  Tauri privileges out of Markdown content.
- Prototyped Linux local-resource handling with a bounded cache, revocable
  256-bit tokens that keep paths out of the DOM, and handle, root, and session
  validation.

This entry records the P1 foundation. It was untagged, unpackaged, and
unpublished.
