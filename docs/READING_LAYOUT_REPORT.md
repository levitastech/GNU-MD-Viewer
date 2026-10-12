# Confort de lecture — tableaux, diagrammes et sommaire

12 octobre 2026, base `70cd5dc` sur `dev`, version 0.3.0 non publiée.
Le commit préalable demandé conserve les corrections et le dossier G3. Les
corrections décrites ici et leur dossier de validation sont intégrés ensemble ;
G3 reste ouverte.

## Constats et corrections

Les quatre captures utilisateur du 12 octobre montrent des mots cassés lettre
par lettre dans les tableaux, des aplats noirs entre les nœuds Mermaid, des
libellés qui débordent des cadres et un sommaire trop étroit.

- Tableaux : retirer l’héritage `overflow-wrap:anywhere` dans le tableau et
  réserver au moins huit caractères par cellule. Le défilement horizontal
  existant conserve les mots et les chemins sans élargir la fenêtre entière.
- Mermaid 12.1.0 : la sanitisation retire volontairement styles inline et
  feuilles SVG. Le CSS local rétablit `fill:none` sur les liaisons, le centrage
  des textes dans les nœuds/acteurs, les traits discontinus et les couleurs des
  formes. La police sans-serif 16 px est fixée pour la mesure Mermaid et le
  rendu final. Les dimensions passives des marqueurs sont autorisées pour les
  flèches. Les diagrammes gardent leur taille naturelle et défilent horizontalement
  si nécessaire, afin de conserver des libellés lisibles. Le texte des acteurs
  ne reçoit plus le contour réservé à leurs cadres ; aucun style, script, lien
  externe ou `foreignObject` n’est autorisé.
- Sommaire : poignée sur la limite droite de la colonne, capture du pointeur
  pendant le glissement ; flèches gauche/droite par pas de 16 px, Début/Fin pour
  les bornes, double-clic pour revenir à 320 px. Une annulation du pointeur
  restaure la largeur antérieure. Largeur persistante 192–600 px, affichage
  plafonné à 45 % du lecteur ; la largeur choisie retrouve sa valeur après
  agrandissement de la fenêtre. Sous 56 rem, le sommaire est au-dessus du
  document et la poignée masquée.

Les préférences utilisent le fichier atomique Rust existant, sans nouvelle
capacité IPC. `tocWidth` est optionnel à la lecture des anciens fichiers v1 et
reçoit 320 par défaut ; les autres réglages sont conservés. Rust refuse les
largeurs hors bornes. Aucun changement de dépendance ou de lockfile.

## Références vérifiées

