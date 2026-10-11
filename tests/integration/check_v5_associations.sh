#!/usr/bin/env bash
set -euo pipefail
project_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
recipe_logs=$(mktemp -d /tmp/gnu-mdv-associations.XXXXXX)
mkdir -p "$recipe_logs/share/mime/packages" "$recipe_logs/share/applications" "$recipe_logs/config"
cp "$project_dir/src-tauri/packaging/gnu-mdv-markdown.xml" "$recipe_logs/share/mime/packages/"
sed -e 's/{{name}}/GNU-MD Viewer/g' -e 's/{{icon}}/gnu-mdv/g' "$project_dir/src-tauri/packaging/gnu-mdv.desktop.hbs" > "$recipe_logs/share/applications/gnu-mdv.desktop"
export XDG_DATA_HOME="$recipe_logs/share"
export XDG_CONFIG_HOME="$recipe_logs/config"
update-mime-database "$recipe_logs/share/mime"
update-desktop-database "$recipe_logs/share/applications"
desktop-file-validate "$recipe_logs/share/applications/gnu-mdv.desktop"
# xdg-mime writes only to this isolated configuration, never the user's defaults.
xdg-mime default gnu-mdv.desktop text/markdown
for extension in md markdown mdown mkd; do
  printf '# Unicode é\n' > "$recipe_logs/document espace é.$extension"
  type=$(xdg-mime query filetype "$recipe_logs/document espace é.$extension")
  test "$type" = 'text/markdown'
  test "$(xdg-mime query default "$type")" = 'gnu-mdv.desktop'
done
# Simulate removal in the isolated profile; MIME/desktop entries must disappear.
mv "$recipe_logs/share/applications/gnu-mdv.desktop" "$recipe_logs/uninstalled.desktop"
mv "$recipe_logs/share/mime/packages/gnu-mdv-markdown.xml" "$recipe_logs/uninstalled.xml"
update-mime-database "$recipe_logs/share/mime"
update-desktop-database "$recipe_logs/share/applications"
test "$(xdg-mime query default text/markdown)" != 'gnu-mdv.desktop'
printf 'Preuves métadonnées isolées : %s\n' "$recipe_logs"
