# Développement

## État du socle

Le projet Tauri 2 + Svelte 5 + TypeScript strict + Vite + pnpm lit les
documents Markdown par dialogue natif. P2/G2 est clos sur la matrice Linux ;
P3/V4 est clos sur la matrice automatisée Linux pour 0.3.0 ; V5/L19–L22 est en qualification ; G3 reste ouverte. `package.json` est la source de version ; Vitest contrôle la
concordance de `src-tauri/tauri.conf.json` et `src-tauri/Cargo.toml`.

## Prérequis

Le cadrage L00 clos est décrit dans [STACK_MATRIX](STACK_MATRIX.md). Les
versions directes et transitives sont maintenant verrouillées ; le résultat
local et les limites CI figurent dans [L03_BOOTSTRAP_REPORT](L03_BOOTSTRAP_REPORT.md).
Le corpus QA reste générable avec Python, voir
[benchmarks](../benchmarks/README.md).

- La reconstruction Ubuntu utilise Node 24.18.0, pnpm 12.8.1 et Rust/Cargo
  1.91.1. Les contraintes de version sont dans `package.json` et
  `rust-toolchain.toml`. Vérifier les commandes présentes dans le `PATH`
  avant de compiler.
- Dépendances natives Tauri 2 de la plateforme : consulter [les prérequis officiels](https://v2.tauri.app/start/prerequisites/) avant installation. Sous Linux, prévoir la pile WebKitGTK et les outils système spécifiés pour la distribution ; sous Windows, WebView2 et la chaîne de compilation ; sous macOS, les outils Xcode requis.
- Installer les dépendances JS avec le `pnpm-lock.yaml` versionné.

## Installation et contrôles

```bash
pnpm install --frozen-lockfile
pnpm format:check
pnpm lint
pnpm check
pnpm test
pnpm audit:js
pnpm build
cargo fmt --manifest-path src-tauri/Cargo.toml --all -- --check
cargo clippy --manifest-path src-tauri/Cargo.toml --all-targets -- -D warnings
cargo test --manifest-path src-tauri/Cargo.toml
pnpm desktop:compile
```

`cargo audit --file src-tauri/Cargo.lock` demande `cargo-audit` 0.22.2, outil
d'audit local/CI. Les résultats récents et les avertissements RustSec sont
consignés dans le [rapport L23](L23_REPORT.md).

## Développement, compilation et packaging

```bash
pnpm desktop:dev
pnpm desktop:compile
pnpm desktop:package
```

- `desktop:dev` lance Vite sur `127.0.0.1:1420`, compile Rust en profil de
  développement et ouvre la fenêtre. Ce serveur local n'existe pas en release.
- `desktop:compile` produit le frontend puis le binaire release sans installateur.
- `desktop:package` construit les paquets à partir du binaire release déjà
  compilé. `pnpm tauri build --bundles deb,rpm,appimage -- --locked` reconstruit
  le frontend et le binaire avant de produire les trois formats Linux.

Construire le DEB et l’AppImage destinés à Ubuntu 24.04 sur une base de build
Ubuntu 24.04. La reconstruction et les essais sur deux VM sont détaillés
dans [L25_REPORT](L25_REPORT.md). L’AppImage construite sur Garuda embarque
des bibliothèques référençant `GLIBC_2.44`.

Pour assembler l’AppImage Ubuntu avec les textes communs cités par ses notices,
utiliser le profil Ubuntu après compilation du binaire release :

```sh
pnpm tauri bundle --bundles appimage \
  --config "$PWD/src-tauri/packaging/ubuntu-appimage.conf.json"
```

L’inventaire et l’inspection des références sont consignés dans
[L26_REPORT](L26_REPORT.md).

La [recette de préversion Linux](BUILD_LINUX_PREVIEW.md) décrit la
reconstruction de l’AppImage, du DEB, du RPM et du paquet Arch pour
le tag GitHub `v0.5.1+alpha`.

La configuration Tauri active le bundling. La CSP release restreint les
origines à celles de l’application, de l’IPC et des ressources locales. La
capacité `main-reader` liste les commandes document, lien, ressource, réglages
et entrées natives. Rust revalide le label, les jetons, la session et les handles.

## Harness natif L04

Dans une session graphique Linux avec les prérequis du projet :

```bash
tests/integration/run_l04_harness.sh
```

Le script crée uniquement des fixtures temporaires, compile avec la feature
`l04-harness`, attend le marqueur des six contrôles puis vérifie via `strace`
qu'aucune connexion IP n'a été tentée. Le timeout 124 est attendu car la fenêtre
reste ouverte. `VITE_L04_HARNESS` n'est pas défini dans un build normal : le
chunk, la fixture et l'initialisation de session de test n'y sont pas embarqués.

## Harness natif L09

Dans une session graphique Linux avec `strace` et `/usr/bin/time` :

```bash
./tests/integration/run_l09_harness.sh
```

Le script compile la feature `l09-harness`, ouvre une fixture réelle via le
même service document, vérifie table, code échappé, HTML hostile et lien refusé,
relève temps de rendu et mémoire maximale, puis observe l'absence de connexion
IP. Le chunk et l'autorisation de fixture n'existent pas dans un build normal.

## Suite du chantier

La [recette V3](V3_NATIVE_RECIPE.md) pilote l'interface réelle via
`bash tests/integration/run_v3_harness.sh` dans une session X11 active. Elle
utilise un binaire debug instrumenté ; recompiler sans feature ni variable
de harness après usage. Le script conserve ses logs temporaires pour examen.

L10–L13/V3 et G2 sont qualifiés sur la matrice automatisée Linux. Voir le
[rapport V3](L10_L13_V3_REPORT.md) et le
[dossier de clôture P2/G2](P2_G2_CLOSURE.md) pour les preuves et limites.

## Débogage et reproductibilité

Pour un problème de rendu, réduire le Markdown à une fixture minimale sans données privées et préciser le résultat attendu. Pour un bug filesystem, inclure OS, type de chemin, liens symboliques et mode d'ouverture. Pour un écart WebView, noter OS et moteur utilisé. Ne pas coller de fichiers privés ou de chemins personnels dans une issue.

## P3/V4 — 0.3.0 non publiée

L14–L18 : enrichissement différé, rechargement externe et réglages/récents locaux.
Rapport et limites : [V4_REPORT](V4_REPORT.md). Recette automatisée Linux :

```sh
DISPLAY=:0 XAUTHORITY=/home/oem/.Xauthority bash tests/integration/run_v4_harness.sh
```

Adapter DISPLAY/XAUTHORITY à la session locale. Le script isole XDG_CONFIG_HOME,
travaille sur une copie temporaire, trace les connexions et redémarre le lecteur
pour vérifier la persistance ; il ne change pas la configuration habituelle.
G3 et V5 restent ouverts ; aucune recette installée ni publication implicite.

## V5 : entrées, recherche et prépaquets internes

```sh
DISPLAY=:0 XAUTHORITY=/home/oem/.Xauthority dbus-run-session -- bash tests/integration/run_v5_harness.sh
pnpm tauri build --bundles deb,rpm
pnpm tauri bundle --bundles appimage
```

La recette V5 isole D-Bus et les préférences, utilise des dépôts GTK/X11 pour
les ouvertures successives dans la même fenêtre, trace les connexions IP et
contrôle 50 cycles. Le test du lanceur AppImage vérifie l’ouverture de deux
processus indépendants depuis des répertoires distincts.
Ne pas compiler un autre frontend pendant un build Tauri : `dist/` est partagé
et ses assets sont incorporés au binaire. Recompiler normalement sans variable
`VITE_*_HARNESS` ni feature Rust de harness après la recette. Les paquets sont
locaux sous `src-tauri/target/release/bundle/`, jamais des publications.
L’extraction d’un DEB et un smoke local ne remplacent pas une installation sur
un OS propre. État détaillé et recettes restantes : [V5_REPORT](V5_REPORT.md).

## Recette multiprocessus et taille de fenêtre

Construire le frontend normal et le binaire qui incorpore ses ressources :

```sh
pnpm build
cargo build --manifest-path src-tauri/Cargo.toml --locked --features tauri/custom-protocol
```

Depuis un bureau X11 jetable avec un gestionnaire de fenêtres EWMH, un bus
AT-SPI fonctionnel et un écran d’au moins 1600 × 1050 à 100 %, installer les
outils de recette Python/PyGObject, `xdotool`, `xwininfo`, `xprop` et `wmctrl`.
Vérifier que le profil du bureau est jetable, puis exécuter :

```sh
GNU_MDV_DISPOSABLE_DESKTOP=1 GSETTINGS_BACKEND=memory \
  python3 tests/integration/multiprocess_native.py src-tauri/target/debug/gnu-mdv
```

La recette utilise un profil temporaire, lit les titres affichés par AT-SPI et
vérifie les dimensions côté X11. Elle ouvre un troisième document par le
sélecteur natif, ferme le premier processus et vérifie les deux autres
lectures, les récents communs, la restauration de la taille et le sommaire.
Elle active ensuite les onglets depuis les paramètres, vérifie le changement
d’onglet au clavier, le retour à la position et à la recherche précédentes,
la conservation des lectures après une ouverture invalide, la fermeture d’un
onglet et la persistance du mode au redémarrage.

Les scripts `prepare_g3_rootfs.py` et `run_g3_rootfs.py` préparent un profil
jetable et pilotent le DEB installé par X11/AT-SPI. Ajouter `--corpus` à la
recette native avec `/fixtures` pour vérifier CommonMark/GFM, copie, sommaire
au clavier et récents. Commandes, preuves et limites
(noyau partagé, propriétaires simulés à la préparation, recette Orca) :
[G3_REPORT](G3_REPORT.md). Ils ne qualifient pas une VM indépendante.

Le [guide de qualification portable](QUALIFICATION_PORTABLE.md) décrit les
recettes utilisateur et la génération des rapports G3 et L24. Le pack G3
complète les tests automatisés par les observations du bureau et d’Orca.
