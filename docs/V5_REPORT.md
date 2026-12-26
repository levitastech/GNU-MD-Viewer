# P3/V5 — Entrées, recherche, intégration et prépaquets

Date : 11 octobre 2026. Version de travail : **0.3.0, non publiée**.
Base de validation : `8d05806` sur `dev` + diff V5 identifié par le manifeste
[V5_DIFF.sha256](V5_DIFF.sha256). Les sources et ce dossier de preuves sont
intégrés ensemble au commit V5 ; les artefacts locaux restent hors dépôt.
Aucun push, tag ou publication. Ce rapport distingue implémentation, recette
automatisée et qualification installée ; il ne déclare pas G3 sur la seule
présence d’un paquet.

## Matrice et statut

Linux Mint 22.3 x86_64 (VM), X11 `:0`, WebKitGTK 2.52.6, Rust 1.91.1,
Node 24.18.0, pnpm 12.8.1. Bus D-Bus de test isolé et XDG_CONFIG_HOME
temporaire. Windows/macOS sont explicitement différés selon SG05 ; aucun
support natif annoncé. Les avertissements EGL/DRI de la VM ne qualifient pas
l’accélération graphique ni les budgets L24.

| Lot | Implémentation | Qualification |
| --- | --- | --- |
| L19 | CLI, instance unique, file native, drop Rust, événement macOS, associations | CLI et drop GTK/X11 automatisés, métadonnées isolées ; double-clic installé encore à recetter |
| L20 | Recherche, commandes, aide, focus, réduction de mouvement | Tests et parcours WebView Linux ; clavier physique et lecteur d’écran non exécutés |
| L21 | Annulation, fermeture concurrente, libération et corpus combiné | Races déterministes et 50 cycles natifs ; mesures mémoire/budgets reportées à L24 |
| L22 | Configurations de prépaquets Linux et dossier de recette | Résultats de construction et limites consignés ci-dessous ; installation propre nécessaire |

**G3 reste ouverte** tant que les exigences MVP n’ont pas de recette dans
l’application installée sur les cibles déclarées. L19/L22 ne sont pas clos
sur la seule préparation des associations ou l’extraction d’un paquet.
L20 attend sa recette humaine d’accessibilité ; L21 a ses preuves automatisées
mais reste ouvert avec ses prérequis L19/L20. Aucun lot V5 n’est marqué `done`.

## L19 — Entrées natives

`entries.rs` parse les arguments `OsString` et résout les chemins relatifs
contre le CWD de l’émetteur, indépendamment du document actif. `--help`/`-h`
et `--version`/`-V` fonctionnent sans GTK/WebView ; `--` accepte les noms
commençant par un tiret. Codes de sortie : 0 aide/version/lancement ou
transfert accepté, 2 option invalide, 1 échec de prévalidation du premier
chemin. Le code 0 ne garantit pas le rendu : lecture UTF-8, limites et erreurs
ultérieures sont affichées dans l’application et conservent le document actif.

Une invocation traite le premier chemin et signale les autres. Avant que la
WebView soit prête, la file conserve la dernière intention native, compte les
entrées supplantées et reste bornée à un chemin. À la consommation, Rust
réautorise par `DocumentRegistry`, puis le pipeline commun traite un jeton à
usage unique. La commande `take_native_entry` n’accepte aucun chemin ni
paramètre filesystem du DOM. Permission et garde de WebView principale
explicites, sans scope disque/home. Le polling global natif (200 ms) est
libéré à la destruction de l’application.

`tauri-plugin-single-instance` **2.5.3**, figé, MIT ou Apache-2.0, est
initialisé avant les autres plugins. Sa source publiée a été inspectée ; il
transfère argv et CWD via D-Bus sous Linux. Le lockfile ajoute uniquement cette
crate ; dépendances déjà résolues. Le transfert amont convertit les chemins
non Unicode avec remplacement : ils ne sont pas qualifiés. Un bus de session
est requis pour le mode graphique Linux. Aucun client réseau IP ajouté.

