# P4 · Reconstruction et recette sur Ubuntu 24.04

Préparation de L25 et reprise de la recette installée G3 le 15 décembre
2026. Base Git `1c8b37e98e5a2f8dc60fcaa08f57d0fc708669d5` avec les mises à
jour de dépendances de [L23](L23_REPORT.md). Le diff des entrées de build a
pour SHA-256 `89a9d17a6b4b86f774b6204ce469868b76934582f3221e3cf06d47d078038181`.
L’AppImage produite sur Garuda dépend de `GLIBC_2.44`. Cette recette vise
un nouveau paquet construit sur la glibc 2.39 d’Ubuntu 24.04.

## Environnements séparés

Deux VM QEMU/KVM x86_64 ont démarré à partir de la même image officielle
Ubuntu Minimal 24.04.5 du 11 décembre 2026. Les disques de travail ont chacun
leur propre overlay. La signature du manifeste porte l’empreinte de la clé
Canonical `D2EB44626FDDC30B513D5BB71A5D6C4C7DB87C81`. L’image a pour
SHA-256 `998917f30f02a11770923b651ee0b8526b54096b375981b4b3d1fbf232e59b60`.
L’image démarrée rapporte un noyau `6.8.0-155-generic` et glibc 2.39.
[Image Ubuntu Minimal](https://cloud-images.ubuntu.com/minimal/releases/noble/release/),
[Vérification des images Ubuntu](https://ubuntu.com/docs/public-images/public-images-how-to/verify-image-checksum/).

La VM de build dispose de 4 vCPU et de 5 Gio. La VM de recette dispose de
2 vCPU et de 2,25 Gio. Le matériel de l’hôte est celui relevé en L23
(Garuda Linux, Intel Core i7-7700HQ). Les VM servent à la qualification
d’installation, de lancement et de rendu, avec un bureau X11 Xvfb jetable.
Le protocole de performance L24 garde sa machine physique de référence.

Le transfert des paquets système a utilisé un cache local après des délais
de téléchargement APT. Les archives `.deb` du cache ont été comparées aux
SHA-256 des index APT authentifiés par Ubuntu. La recette s’effectue sur
une VM distincte équipée uniquement des outils nécessaires à l’installation
et aux essais de bureau.

## Première reconstruction 0.3.0

`pnpm tauri build --bundles deb,appimage -- --locked` a compilé le binaire
release et généré le DEB avec Rust/Cargo 1.91.1, WebKitGTK 2.52.6
(`2.52.6-0ubuntu0.24.04.2`) et GTK 3.24.41. Les quatre manifestes et lockfiles
ont les empreintes du dossier L23. Le frontend normal contient 20 polices
WOFF2 et la recherche des marqueurs de harness connus est négative.

Le premier assemblage AppImage s’est arrêté dans `linuxdeploy`, après
préparation de l’AppDir. `appimagetool` a terminé l’empaquetage dans la même
VM avec `--runtime-file`, à partir du runtime x86_64 amont dont la somme
SHA-256 vérifiée est `617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46`.
[Runtime AppImage amont](https://github.com/AppImage/type2-runtime/releases/tag/continuous).

| Artefact Linux x86_64 | SHA-256 |
| --- | --- |
| DEB | `c6048eb8fa3b16c10cc8d52bbe5af7eb778db4b8281bc5afc8e7ab56501af5ed` |
| Binaire extrait du DEB | `649348a6df495161ba3f063162c3240cfb73af4d577969d9aadd971ef4a48528` |
| AppImage | `6b235ac18d8e84e88b81cb67173c1c819bd2f4120ddc3da7e6aebd4ea6adb2a9` |

Après extraction de l’AppImage finale, `readelf --version-info --wide` a
inspecté 177 fichiers ELF, dont 173 référencent glibc. Le niveau le plus élevé
est `GLIBC_2.39`, référencé par `usr/bin/gnu-mdv`. L’analyse de l’AppDir de
Garuda par le même protocole relève `GLIBC_2.44`. Le DEB Ubuntu référence
également `GLIBC_2.39`. Ses dépendances, son entrée desktop, les quatre
associations MIME, ses notices et sa commande `--version` ont été inspectées.

## Contrôles de la première reconstruction

| Scénario | Résultat |
| --- | --- |
| Frontend en VM Ubuntu | Node 24.18.0, pnpm 12.8.1, installation avec lockfile figé, 76 tests réussis et `pnpm check` sans erreur ni avertissement. |
| Clippy sur l’hôte Garuda | `cargo clippy --manifest-path src-tauri/Cargo.toml --locked --all-targets -- -D warnings` réussi avec Rust 1.100.0, sur les mêmes sources et lockfiles. |
| Bureau de recette | Xvfb 1280 × 900 et bus D-Bus de session vérifiés. Aucun `node`, `pnpm`, `rustc`, `cargo`, `gcc` ou runtime WebKitGTK 4.1 système avant les essais du viewer. |
| AppImage avec FUSE | `tests/integration/v5_appimage_smoke.py`, 5 contrôles réussis. Aide, version, ouverture relative à froid et à chaud depuis deux répertoires, puis ouverture absolue en extraction sans connexion IP observée par `strace`. |
| AppImage hors ligne | Sous `unshare --net`, en extraction, les cinq contrôles AT-SPI du corpus V5 passent et le document reste identique. |
| AppImage sur Garuda | La même AppImage construite sur Ubuntu passe aussi les cinq contrôles du corpus V5 en mode extraction dans un espace réseau isolé sur l’hôte Garuda. |
| Installation DEB | `dpkg -i` signale le runtime WebKitGTK absent dans la VM de recette. `apt-get --no-download --no-install-recommends -f install` le résout depuis le cache préparé, puis le binaire installé correspond à l’empreinte du DEB et annonce `0.3.0`. |
| DEB installé hors ligne | Les cinq contrôles du corpus V5 passent sous `unshare --net` ; le document reste identique. |
| DEB avec réseau observable | Les cinq contrôles du corpus V5 passent. Aucune adresse `AF_INET` ou `AF_INET6` dans la trace du processus et de ses descendants (`connect`, `sendto`, `sendmsg`, `sendmmsg`). La première tentative a été interrompue par un échec d’initialisation GTK sur le serveur Xvfb ; la reprise a utilisé un écran dédié. |
| Recette DEB X11 | 43 contrôles réussis, dont les quatre extensions MIME, huit ouvertures réelles par double-clic, glisser-déposer multiple, recherche, zoom, sauvegarde atomique, UTF-8 invalide, Mermaid, KaTeX et navigation aller-retour par lien relatif. Les empreintes des documents testés restent identiques. |
| Endurance fonctionnelle | 50 cycles natifs ouverture/fermeture réussis dans le même processus installé, en alternant deux documents. Les 100 transitions et l’intégrité des documents ont été vérifiées. L’instrumentation des ressources et les budgets mémoire restent couverts par leurs recettes distinctes. |
| Désinstallation du DEB | `dpkg --purge gnu-md-viewer` retire le binaire, l’entrée desktop et le XML MIME. Le lecteur disparaît du choix par défaut et `dpkg --audit` reste vide. Les empreintes des neuf fichiers du profil de la recette sont identiques avant et après. |

La recette AppImage a été exécutée avant l’installation du DEB et du WebKitGTK
système. Le bureau minimal a été complété avec les bibliothèques graphiques
hôtes `libegl1`, `libegl-mesa0`, `libgles2` et l’outil de recette `gdbus` fourni
par `libglib2.0-bin`. Les premiers lancements sans EGL/GLES étaient bloqués
par ces bibliothèques hôtes manquantes.

La recette DEB étend `tests/integration/g3_installed_native.py` par cinq
contrôles du lien local dans `tests/fixtures/v3/document.md` et du retour depuis
`sub/guide.md`, déclenchés par événements souris X11. Le pilote temporaire
`g3-installed-linked.py` a pour SHA-256
`cbc78a06d4f1da31d15c90f9c773fe3d9ca24d0a9cfc91003c35516838a3c5fe`.

## Orca 46.1

La recette standard a lancé Orca sans obtenir d’annonce en pressant `h` depuis
le cadre de la fenêtre. Une seconde tentative a atteint le lien au clavier mais
s’est heurtée à un blocage d’initialisation de Speech Dispatcher, sans carte
audio dans la VM. Une instance d’eSpeak NG et de Speech Dispatcher avec socket
propre et sortie ALSA `null` a ensuite permis de vérifier les annonces dans le
journal Orca. Après `Tab`, le lien « Section » est annoncé et Orca sélectionne
le script WebKitGTK. Les touches `h` et `k` ont déplacé le point de lecture vers
le titre « Section » et le lien « Autre destination ». Le journal s’interrompt
pendant la génération de l’annonce de ces cibles. Leur annonce reste à valider.
Les essais consignent le résultat automatisé du lecteur d’écran.
[Commandes de navigation structurale d’Orca](https://help.gnome.org/orca/commands_structural_navigation.html).

Un témoin GTK minimal, avec la même WebView système et sans le code du viewer,
reproduit le cas du lien. `Tab` annonce « Section link », puis `k` atteint
« Autre destination » sans produire l’annonce attendue. Le témoin n’a pas
exécuté le contrôle du titre après cet échec. Le blocage d’annonce est donc
reproduit avec la pile Orca 46.1 et WebKitGTK 2.52.6 du banc d’essai ; la
cause précise demeure à isoler. Aucun essai humain à l’écoute n’a été effectué.

Les entrées natives L19 sont qualifiées sur Ubuntu 24.04.5 x86_64/X11.
G3 reste ouverte pour la validation de l’accessibilité et les autres contrôles
restants de la checklist. Windows, macOS et l’installation native RPM restent
hors de cette recette.

Les consoles et journaux de la campagne sont dans
`target/l25-ubuntu.ez6wvm/`, dossier local ignoré par Git. L’archive
`guest-evidence.tar.gz` a pour SHA-256
`eb9f6553202e2892a5d9abad95aa416a1f68a8ef18f3baf5634db614cf686655`.

## Recherche dans la WebView

Le harness V5 rejoué sur Garuda Linux et WebKitGTK 2.54.3 a trouvé deux échecs
de marquage, pour « Const » dans le texte et « greeting » dans le code. Les
résultats étaient comptés et la navigation fonctionnait. Les 50 cycles
instrumentés aboutissaient à zéro document, zéro watcher et zéro ressource ;
la fixture était intacte et la trace de `connect` ne relevait pas de socket
IP. Cette exécution échouait sur les deux contrôles de recherche.

La correction utilise CSS Custom Highlight quand la WebView propose cette API.
Le résultat est surligné sans transférer la sélection du champ au document.
Le marquage est retiré après fermeture de la recherche ou perte du résultat.
Les WebViews plus anciennes conservent la sélection native. Le harness vérifie
aussi la position du curseur pendant la recherche. Les 77 tests frontend,
`pnpm check`, `pnpm lint` et `pnpm format:check` passent sur ce diff.
[Documentation WebKit de CSS Custom Highlight](https://webkit.org/blog/14787/webkit-features-in-safari-17-2/).

## Prépaquets intégrant la correction

Même base Git et même VM de compilation. Le diff exact des entrées de build a
pour SHA-256 `a582a9ce3e4f27436013493f437a0bb24086a405a39962fb95bd3faf5c16e8d3`.
`pnpm tauri build --bundles deb,appimage -- --locked` a généré les deux paquets
release sans intervention sur l’assemblage AppImage.

| Artefact Linux x86_64 | SHA-256 |
| --- | --- |
| DEB | `77ca6a8c5d45483fccae8b0a2687e16d0b4824ecde06a6386cde214244607eea` |
| Binaire extrait du DEB | `e40a8f9280bc586bb9a263edfdc418f786d9b1a501963d3b723f05860c4349fe` |
| AppImage | `1dddac291e365dc682ba0ced186aa0fd30f2df7d7ec30a295c8ca78819cca43c` |
| Binaire extrait de l’AppImage | `dd41c49c704e599093eb3e24247d8e552b3c69441d50ec5098c13affd5db7907` |

Les paquets corrigés et leur manifeste sont conservés dans
`target/l25-ubuntu.ez6wvm/artifacts-search/`. Les 177 ELF de l’AppImage ont
été inspectés. Le niveau maximal reste `GLIBC_2.39`, requis par
`usr/bin/gnu-mdv`. Les recettes avant et après correction gardent chacune
leurs empreintes.

| Recette du paquet corrigé | Résultat |
| --- | --- |
| AppImage sur Ubuntu | 5/5 contrôles de lancement FUSE et CLI, puis 5/5 contrôles de rendu hors ligne en extraction. La VM disposait des bibliothèques graphiques indiquées plus haut et le WebKitGTK système avait été retiré avant ces essais. |
| AppImage sur Garuda | 5/5 contrôles de rendu hors ligne en extraction sous espace réseau isolé. La reprise avec `ATSPI_DBUS_IMPLEMENTATION=dbus-daemon` a rétabli le registre AT-SPI, indisponible lors du premier passage. |
| DEB sur Ubuntu | Dépendance WebKitGTK remise en place par APT, puis 45 contrôles X11/AT-SPI réussis. Le pilote reprend les 43 contrôles de la première recette et ajoute deux contrôles par capture d’écran. Le surlignage donne 720 pixels du fond attendu `#ffcf5c`, puis zéro à la fermeture de la recherche. |
| Sessions et retrait du DEB | Les 50 cycles et leurs 100 transitions passent dans la même instance ; le contenu des fixtures reste identique. La purge retire le binaire et les associations et préserve les neuf fichiers de profil. |
| Réseau du DEB | 5/5 contrôles de rendu en réseau isolé et 5/5 avec réseau observable. Aucune adresse IPv4 ou IPv6 dans les 2 241 lignes de la seconde trace. |
| Harness V5 sur Garuda | 22 marqueurs réussis, dont les 50 cycles et la recherche. Après fermeture, les compteurs de documents, ressources et abonnements reviennent à zéro. La fixture garde son empreinte et aucune adresse IP n’apparaît dans la trace de `connect`. |

Le pilote de capture `g3-installed-highlight.py` a pour SHA-256
`d1f8253456640ec910de57daae952b6f4edc7584a86d541afedb2c954d57370e`.
Le script de reprise et les preuves sont dans le dossier local de recette.
`guest-evidence-corrected.tar.gz` a pour SHA-256
`a990a520a3e2c192f1a7e5215d481bf728781920c6442df0e141d05deda279a8`.
Le parcours Orca documenté plus haut a été exécuté sur la première
reconstruction. La campagne ci-dessous reprend le parcours sur les paquets
corrigés.

## Recette complémentaire du 15 décembre

Les empreintes de la section précédente identifient le DEB et l’AppImage
testés. Le pilote natif du dépôt, SHA-256
`a10186a6a2e91b2c0ca4eec6ade2570cb3d4802f4d10f470304d56e907c91769`,
a été lancé dans la VM Ubuntu sous Xvfb et D-Bus avec
`g3_installed_native.py <dossier-preuves> --keyboard-only --corpus`.
La VM utilisait WebKitGTK 2.52.6. Les 42 contrôles passent, dont CommonMark,
le tableau GFM, la note, les cinq alertes, les états de tâches non modifiables,
la copie de code via `Ctrl+C`, le frontmatter UTF-8, le focus d’un titre depuis
le sommaire au clavier, la recherche littérale, l’aide et la réouverture,
le retrait et l’effacement des récents. Les documents ont gardé leur empreinte.

Une installation de la première construction sur la VM, suivie de son
remplacement par le DEB corrigé via `dpkg --install`, a préservé l’empreinte
de `preferences.json` au remplacement. Le nouveau binaire a retrouvé le zoom
à 130 % et rouvert le document depuis les récents. Les deux paquets portent
la version interne `0.3.0`. La source Markdown reste identique.

Sur Garuda x86_64, la même AppImage a passé les cinq contrôles de rendu du
corpus V5 en extraction dans un KWin Wayland 6.8.3 virtuel, sans Xwayland,
avec `GDK_BACKEND=wayland`. Cet essai couvre l’ouverture et le rendu.
Les événements d’association, le dépôt et l’accessibilité sur Wayland restent
à recetter.

### Orca avec enregistrement audio

Le pilote a placé le focus sur le lien « Section » avec `Tab`, puis généré
`h` et `k` dans des sessions indépendantes. Orca et Speech Dispatcher ont
utilisé un socket privé et eSpeak NG. Le périphérique PCM ALSA a écrit le son
synthétisé dans un fichier. Les annonces cibles ont été comparées aux journaux
d’Orca et les extraits audio ont été conservés pour écoute.
[Navigation structurale d’Orca](https://gnome.pages.gitlab.gnome.org/orca/help/features_reading_documents_structural_navigation.html).

| Pile x86_64/X11 | Paquet et scénario | Résultat |
| --- | --- | --- |
| Ubuntu 24.04.5, Orca 46.1, WebKitGTK 2.52.6 système | DEB corrigé installé | Le lien est annoncé au `Tab`. `h` atteint « Section » et `k` atteint « Autre destination ». Après chaque raccourci, le journal ne contient que l’écho de la touche pendant le délai de 32 s ; l’annonce de la cible échoue. |
| Garuda, Orca 51.2, AT-SPI 2.62.2, WebKitGTK 2.54.3 système | Exécutable exact extrait du DEB corrigé | `h` annonce « Section » et « heading 2 ». `k` annonce « Autre destination » et « link ». |
| Garuda, Orca 51.2, AT-SPI 2.62.2, WebKitGTK 2.52.6 embarqué | AppImage corrigée en extraction | `h` et `k` annoncent les mêmes cibles et leurs rôles. Le premier passage de `k` s’était arrêté au contrôle de focus initial ; la reprise a vérifié l’annonce du premier lien avant `k`. |

Les paquets Orca et Speech Dispatcher utilisés sur Garuda ont été extraits
dans un espace isolé après vérification des signatures Arch. Les preuves
locales sont dans `target/g3-audio.cfFlP8/`. L’archive
`ubuntu-corpus-upgrade-evidence.tar.gz` a pour SHA-256
`d238fe8566c11b6b0cb3e399e303573896872088c6630ee7550019fcb2127d68`.
Les WAV de la sous-arborescence `audio/` sont des enregistrements automatisés.
La validation humaine à l’écoute et l’écart restant avec Orca 46.1 maintiennent
G3 ouverte sur la matrice actuelle.

L’[inventaire L26](L26_REPORT.md) identifie une AppImage Ubuntu ultérieure
avec les textes de licence communs. Son binaire, ses bibliothèques et les
autres fichiers d’origine gardent leurs empreintes. Cette AppImage a passé
une nouvelle recette Ubuntu de lancement FUSE et de rendu hors ligne.

## Matrice et contrôles restants

| Cible | Preuve actuelle | Contrôle restant |
| --- | --- | --- |
| Ubuntu 24.04.5 x86_64/X11 · DEB | Installation, 45 contrôles natifs, 50 cycles, remplacement et purge sur VM indépendante. | Parcours humain avec Orca, notamment les annonces après `h` et `k`. |
| Ubuntu 24.04.5 x86_64 · AppImage | FUSE, CLI, transfert, extraction et rendu hors ligne sur VM sans WebKitGTK système. | Relever le mode réellement utilisé sur la machine de l’opérateur. |
| Ubuntu x86_64/Wayland · DEB et AppImage | Parcours utilisateur à documenter sur bureau Wayland. | Appliquer le pack G3 sur cette session pour contrôler double-clic, glisser-déposer, rendu et Orca. |
| Garuda x86_64 · AppImage | Extraction hors ligne, rendu Wayland avec KWin virtuel, annonces Orca 51.2 sur X11. | Associations et dépôt sous Wayland natif si cette ligne est retenue pour publication. |
| RPM, Windows, macOS | Cibles différées selon SG05. | Prévoir les recettes installées et exigences de publication avant de les annoncer. |

Le [pack portable G3/L25](QUALIFICATION_PORTABLE.md) enregistre la session, le
format, les empreintes et le résultat de chaque geste. L25 reste ouvert sur
les cibles actuelles jusqu’au retour des recettes restantes et de G3/L22.