- [Mermaid, configuration](https://mermaid.js.org/config/schema-docs/config.html),
  version locale 12.1.0 ; règles de géométrie vérifiées aussi dans son code livré.
- [SVG fill](https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Attribute/fill) :
  le remplissage par défaut des paths est noir si `fill:none` disparaît.
- [Pointer capture](https://developer.mozilla.org/en-US/docs/Web/API/Element/setPointerCapture)
  et [événements Svelte](https://svelte.dev/docs/svelte/svelte-events), Svelte 5.57.1.
- [Séparateur redimensionnable WAI-ARIA](https://www.w3.org/WAI/ARIA/apg/patterns/windowsplitter/) :
  focus, orientation, bornes et valeur accessibles. Les deux avertissements Svelte
  qui classent `separator` comme non interactif sont supprimés localement avec
  commentaire ; la poignée reste focusable et commandable au clavier.
- [Valeur par défaut Serde](https://serde.rs/field-attrs.html) pour la compatibilité
  de la configuration existante, Serde 1.0.229.

## Validation

Diff exact : [READING_LAYOUT_DIFF.sha256](READING_LAYOUT_DIFF.sha256).
Hôte Linux Mint 22.3 x86_64/X11, GTK 3.24.41, WebKitGTK 2.52.6 ; Node 24.18.0,
pnpm 12.8.1, Rust 1.91.1.

| Contrôle | Résultat |
| --- | --- |
| `pnpm test` | 76 tests / 21 fichiers réussis |
| `pnpm check` | 0 erreur, 0 avertissement |
| `pnpm lint`, `pnpm format:check` | Réussis |
| `cargo test --manifest-path src-tauri/Cargo.toml` | 42 tests réussis |
| `cargo clippy --manifest-path src-tauri/Cargo.toml -- -D warnings` | Réussi |
| `cargo fmt --manifest-path src-tauri/Cargo.toml --check` | Réussi |
| Syntaxe des deux scripts Python | Réussie |
| Harness WebKit, deux lancements | 29 contrôles réussis ; fixture inchangée |

La recette `DISPLAY=:0 XAUTHORITY=/home/oem/.Xauthority /usr/bin/python3
tests/integration/layout_native.py` suit une compilation
`VITE_LAYOUT_HARNESS=1 pnpm tauri build --debug --no-bundle --features l09-harness`.
Elle vérifie le défilement des tableaux et diagrammes sans débordement global,
les libellés contenus dans les neuf nœuds et les acteurs de séquence, l’absence
de remplissage sur les liaisons et de contour sur le texte des acteurs, les
marqueurs et l’absence de styles/contenus actifs dans le SVG. Puis réglage au
clavier, glissement XTest de 192 à 400 px, sauvegarde effective par Rust, thème
sombre, fenêtre 640×480 et zoom 200 %, retour à 960 px et redémarrage conservant
400 px. La largeur des cellules et les limites des textes sont mesurées dans
WebKit ; aucun snapshot DOM ne remplace ces contrôles géométriques.

Logs et captures inspectées : `/tmp/gnu-mdv-layout.oagim6qa/` (`table.png`,
`diagram.png`, `sequence-dark.png`, `small-zoom.png`). Les logs antérieurs de
`/tmp/gnu-mdv-layout.el0y2yo7/` correspondent à la première recette avant
correction du contour des acteurs et conservation de la taille naturelle.
Les tests/statique/build sont consignés dans `/tmp/gnu-mdv-layout-*.log`.

Reconstruction normale sans variable de harness : `pnpm tauri build --debug
--no-bundle`. Les ressources normales ne contiennent pas `l09-report-layout`.
Smoke du binaire normal sans harness : quatre contrôles AT-SPI réussis
(ouverture CLI, poignée accessible, libellés du graphe, libellés de séquence),
avec profil et Xephyr jetables. Commande de cette recette :
`DISPLAY=:0 XAUTHORITY=/home/oem/.Xauthority /usr/bin/python3
/tmp/gnu-mdv-layout-normal-smoke.py`. Script conservé localement ; logs et
résultat dans `/tmp/gnu-mdv-layout-normal.nqh9v7uj/`. Ce smoke ne refait pas les
29 contrôles géométriques du harness et ne qualifie pas une installation.
Binaire normal disponible : `src-tauri/target/debug/gnu-mdv`.
SHA256 : `ad6873247ffb077d94eca3a62520643e468388382e74aed1a9b3de1a1066a8d9`.

## Paquets régénérés après acceptation

Le 12 octobre 2026, à la demande utilisateur, `pnpm tauri build --bundles
appimage,deb,rpm` a réussi : binaire release optimisé et trois paquets Linux
x86_64, version 0.3.0. Variables VITE de harness retirées, aucune feature Rust de
harness. Les sources sont inchangées par rapport au manifeste ci-dessus ; les
76 tests frontend, 42 Rust et 29 contrôles géométriques restent les preuves
antérieures de ce même diff, sans réexécution des suites pour le seul packaging.

Inventaire courant et SHA256 : [READING_LAYOUT_PACKAGES.json](READING_LAYOUT_PACKAGES.json).
Les fichiers sont sous `src-tauri/target/release/` et `bundle/{appimage,deb,rpm}` ;
`bundle/SHA256SUMS` permet de vérifier les quatre artefacts depuis ce dossier.
Les anciens artefacts à ces chemins ont été remplacés ; les inventaires G3/V5
restent historiques.

- DEB : extraction, métadonnées/version/architecture/runtime, entrée desktop,
  quatre extensions MIME, licences et aide/version réussis.
- RPM : intégrité 7-Zip, extraction cpio, entrée desktop, licences et aide/version
  réussies. Les exécutables DEB/RPM correspondent au release après normalisation
  du seul marqueur de format Tauri `__TAURI_BUNDLE_TYPE_VAR_{UNK,DEB,RPM,APP}` ;
  leurs empreintes physiques propres sont conservées dans l’inventaire.
- Release normal : quatre contrôles AT-SPI réussis (ouverture CLI, poignée du
  sommaire accessible, libellés flowchart et séquence) sur bureau Xephyr jetable,
  sans harness. Logs `/tmp/gnu-mdv-layout-release.k_drxi65/`.
- AppImage : cinq contrôles réussis, aide/version, ouvertures relatives FUSE à
  froid/chaud depuis des CWD distincts, extraction avec chemin absolu sous trace
  sans connexion IP observée. Logs `/tmp/gnu-mdv-appimage-native.5jof1kir/`.

Commandes, hashes et logs complémentaires dans l’inventaire et
`/tmp/gnu-mdv-repackage.08vxbt5l/`. Le cache debug généré a été nettoyé pour libérer
l’espace de compilation ; le binaire debug et ses licences ont été conservés
et vérifiés à l’identique.

Aucune installation sur OS indépendant ou cible RPM native, ni recette humaine
Orca, n’a été exécutée. L’extraction AppImage relative sans OWD reste non
qualifiée. G3 reste ouverte ; aucune publication ni aucun tag.
Windows/macOS restent non qualifiés.

La fixture durable `tests/fixtures/layout/document.md` reproduit un tableau à
huit colonnes, le graphe de dépendances montré dans la capture et une séquence.
Le harness `VITE_LAYOUT_HARNESS=1` teste le rendu réel et les bornes au clavier ;
`tests/integration/layout_native.py` utilise un bureau Xephyr propre pour un
glissement XTest réel, des captures et un redémarrage avec les mêmes préférences.
Les événements clavier DOM du harness ne constituent pas une recette humaine.