Les événements natifs `WindowEvent::DragDrop(Drop)` alimentent la file, sans
autorisation par JavaScript. `RunEvent::Opened` macOS est câblé derrière cfg ;
sa compilation/recette native est non exécutée. Métadonnées bundler des quatre
extensions et template Linux `Exec=gnu-mdv %F`. XML MIME embarqué dans
DEB/RPM ; `check_v5_associations.sh` vérifie reconnaissance, association et
retrait dans un profil isolé. Il ne modifie pas les associations de l’utilisateur
et ne vaut pas un double-clic installé.

## L20 — Recherche et commandes

Recherche littérale des nœuds texte rendus, code inclus à travers les spans ;
aucune recherche dans attributs/URLs, texte caché ou sources internes/sorties rendues
Mermaid/KaTeX. Les sources de fallback et diagnostics affichés restent recherchables. Groupement par bloc pour ne pas joindre artificiellement deux
paragraphes. Unicode NFD, minuscules, sigma grec normalisé ; accents conservés.
Occurrences non chevauchantes, compteur total, suivant/précédent cycliques.
La navigation conserve au plus 5 000 plages DOM et annonce cette limite si
elle est dépassée ; elle n’alloue pas une structure par caractère. La requête
n’est jamais utilisée comme regex ni réinjectée dans le HTML. Sélection native
du résultat courant, sans mutation SVG/MathML/liens. Saisie et mutations sont
coalescées sur 100 ms ; plages recalculées après enrichissement. Un remplacement
de document, reload compris, réinitialise la requête.

Ctrl sur Linux/Windows, Cmd sur macOS : O ouvrir, W fermer, F rechercher,
R recharger, T sommaire, Maj+T thème, +/− zoom, 0 reset. F1 aide. Recherche :
Entrée suivant, Maj+Entrée précédent, Échap fermer et retour du focus au
article. Les champs de saisie, sélecteurs, composition IME et événements déjà
traités sont préservés ; Ctrl/Cmd+F peut revenir au champ de recherche.
Focus visible et réduction de mouvement respectée. Les boutons existants
restent accessibles sans raccourci. Pas de qualification de lecteur d’écran
ou de clavier physique par un événement DOM synthétique.

## L21 — Races et nettoyage

Une fermeture lente pouvait effacer une ouverture plus récente au retour de
la révocation native. Le compteur d’intention protège maintenant également
la fin de `close()`, avec test de régression. Une lecture déjà annulée est
révoquée avant parsing. Le signal de session est transmis à la file Mermaid ;
un résultat tardif ne s’insère pas dans le document quitté. Initialisation
asynchrone interrompue si le composant a déjà été détruit.

Les tests couvrent A → B → A avec rendus retardés, fermeture lente suivie
d’ouverture et conservation du document après refus. La recette combinée
traverse code coloré, Mermaid valide/invalide, KaTeX, lien/ancres, badge distant
bloqué, recherche, thème, zoom, ouverture native à chaud et erreur UTF-8.
Les 50 cycles ouvrent/ferment le composant réel et les registres Rust.
Compteurs de watchers, observateurs de section/recherche et enrichissements
activés uniquement par le flag de build V5 ; compteurs Rust derrière
`l09-harness`. Aucun endpoint de diagnostic public. À fermeture : compteurs
frontend nuls, aucune session/document/sélection en attente ni session de
ressources native. Cela ne mesure pas la mémoire PSS et ne clôt aucun budget L24.

## Vérifications finales

Base `8d05806` + manifeste [V5_DIFF.sha256](V5_DIFF.sha256), version 0.3.0,
configuration Linux/X11/WebKitGTK ci-dessus. Attendu : contrats respectés,
pas de résultat tardif, sources inchangées, absence de connexions IP observées.

