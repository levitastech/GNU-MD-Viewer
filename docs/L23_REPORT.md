# P4 · Revue de sécurité L23

Préparation et premiers contrôles le 15 décembre 2026. Base applicative
`1c8b37e98e5a2f8dc60fcaa08f57d0fc708669d5`, puis mise à jour des dépendances
dans le diff courant. Environnement Garuda Linux x86_64, noyau 7.3.5-zen1-1-zen,
WebKitGTK 2.54.3, GTK 3.24.52, Xvfb/X11, Node 24.18.0, pnpm 12.8.1 et
Rust/Cargo 1.100.0. G3 et L22 restent en qualification. Les résultats ci-dessous
concernent cet environnement et les binaires identifiés.

## Inventaire et mises à jour

| Contrôle | Avant | Après mise à jour |
| --- | --- | --- |
| `pnpm audit --prod --json` | 8 avis, dont 2 élevés | 0 avis signalé |
| `pnpm audit --json` | 27 avis, dont 1 critique et 9 élevés | 2 avis modérés, sur `minimatch` via ESLint |
| `cargo audit --file src-tauri/Cargo.lock --json` | 5 vulnérabilités signalées | 0 vulnérabilité signalée et 10 avertissements maintenus |

- **Lecture et rendu.** markdown-it 15.0.3, DOMPurify 3.5.0 et Mermaid 12.4.1.
  Mermaid résout maintenant KaTeX 0.18.10 en plus du KaTeX 0.19.0 direct.
  Les profils de filtrage, les familles de diagrammes autorisées et les budgets
  du projet restent en vigueur. [markdown-it 15.0.3](https://github.com/markdown-it/markdown-it/releases/tag/15.0.3),
  [DOMPurify 3.5.0](https://github.com/cure53/DOMPurify/releases/tag/3.5.0),
  [API Mermaid 12.4.1](https://mermaid.js.org/config/setup/mermaid/interfaces/Mermaid.html),
  [avis KaTeX](https://github.com/advisories/GHSA-238p-pmpm-9mq7).
- **Rust.** `serde_json` 1.0.157, `url` 2.5.9, `cookie` 0.18.3 et `serde`
  1.0.230, en remplacement de la version `serde` retirée du registre pour les
  nouvelles résolutions. Les cinq avertissements de maintenance, trois de
  sûreté et deux versions transitives retirées restent visibles dans l’audit.
  [RustSec serde_json](https://rustsec.org/advisories/RUSTSEC-2026-0650),
  [RustSec url](https://rustsec.org/advisories/RUSTSEC-2026-0592),
  [RustSec cookie](https://rustsec.org/advisories/RUSTSEC-2026-0594).
- **Outils.** Vite 8.3.3, `undici` 8.14.1 et `cross-spawn` 7.1.2. Les deux
  avis `minimatch` restent à traiter dans le graphe de développement.
  [GHSA-g3hv-75wg-m249](https://github.com/advisories/GHSA-g3hv-75wg-m249),
  [GHSA-c859-jr93-m5j4](https://github.com/advisories/GHSA-c859-jr93-m5j4).

RustSec interrogé par `cargo-audit` 0.22.2, base
`e38d1f9528843c0beafa140dfd9f646e74728dec`, sans exclusion. Les audits portent
sur les avis connus des registres à cette date. La vérification de l’empreinte
du lockfile exact complète le résultat :

| Fichier | SHA-256 |
| --- | --- |
| `pnpm-lock.yaml` | `a8a8ccd61777d8a7878c2d8d00f8e96c0228cab73223b9c288a5192389289ead` |
| `src-tauri/Cargo.lock` | `4050d0afea1735412b85413132d32e3f60a85cd1f6428e66eb501f2fee980a42` |

Empreinte du diff binaire par rapport à la base, pour `package.json`,
`pnpm-lock.yaml`, `src-tauri/Cargo.toml`, `src-tauri/Cargo.lock` et
`THIRD_PARTY_NOTICES.md` :
`89a9d17a6b4b86f774b6204ce469868b76934582f3221e3cf06d47d078038181`.

L’inventaire `pnpm licenses list --prod --json` compte 142 entrées, dont
`elkjs` 0.12.2 en EPL-2.0 ou GPL-3.0-or-later. `khroma` 2.1.0 est signalé
sans champ SPDX, avec son texte MIT dans l’archive locale. L’inventaire des
licences du contenu empaqueté reste à établir en L26/L28.

## Contrôles exécutés

| Scénario | Contrôle et résultat |
| --- | --- |
| Rendu et contrats frontend | Sur le diff, `pnpm test` 76/76, `pnpm check` 0 erreur et 0 avertissement, `pnpm lint` et `pnpm format:check` réussis. Le pair markdown-it `^14` déclaré par `markdown-it-todo-lists` reste signalé et les tests de tâches passent. |
| Services Rust | `cargo test --manifest-path src-tauri/Cargo.toml --locked --lib` avec répertoire cible dédié et symboles de débogage désactivés, 42/42. `cargo fmt --manifest-path src-tauri/Cargo.toml --all -- --check` réussi. |
| Surface IPC et CSP | Comparaison statique. Les 16 commandes du manifeste, du handler Rust et de la capacité `main-reader` concordent. La capacité désigne la fenêtre locale principale. La CSP source ne contient ni origine réseau générale ni `unsafe-eval`. |
| Associations | `bash tests/integration/check_v5_associations.sh` réussi sous profil jetable. Les quatre extensions ont les métadonnées attendues, et l’association de test disparaît après retrait des entrées simulé. |
| Rendu sans réseau, binaire d’octobre | Dans un namespace réseau isolé par bubblewrap, Xvfb et bus D-Bus jetable. Ouverture du corpus V5, titre, libellés Mermaid, fallback de diagramme, formule et image distante remplacée par son libellé. Cinq contrôles réussis et SHA-256 du document identique. |
| Observation réseau, même binaire | Sur un second bureau jetable avec réseau disponible, cinq contrôles de rendu réussis. `strace -f -e trace=connect,sendto,sendmsg,sendmmsg` n’a relevé aucune adresse `AF_INET` ni `AF_INET6` dans cet arbre de processus. |
| Rendu et réseau, nouveau DEB | Même recette rejouée sur le binaire extrait du DEB reconstruit. Cinq contrôles réussis par exécution, document inchangé et aucune adresse `AF_INET` ou `AF_INET6` relevée par la trace. |
| Marqueurs d’instrumentation | Recherche négative dans le frontend `dist` et dans le binaire extrait du nouveau DEB pour les marqueurs connus des harness L04/L09 et du suivi de cycle de vie V5. |

Le binaire d’octobre lu depuis `/usr/bin/gnu-mdv` correspond au binaire du DEB
de [l’inventaire d’octobre](READING_LAYOUT_PACKAGES.json), SHA-256
`bd704332ff449eabe635395e047cfca22f6de738f2822974e192224ae822f181`.
La recette a utilisé un deuxième processus, profil temporaire, bus séparé
et accès en lecture seule aux documents de test. Le corpus est
[`tests/fixtures/v5/document.md`](../tests/fixtures/v5/document.md).
Pilote AT-SPI `native-smoke.py`, SHA-256
`ea4602578ae3e460be256f6f598d738736b879a47ffb43cea39d896a4e7ed485`.
Le pilote et les traces sont conservés localement dans
`/tmp/gnu-mdv-p4-tools.0Gb9LU/`. Les premières tentatives AT-SPI ont rencontré
des différences d’activation du bus sur Garuda. La recette réussie a sélectionné
`ATSPI_DBUS_IMPLEMENTATION=dbus-daemon` et utilisé les interfaces de texte
AT-SPI en plus des noms accessibles.

## Prépaquets Linux reconstruits

Commande `pnpm tauri build --bundles deb,rpm,appimage -- --locked`, avec les
lockfiles vérifiés. Le binaire release a compilé, puis DEB et RPM ont été
générés. `linuxdeploy` a échoué au téléchargement du runtime AppImage.
Le second passage avec `APPIMAGE_EXTRACT_AND_RUN=1` a préparé l’AppDir.
L’empaquetage a réussi en passant à `appimagetool --runtime-file` le
[runtime x86_64 téléchargé](https://github.com/AppImage/type2-runtime/releases/tag/continuous),
dont le SHA-256 `617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46`
a été vérifié auprès de la release amont.

| Artefact 0.3.0 x86_64 | SHA-256 | Contrôle |
| --- | --- | --- |
| DEB | `5c31354575c4d115ce26ed949b5748d2b846cc311ba37fbf8bf8931238e464cf` | Extraction, dépendances, lanceur, quatre extensions MIME, notices et `--version` vérifiés. |
| Binaire extrait du DEB | `ea57dbda721350a5d0acf2b145a9022c1cc72949afed8fbbe3359ce5aed06375` | Deux exécutions WebKitGTK/X11 réussies selon la recette ci-dessus. Symbole GLIBC le plus récent référencé par cet exécutable : `GLIBC_2.39`. |
| RPM | `2c3227eb613b53826b55f649d644e5a53199a3ee12825f67894c584572e4d5ea` | Intégrité d’archive, extraction, lanceur, MIME, notices et `--version` vérifiés. Installation native à réaliser sur une cible RPM. |
| AppImage | `42e51cb87d54f1a28da92233752d020da7738145ece0e9fae6ed951d10da5809` | Exécution en mode extraction sur Garuda, hors ligne, avec les cinq contrôles de rendu réussis. |

Les paquets sont internes, construits sur Garuda. L’extraction suivie d’un
test de lancement fournit une preuve de lancement sur cet hôte. La recette
d’installation et de désinstallation sur la matrice cible reste à réaliser.

L’inspection de 159 bibliothèques de l’AppDir avec `readelf --version-info`
relève des références à `GLIBC_2.44` dans WebKitGTK, JavaScriptCoreGTK et
SQLite. Cette AppImage est incompatible avec la glibc 2.39 d’Ubuntu 24.04.
La reconstruction du format destiné à cette cible doit partir d’une base de
build compatible. [Compatibilité AppImage selon Tauri](https://v2.tauri.app/distribute/appimage/#limitations),
[Base Ubuntu 24.04 LTS](https://documentation.ubuntu.com/release-notes/24.04/).

Tauri distingue les permissions IPC de la décision de navigation. La revue
statique n’a trouvé aucune garde de navigation native propre à l’application
dans le constructeur de la WebView. Le routage contrôlé des liens du document
est présent. Le résultat de qualification sur ce point reste ouvert.
[Capabilities Tauri](https://v2.tauri.app/security/capabilities/),
[CSP Tauri](https://v2.tauri.app/security/csp/).

## Qualification restante

La [reprise Ubuntu](L25_REPORT.md) consigne le contrôle Clippy, les preuves
d’installation, de désinstallation et d’observation réseau sur le DEB
reconstruit, ainsi que le diagnostic Orca. La couverture complète du corpus
de confinement sur les paquets retenus, l’accessibilité et les mesures sur
la machine de référence restent à documenter. G4 et la publication demeurent
en attente.

Les audits ont été relancés le 15 décembre sur les lockfiles utilisés pour
les paquets corrigés. `pnpm audit --prod --json` relève zéro avis de production.
`cargo audit --file src-tauri/Cargo.lock --json` relève zéro vulnérabilité et
dix avertissements, détaillés plus haut.

## Reprise après G3 et L22

Rattacher le ZIP de la recette humaine aux empreintes des paquets, puis
vérifier les critères de G3 avec les preuves installées L22. Sur les paquets
gelés, compléter la couverture défensive des permissions, des ressources
révoquées, du confinement et de la navigation native. Recontrôler la CSP,
l’absence des marqueurs de diagnostic et les audits des lockfiles réellement
utilisés. Toute nouvelle reconstruction demande de corréler les empreintes et
de rejouer les contrôles touchés. [Recette et rapport G3](QUALIFICATION_PORTABLE.md).
