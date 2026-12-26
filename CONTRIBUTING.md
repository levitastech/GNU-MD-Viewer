# Contributing to GNU-MD Viewer

Bug reports, accessibility feedback, documentation fixes, and code
contributions are welcome. Check the existing issues before starting
work so related reports and fixes stay together.

[French technical guidelines](CONTRIBUTING_FR.md)

## Report a bug

Use the [issue tracker](https://github.com/levitastech/GNU-MD-Viewer/issues/new/choose)
and include the application version, package format, Linux distribution,
and desktop session if relevant. Describe what happened, what you expected,
and the shortest steps to reproduce it. For rendering issues, include a
small Markdown example you can share publicly.

Report vulnerabilities privately using the instructions in the
[security policy](SECURITY.md). Remove private documents, personal data,
and credentials from reports and test fixtures.

## Propose a change

Open an issue for changes that affect architecture, dependencies, or
user-facing behavior across platforms. Describe the problem, the expected
behavior, and any implications for accessibility, security, or Linux
compatibility. Small fixes can go directly to a pull request.

Base feature and fix branches on `dev`, where development takes place.
Stable releases are prepared on `main`.

## Develop and verify

Install the [Tauri prerequisites](https://v2.tauri.app/start/prerequisites/)
and use the versions in [package.json](package.json) and
[rust-toolchain.toml](rust-toolchain.toml).

```sh
pnpm install --frozen-lockfile
pnpm desktop:dev
```

Run the checks relevant to your changes. The [development guide](docs/DEVELOPMENT.md)
covers formatting, linting, frontend and Rust tests, and desktop verification.
Use focused fixtures for rendering regressions and an actual desktop run
when a change affects file opening, window behavior, or accessibility.

Keep parsing independent of the UI and system integrations. Treat Markdown
and file references as untrusted input. See the
[architecture guide](docs/ARCHITECTURE.md) and
[repository instructions](AGENTS.md) for the code boundaries and review criteria.

## Submit a pull request

- Keep the change focused and use Conventional Commits.
- Explain what changes for users and link the related issue when available.
- List the checks you ran, their results, and any environments you could not test.
- Update the English and French changelogs for user-visible changes.
- Include third-party material only when its license and attribution permit
  redistribution. Follow the [code of conduct](CODE_OF_CONDUCT.md).

For help testing Linux packages, see the
[portable qualification guide](docs/QUALIFICATION_PORTABLE.md).