| Commande / scénario | Résultat |
| --- | --- |
| `pnpm test` | 21 fichiers, **73 tests réussis** |
| `pnpm check` | 0 erreur, 0 avertissement Svelte |
| `pnpm lint`, `pnpm format:check` | réussite |
| `cargo test --manifest-path src-tauri/Cargo.toml` | **41 tests réussis** |
| `cargo fmt --manifest-path src-tauri/Cargo.toml --check` | réussite |
| `cargo clippy --manifest-path src-tauri/Cargo.toml --all-targets -- -D warnings` | réussite |
| Harness V5, entrées CLI froid/chaud | 18 contrôles natifs initiaux réussis, 50 cycles ; `/tmp/gnu-mdv-v5.o5HE6Y` |
| Harness V5 avec drop GTK/X11 et save atomique combiné | **21 contrôles réussis**, 50 cycles ; `/tmp/gnu-mdv-v5.xJNcrZ` |
| Compteurs finaux | frontend 0 ; documents `(0, 0)` (sessions, sélections) ; sessions de ressources 0 |
| `strace -f -e trace=connect` | aucune connexion AF_INET/AF_INET6 observée dans ces recettes |
| Hash fixture et `cmp` du document lu | inchangés après cycles, y compris restauration après save atomique |
| `bash tests/integration/check_v5_associations.sh` | quatre extensions, MIME, choix et retrait isolés réussis ; `/tmp/gnu-mdv-associations.RQaTtk` |
| `pnpm tauri build --bundles deb,rpm,appimage` | compilation release et **3 prépaquets réussis** |
| `python3 tests/integration/inspect_v5_deb.py <deb>` | version/arch/dépendances, lanceur, MIME et notices réussis ; extraction `/tmp/gnu-mdv-deb.iw14s6ml` |
| Binaire release extrait, X11, corpus V5, `timeout 12s` sous strace | smoke sans panic, timeout 124 attendu, aucune connexion IP observée ; `/tmp/gnu-mdv-release-smoke.ok_o0g6g` |
| `pnpm tauri build --debug --no-bundle`, smoke normal X11 tracé 12 s | binaire normal reconstruit, sans harness, timeout 124 attendu et aucune IP ; `/tmp/gnu-mdv-debug-smoke.vtwhb3ow` |
| AppImage finale, FUSE/AT-SPI puis extraction tracée | **5 contrôles réussis** : aide/version, titres à froid/chaud par chemins relatifs, lancement absolu en extraction sans IP observée ; `/tmp/gnu-mdv-appimage-native.9ynw9m0b` |

Le complément combiné garde la recherche ouverte pendant un remplacement
atomique externe, vérifie sa remise à zéro, attend le nouveau rendu Mermaid,
KaTeX et code coloré, puis restaure le document avant les 50 cycles. Les tests
de races imposent séparément des délais de lecture/rendu/fermeture.

Le binaire release extrait ne contient aucun marqueur `L09_WEBVIEW_REPORT`,
`L04_WEBVIEW_REPORT`, `V5_DOCUMENT_COUNTS` ou `l09-report-v5_`. 60 clés d’assets
KaTeX et 20 clés `.woff2` sont présentes ; aucun chunk de harness dans le
frontend normal. La CSP de production conserve les restrictions antérieures,
sans HTTP ni script distant, sans feature devtools/harness. Le smoke ne vaut
pas une inspection visuelle humaine du rendu ni une installation propre.

La première tentative de bundling a refusé `Office` comme catégorie Tauri ;
remplacement par `Productivity`, puis construction DEB/RPM réussie. Vite
signale toujours des chunks Mermaid supérieurs à 500 Ko : ils restent différés,
ce n’est pas une validation des budgets de lancement/mémoire L24.

## Prépaquets internes

Inventaire exact : [V5_PACKAGES.json](V5_PACKAGES.json), avec SHA256, taille,
version, OS/architecture, mode et état de qualification. Artefacts locaux sous
`src-tauri/target/release/bundle/`, non versionnés et non publiés.

