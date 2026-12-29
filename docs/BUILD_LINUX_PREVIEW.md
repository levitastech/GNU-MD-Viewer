# Build the Linux preview

The GitHub tag for this preview is `v0.5.1+alpha`. The application reports
`0.5.1+alpha`, and GitHub displays the build as a pre-release when you select
**This is a pre-release**. The `+alpha` suffix is build metadata under
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). The package
revisions below let the stable packages supersede the preview.

| Output | Preview version |
| --- | --- |
| DEB | `0.5.1~alpha` |
| RPM | `0.5.1-0.alpha.1` |
| Arch | `0.5.1-0.1` |
| AppImage | `0.5.1-alpha` in the download filename |

Reserve `v0.5.1` for the qualified stable release from `main`. Build from a
clean checkout at the exact commit to be tagged on `dev`.

## Ubuntu 24.04 x86_64

Use an Ubuntu 24.04 build environment for glibc 2.39 compatibility. Install the
[Tauri system prerequisites](https://v2.tauri.app/start/prerequisites/), Node.js
24.18.0, pnpm 12.8.1, and the Rust toolchain selected by
[rust-toolchain.toml](../rust-toolchain.toml). Start in the repository root
with Bash. The build may download locked dependencies and AppImage tooling.

```bash
set -euo pipefail
test -z "$(git status --porcelain)"
test "$(node -p "require('./package.json').version")" = 0.5.1+alpha

out="$PWD/target/deploiement-0.5.1-alpha"
work=$(mktemp -d)
export CARGO_TARGET_DIR="$PWD/src-tauri/target"
bundle="$CARGO_TARGET_DIR/release/bundle"
mkdir -p "$out"

pnpm install --frozen-lockfile
pnpm tauri build --no-bundle -- --locked
pnpm tauri bundle --bundles deb,rpm \
  --config '{"version":"0.5.1","bundle":{"linux":{"rpm":{"release":"0.alpha.1"}}}}'
APPIMAGE_EXTRACT_AND_RUN=1 pnpm tauri bundle --bundles appimage \
  --config "$PWD/src-tauri/packaging/ubuntu-appimage.conf.json"

dpkg-deb -R "$bundle/deb/GNU-MD Viewer_0.5.1_amd64.deb" "$work/deb"
sed -i 's/^Version: 0\.5\.1$/Version: 0.5.1~alpha/' "$work/deb/DEBIAN/control"
deb="$out/gnu-md-viewer_0.5.1-alpha_amd64.deb"
dpkg-deb --root-owner-group --build "$work/deb" "$deb"
test "$(dpkg-deb -f "$deb" Version)" = '0.5.1~alpha'
dpkg --compare-versions "$(dpkg-deb -f "$deb" Version)" lt 0.5.1

install -m 644 "$bundle/rpm/GNU-MD Viewer-0.5.1-0.alpha.1.x86_64.rpm" \
  "$out/gnu-md-viewer-0.5.1-0.alpha.1.x86_64.rpm"
install -m 755 "$bundle/appimage/GNU-MD Viewer_0.5.1+alpha_amd64.AppImage" \
  "$out/GNU-MD-Viewer_0.5.1-alpha_amd64.AppImage"

cargo rustc --manifest-path src-tauri/Cargo.toml --release --locked \
  --features tauri/custom-protocol --bin gnu-mdv -- -C metadata=gnumdvarch051
install -m 755 "$CARGO_TARGET_DIR/release/gnu-mdv" "$work/deb/usr/bin/gnu-mdv"
tar -czf "$work/arch-payload.tar.gz" -C "$work/deb" usr
git rev-parse HEAD > "$out/SOURCE_COMMIT"
printf 'Release assets: %s\nArch build input: %s\n' "$out" "$work/arch-payload.tar.gz"
```

The DEB and RPM bundler override only affects package metadata. The compiled
application retains its preview version. The Arch input combines the desktop
integration files from the DEB with a dedicated release binary. The tarball
is an intermediate build input. The AppImage includes the common license
texts referenced by its bundled notices.

## Arch Linux or a derivative, x86_64

Copy the three Ubuntu assets and `SOURCE_COMMIT` into
`target/deploiement-0.5.1-alpha` on the Arch build machine. Copy
`arch-payload.tar.gz` separately. Install `base-devel` and the dependencies
listed below on the Arch build machine. Use Bash as a regular user. Run
from the repository root and replace the input path with the copied tarball.

```bash
set -euo pipefail
payload=/path/to/arch-payload.tar.gz
out="$PWD/target/deploiement-0.5.1-alpha"
work=$(mktemp -d)
mkdir -p "$out"

(
  cd "$work"
  install -m 644 "$payload" arch-payload.tar.gz
  cat > PKGBUILD <<'PKG'
pkgname=gnu-md-viewer
pkgver=0.5.1
pkgrel=0.1
pkgdesc='Offline desktop Markdown viewer'
arch=('x86_64')
url='https://github.com/levitastech/GNU-MD-Viewer'
license=('MIT')
depends=('glibc' 'libgcc' 'glib2' 'gtk3' 'webkit2gtk-4.1' 'hicolor-icon-theme'
         'shared-mime-info' 'desktop-file-utils' 'xdg-utils')
options=('!strip' '!debug')
source=('arch-payload.tar.gz')

package() {
  cp -a "$srcdir/usr" "$pkgdir/"
  local notices="$srcdir/usr/lib/GNU-MD Viewer"
  install -Dm644 "$notices/LICENSE" "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
  install -Dm644 "$notices/THIRD_PARTY_NOTICES.md" \
    "$pkgdir/usr/share/licenses/$pkgname/THIRD_PARTY_NOTICES.md"
}
PKG
  makepkg --geninteg >> PKGBUILD
  PKGDEST="$out" PKGEXT=.pkg.tar.zst makepkg
)
pacman -Qp "$out/gnu-md-viewer-0.5.1-0.1-x86_64.pkg.tar.zst"
test "$(vercmp 0.5.1-0.1 0.5.1-1)" = -1
```

## Sign and verify the downloads

Use the project's OpenPGP release key to sign the RPM before calculating
checksums. Run the following on a system with RPM 6 tools and GnuPG.
Set `RPM_SIGNING_FINGERPRINT` to the fingerprint of the release key in your
local keyring.

```bash
set -euo pipefail
cd target/deploiement-0.5.1-alpha
rpm_package=gnu-md-viewer-0.5.1-0.alpha.1.x86_64.rpm
rpm_key=gnu-md-viewer-0.5.1-alpha-RPM-GPG-KEY.asc

rpmsign --addsign --key-id "$RPM_SIGNING_FINGERPRINT" "$rpm_package"
gpg --armor --export "$RPM_SIGNING_FINGERPRINT" > "$rpm_key"
test -s "$rpm_key"
rpm_db=$(mktemp -d)
rpmkeys --dbpath "$rpm_db" --import "$rpm_key"
rpmkeys --dbpath "$rpm_db" --checksig "$rpm_package"

sha256sum -- GNU-MD-Viewer_0.5.1-alpha_amd64.AppImage \
  gnu-md-viewer_0.5.1-alpha_amd64.deb "$rpm_package" \
  gnu-md-viewer-0.5.1-0.1-x86_64.pkg.tar.zst "$rpm_key" SOURCE_COMMIT > SHA256SUMS
sha256sum -c SHA256SUMS
```

Test installation and removal with the distribution package managers on
separate test systems. Launch the AppImage with FUSE and in extraction mode.
Check that each build opens a Markdown file and reports `gnu-mdv 0.5.1+alpha`.
The [portable qualification guide](QUALIFICATION_PORTABLE.md) covers the
broader Ubuntu test scenarios.

## Create the GitHub pre-release

From the repository root, push `dev` and tag the recorded build commit.

```bash
set -euo pipefail
source_commit=$(cat target/deploiement-0.5.1-alpha/SOURCE_COMMIT)
git merge-base --is-ancestor "$source_commit" dev
git push origin dev
git tag -a 'v0.5.1+alpha' -m 'GNU-MD Viewer 0.5.1 alpha' "$source_commit"
git push origin 'refs/tags/v0.5.1+alpha'
```

Open [New release](https://github.com/levitastech/GNU-MD-Viewer/releases/new),
choose `v0.5.1+alpha`, and select **This is a pre-release**. Attach the four
Linux downloads, the RPM public key, `SOURCE_COMMIT`, and `SHA256SUMS`.
Summarize the changes from the [changelog](../CHANGELOG.md), list the platforms
tested on these exact builds, and include the RPM public key fingerprint in
the release notes. After publication, download the assets and run
`sha256sum -c SHA256SUMS` against the downloaded files.
