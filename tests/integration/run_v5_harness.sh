#!/usr/bin/env bash
set -euo pipefail
project_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
recipe_logs=$(mktemp -d /tmp/gnu-mdv-v5.XXXXXX)
cd "$project_dir"
sha256sum tests/fixtures/v5/document.md > "$recipe_logs/source.sha256"
# Keep instrumented assets separate from the normal release frontend.
harness_config=$(python3 -c 'import json,sys; print(json.dumps({"build":{"beforeBuildCommand":"pnpm build --outDir " + sys.argv[1],"frontendDist":sys.argv[1]}}))' "$recipe_logs/dist")
VITE_V5_HARNESS=1 pnpm tauri build --debug --no-bundle --features l09-harness --config "$harness_config"
cp tests/fixtures/v5/document.md "$recipe_logs/Unicode espace é.md"
printf '# Ouverture à chaud\n' > "$recipe_logs/à chaud.mkd"
printf '\377' > "$recipe_logs/invalide.md"
binary="$project_dir/src-tauri/target/debug/gnu-mdv"
# Help/version never require a display or start a WebView.
DISPLAY= "$binary" --help > "$recipe_logs/help.log"
DISPLAY= "$binary" --version > "$recipe_logs/version.log"
set +e
DISPLAY= "$binary" --unknown > "$recipe_logs/unknown.log" 2>&1
unknown=$?
DISPLAY= "$binary" "$recipe_logs/absent.md" > "$recipe_logs/missing.log" 2>&1
missing=$?
set -e
test "$unknown" -eq 2
test "$missing" -eq 1
export XDG_CONFIG_HOME="$recipe_logs/config"
export GNU_MDV_L09_HARNESS_DOCUMENT="$recipe_logs/Unicode espace é.md"
set +e
(cd /tmp && strace -f -e trace=connect -o "$recipe_logs/network.log" \
 timeout 120s "$binary" -- "$recipe_logs/Unicode espace é.md" "$recipe_logs/à chaud.mkd" > "$recipe_logs/webview.log" 2>&1) &
recipe_pid=$!
set -e
python3 tests/integration/v5_native_entries.py "$recipe_logs" "$binary"
set +e
wait "$recipe_pid"
status=$?
set -e
cat "$recipe_logs/webview.log"
test "$status" -eq 124
report=$(rg 'L09_WEBVIEW_REPORT:l09-report-v5_' "$recipe_logs/webview.log")
[[ "$report" != *-fail* ]]
for check in cold multiple enriched focus search caret next previous accents code intact closefocus zoom theme warm errorpreserves reopened reloadsearch reloadrich reloadrestored cycles cleanup; do [[ "$report" == *"${check}-ok"* ]]; done
[[ $(rg 'V5_DOCUMENT_COUNTS:' "$recipe_logs/webview.log" | tail -1) == *'(0, 0)' ]]
[[ $(rg 'V5_RESOURCE_SESSIONS:' "$recipe_logs/webview.log" | tail -1) == *':0' ]]
! rg 'sa_family=AF_INET6?' "$recipe_logs/network.log"
sha256sum --check "$recipe_logs/source.sha256"
cmp tests/fixtures/v5/document.md "$recipe_logs/Unicode espace é.md"
printf 'Preuves V5 : %s\n' "$recipe_logs"