DEB, RPM et AppImage sont construits en mode release, sans instrumentation. Le DEB
extrait déclare `libwebkit2gtk-4.1-0` et `libgtk-3-0`, embarque icônes, MIME,
LICENSE et notices. L’extraction/inspection locale et le smoke X11 ne sont pas
une installation/désinstallation sur un OS propre. RPM reste non installé/non
qualifié sur un OS RPM. Les notices transitives et bibliothèques système
embarquées dans AppImage devront être inventoriées avant livraison publique.


## Recettes installées restantes pour G3

- Installer/désinstaller chaque format Linux retenu sur un environnement propre
  sans Node/pnpm/Rust ; vérifier séparément les prérequis WebKitGTK et l’offline.
- Double-clic à froid/chaud de `.md`, `.markdown`, `.mdown`, `.mkd`, espaces et
  Unicode ; répétition du drop natif simple/multiple dans le paquet installé ; vérifier
  qu’aucune association de la machine hôte de développement n’a été modifiée.
- Corpus complet dans le binaire release installé : enrichisseurs et polices
  embarqués, CSP et absence de privilèges/debug/harness, save atomique et recherche.
- Parcours au clavier physique et lecteur d’écran, fenêtre étroite et zoom 200 %.
- Windows NSIS/runtime WebView2 hors ligne et macOS APP/DMG non construits/non
  qualifiés faute d’environnement natif. Prévoir un runtime Windows autonome
  embarqué avant recette hors ligne ; téléchargement à l’installation incompatible
  avec ce profil. MSI seulement si le besoin est retenu.
- Inventaire complet et textes de licences transitives à figer avant livraison
  publique ; les notices directes ne prétendent pas satisfaire cet inventaire.

## APIs vérifiées avant code

