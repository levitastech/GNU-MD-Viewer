# P4 · Inventaire des notices des prépaquets Linux

Contrôles du 15 décembre 2026 sur les prépaquets internes 0.3.0 x86_64
construits sur Ubuntu 24.04.5. Les entrées de build et l’empreinte du
DEB sont consignées dans le [rapport L25](L25_REPORT.md).

## Contenu observé

| Contrôle | Résultat |
| --- | --- |
| DEB, SHA-256 `77ca6a8c5d45483fccae8b0a2687e16d0b4824ecde06a6386cde214244607eea` | Copie de `LICENSE` et de `THIRD_PARTY_NOTICES.md` dans `usr/lib/GNU-MD Viewer/`. L’emplacement Debian `usr/share/doc/gnu-md-viewer/copyright` reste à préparer avec l’inventaire complet. |
| AppImage avant correction, SHA-256 `1dddac291e365dc682ba0ced186aa0fd30f2df7d7ec30a295c8ca78819cca43c` | Licence et notices du viewer présentes. Les bibliothèques embarquées apportent 111 fichiers `usr/share/doc/*/copyright`. Parmi eux, 81 mentionnent au moins un texte commun absent de l’archive. Quinze noms distincts sont concernés, dont des textes référencés par les notices de WebKitGTK et JavaScriptCoreGTK. |
| Dépendances JavaScript | `pnpm licenses list --prod --json` recense 142 entrées, dont `elkjs` sous EPL-2.0 ou GPL-3.0-or-later. Le champ manquant pour `khroma` est couvert par son texte MIT inspecté en L23. |
| Dépendances Rust | `cargo metadata --locked --offline --manifest-path src-tauri/Cargo.toml --filter-platform x86_64-unknown-linux-gnu --format-version 1` donne 314 paquets atteignables par les dépendances normales et 333 avec les dépendances de build, projet inclus. Chaque paquet de cet inventaire a une licence déclarée. Ce graphe sert au rapprochement avec le contenu livré. |

Les sorties brutes et la liste des références sont dans
`target/p4-verification.IeeUeD/`. L’inventaire JSON a pour SHA-256
`11112c5c967b66a89852e1ba1929013b71719564ddd4c88257fc34997f7343ae`.
Les références absolues des notices Ubuntu suivent le format système.
[Politique Debian sur les notices](https://www.debian.org/doc/debian-policy/ch-docs.html#copyright-information).

## AppImage Ubuntu corrigée

Le [profil Ubuntu de bundling](../src-tauri/packaging/ubuntu-appimage.conf.json)
ajoute le dossier `usr/share/common-licenses` de `base-files` 13ubuntu10.5
depuis le système de build.
Commande utilisée avec le binaire release déjà compilé :

```sh
pnpm tauri bundle --bundles appimage \
  --config "$PWD/src-tauri/packaging/ubuntu-appimage.conf.json"
```

L’AppImage reconstruite a pour SHA-256
`597f14eeb430b79db13c498dbc6ad3608cc69418511c56ecf8260bf803da7f06`.
L’extraction contient les 17 entrées du dossier Ubuntu, dont les 15 noms
référencés. La comparaison des fichiers et des cibles de liens en dehors
de ce dossier donne un inventaire identique. Le binaire embarqué conserve
le SHA-256 `dd41c49c704e599093eb3e24247d8e552b3c69441d50ec5098c13affd5db7907`.
Dans la VM de recette Ubuntu, le runtime WebKitGTK système a été retiré
avant essai. `v5_appimage_smoke.py` retrouve cinq contrôles réussis en FUSE
et pour la CLI/extraction. La recette de rendu V5 en réseau isolé réussit ses
cinq contrôles avec la même AppImage.
[Fichiers additionnels AppImage avec Tauri](https://v2.tauri.app/distribute/appimage/#custom-files),
[Contenu Ubuntu de base-files](https://packages.ubuntu.com/noble/all/base-files/filelist).

La version `0.3.0` concorde dans les trois manifestes du projet, le contrôle
du DEB et la sortie `--version` de l’AppImage. L’inventaire local
`internal-packages.json` relie les deux paquets internes à la base Git, au diff
de construction, au profil Ubuntu et aux lockfiles. Son SHA-256 est
`c1a2120df8dd82ca82cd6161f296dc8b8ce991a712be0d1b316259d0868b2e52`.

La rédaction des guides d’utilisation, de build, de contribution et de
recette est terminée pour les prépaquets internes. Les
[notes 0.3.0](RELEASE_0.3.0.md) et le [guide des packs](QUALIFICATION_PORTABLE.md)
identifient les modes d’installation, les essais réalisables et les retours
attendus.

La clôture formelle L26 attend G3/L22. L’inventaire final doit encore relier les textes, attributions
et accès aux sources nécessaires au contenu du paquet final, y compris les
composants empaquetés dans l’exécutable et le frontend. Le nom public et
l’attribution du projet restent à confirmer selon l’[ADR 0001](adr/0001-licence-et-nom.md).
[Mozilla MPL 2.0](https://www.mozilla.org/en-US/MPL/2.0/),
[Eclipse EPL 2.0](https://www.eclipse.org/org/documents/epl-2.0/EPL-2.0.pdf).
