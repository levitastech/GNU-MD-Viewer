# GNU-MD Viewer

A desktop Markdown reader for Linux. Open local files, navigate long documents,
and read them offline in a dedicated window.

[French technical overview](README_FR.md) · [Changelog](CHANGELOG.md) ·
[Contributing](CONTRIBUTING.md)

**[Download the Linux x86_64 alpha](https://github.com/levitastech/GNU-MD-Viewer/releases/tag/v0.5.1%2Balpha)** ·
[Installation instructions](https://github.com/levitastech/GNU-MD-Viewer/releases/download/v0.5.1%2Balpha/INSTALLATION.md) ·
[Sample Markdown file](docs/demo/field-notes.md)

## Watch the 32-second demo

https://github.com/user-attachments/assets/d4bf0565-d5c4-46df-8581-effd6b3eeb5e

[Download the English MP4](docs/demo/presentation-en.mp4)

## Features

- Open `.md`, `.markdown`, `.mdown`, and `.mkd` files from the file picker, by
  drag and drop, through a desktop file association, or from the command line.
- Read tables, task lists, footnotes, GitHub-style alerts, highlighted code,
  KaTeX math, and supported Mermaid flowcharts and sequence diagrams.
- Jump to headings from the collapsible table of contents and search the
  rendered text, including code blocks.
- Choose tabs or separate windows in Settings. Each tab retains its reading
  position and search. The app remembers window size, appearance, and recent files.
- Follow relative links and view supported local images from the document's
  folder. The reader refreshes after an external save.

Documents are opened read-only. The reader sanitizes rendered content and
requires an explicit action to open external web links. Remote images stay
unloaded. Preferences and recent files are stored locally. See the
[security model](docs/SECURITY.md).

## Install

Check [GitHub Releases](https://github.com/levitastech/GNU-MD-Viewer/releases)
for downloadable builds, checksums, and installation notes. The current
preview targets **Linux x86_64**. Debian and Ubuntu users can try the DEB,
Fedora users can try the RPM, and Arch users can try the pacman package.
The AppImage runs directly after you make it executable.

The DEB and AppImage have been tested in Ubuntu 24.04 VMs. The Arch and RPM
package transactions have been tested in isolated package roots, with
rendering checks on Garuda Linux. Platform qualification is ongoing.
Windows and macOS builds are planned.

## Open a document

Use the **Open** button or pass a path from the terminal after installing a
native package.

```sh
gnu-mdv -- "./My document.md"
```

Use **Ctrl+F** to search and **F1** for keyboard shortcuts. The gear icon opens
Settings, where you can choose how new documents open.

## Share feedback

Tell us what you opened and how it went. If you hit a problem, include the
app version, package format, Linux distribution, and desktop session when
relevant. A small Markdown example helps us reproduce rendering issues.
[Report a problem](https://github.com/levitastech/GNU-MD-Viewer/issues/new/choose) ·
[Find a first contribution](https://github.com/levitastech/GNU-MD-Viewer/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22)

If GNU-MD Viewer is useful to you, a star on GitHub is welcome.

## Build from source

Install the [Tauri system prerequisites](https://v2.tauri.app/start/prerequisites/)
and use the Node.js, pnpm, and Rust versions pinned by the repository.

```sh
pnpm install --frozen-lockfile
pnpm desktop:compile
```

See the [development guide](docs/DEVELOPMENT.md) for local development and
testing, or the [Linux packaging guide](docs/BUILD_LINUX_PREVIEW.md) for
preview builds.

## License

The source code is available under the [MIT License](LICENSE). Dependencies
and bundled assets retain their respective licenses, listed in
[Third-party notices](THIRD_PARTY_NOTICES.md).

GNU-MD Viewer is an independent project.