Documentation officielle Tauri 2, schéma local CLI/API **2.12.1**, source Rust
**tauri 2.12.1** et crate **single-instance 2.5.3** ; Svelte **5.57.1** installé.
Sources consultées le 11 octobre 2026 :
[instance unique](https://v2.tauri.app/plugin/single-instance/),
[commandes Rust](https://v2.tauri.app/develop/calling-rust/),
[associations et bundler](https://v2.tauri.app/reference/config/),
[événements fenêtre Svelte](https://svelte.dev/docs/svelte/svelte-window),
[DEB](https://v2.tauri.app/distribute/debian/),
[RPM](https://v2.tauri.app/distribute/rpm/),
[AppImage](https://v2.tauri.app/distribute/appimage/).
Les APIs effectivement compilées font foi ; aucune qualification Windows/macOS
n’est déduite de cette consultation documentaire.

Les sources de fallback et diagnostics d’enrichissement réellement affichés
restent recherchables ; seules les sources internes et sorties SVG/MathML/KaTeX
rendues sont exclues.

## Dépôt natif GTK/X11

Commande supplémentaire :

```sh
DISPLAY=:0 XAUTHORITY=/home/oem/.Xauthority GNU_MDV_TEST_NATIVE_DROP=1 dbus-run-session -- bash tests/integration/run_v5_harness.sh
```

`v5_native_drop.py` crée une source GTK `text/uri-list`, puis XTest effectue
le glisser-déposer de deux chemins vers la fenêtre Tauri identifiée par son
PID X11. Aucun événement DOM de dépôt ni commande filesystem JavaScript.
Le premier fichier `.mkd` remplace le document actif ; la recette WebView
observe son titre puis continue l’erreur UTF-8 et 50 cycles. Les tests CLI
à chaud restent démontrés par la recette sans ce flag. Cette preuve concerne
le binaire debug natif de la VM, pas un drop physique humain ou un paquet
installé sur un autre OS.

### Compatibilité du lanceur AppImage

Le premier smoke AppImage a révélé que le wrapper amont reprend les arguments
fixes de `Exec` du fichier desktop : `gnu-mdv -- %F` transformait `--version`
en chemin littéral. Le template utilise maintenant `gnu-mdv %F`, sans préfixe
fixe. Les lanceurs de fichiers passent des chemins absolus ; la CLI accepte
toujours `--` explicite pour un nom relatif commençant par un tiret. Tous les
prépaquets sont régénérés après correction ; l’AppImage est vérifiée avec
`--help`, `--version` et un chemin espace/Unicode, en extraction sans FUSE dans
l’environnement de test. La première tentative échouée n’est pas une preuve
de fonctionnement du paquet corrigé.

Le wrapper AppRun change également le CWD vers `AppDir/usr`, dont dépend
la localisation relative des processus WebKit du paquet. Le premier correctif
qui changeait le CWD du processus a été rejeté par le smoke natif (processus
WebKit introuvable). Rust résout désormais les arguments contre `OWD`, puis
réexécute le binaire avec des chemins absolus lorsque nécessaire. Le CWD du
paquet reste intact ; l’instance unique reçoit ces chemins absolus. La seconde
passe est stable et ne relance pas à nouveau.
Référence officielle consultée avant correctif :
[variables du runtime AppImage](https://docs.appimage.org/packaging-guide/environment-variables.html).
La résolution des ressources Markdown reste basée sur le document ouvert.

Limite constatée : le runtime utilisé ne fournit pas `OWD` en mode
`--appimage-extract-and-run`, contrairement au mode FUSE. L’ouverture par chemin
relatif dans ce mode reste non qualifiée ; utiliser un chemin absolu, ou fournir
explicitement `OWD` avec le dossier d’appel. Aide et version passent en mode
extraction. Le support standard AppImage est recetté séparément en mode FUSE,
sans `strace` (le montage sous trace est refusé dans cette VM). Aucune absence
de réseau n’est déduite de ce smoke non tracé.

### Commande du smoke AppImage final

```sh
GSETTINGS_BACKEND=memory DISPLAY=:0 XAUTHORITY=/home/oem/.Xauthority dbus-run-session -- /usr/bin/python3 tests/integration/v5_appimage_smoke.py 'src-tauri/target/release/bundle/appimage/GNU-MD Viewer_0.3.0_amd64.AppImage'
```

L’AT-SPI est activé uniquement sur ce bus isolé avec backend GSettings en
mémoire ; aucune préférence d’accessibilité de l’hôte n’est enregistrée.
Le test observe des nœuds de rôle `heading` dans le binaire release normal,
sans commande de diagnostic. Deux dossiers distincts, noms avec espace/Unicode,
CLI relative à froid puis transfert à chaud. Les sources générées servent de
fixtures, aucun document utilisateur. Cette observation automatisée ne qualifie
pas l’expérience d’un lecteur d’écran humain. Les premiers échecs de launcher,
de CWD et d’initialisation du pont AT-SPI ont été conservés dans les logs locaux ;
seule la répétition finale réussie est utilisée comme preuve du paquet courant.

## Qualification G3 ultérieure

Les preuves et inventaires V5 ci-dessus sont historiques, rattachés au commit
`5664b44`. Les chemins d’artefacts locaux peuvent maintenant contenir des
reconstructions ultérieures. Le [rapport G3](G3_REPORT.md) et son inventaire
`G3_EVIDENCE.json` identifient cette recette installée d’octobre, les défauts
trouvés en recette installée (focus de recherche, valeur accessible du zoom,
texte SVG Mermaid), leurs corrections et les recettes encore non qualifiées.
La vérification V4/V5 du nombre de SVG ne prouvait pas la lisibilité de leurs
libellés ; cette limite est désormais couverte par une régression dédiée.

La [recette Ubuntu du 15 décembre](L25_REPORT.md) identifie les nouveaux
paquets et la correction du surlignage. Le harness V5 rejoué sous WebKitGTK
contrôle le maintien du curseur, les résultats dans le texte et dans le code,
et le retrait du marquage à la fermeture ou au rechargement du document.
