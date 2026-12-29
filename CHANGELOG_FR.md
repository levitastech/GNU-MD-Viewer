# Historique des changements

Format inspiré de Keep a Changelog ; versions selon Semantic Versioning. Les changements visibles sont consignés à la main, sans déduire mécaniquement les versions des commits.

## [Unreleased]

## [0.5.1+alpha] - 2026-12-29 — préversion Linux

L’application affiche `0.5.1+alpha`. Le tag `v0.5.1` est réservé à la version
stable. Le [guide de compilation Linux](docs/BUILD_LINUX_PREVIEW.md) détaille
les versions des paquets et la procédure de publication.

### Added

- Paramètre persistant pour choisir entre les onglets dans la fenêtre et les
  fenêtres indépendantes. Chaque onglet conserve sa recherche, sa position et
  sa session de lecture. Les onglets se parcourent au clavier et se ferment
  individuellement.
- Panneau **Paramètres** accessible par l’icône d’engrenage, avec le mode
  d’ouverture, le thème, le zoom et les réglages du sommaire.

### Changed

- Les actions de la barre d’outils et de la recherche utilisent des icônes
  accompagnées d’un nom accessible et d’une infobulle.
- La commande de repli du sommaire est intégrée au volet. Une petite icône
  reste sur son bord gauche pour le rouvrir.

## [0.5.0-unreleased]

### Added

- **Nouvelle fenêtre…** (Ctrl/Cmd+N) ouvre un document dans un processus
  indépendant, avec sa propre session de lecture.
- Taille initiale de 1350 × 950 pixels logiques, adaptée à l’écran. Les
  ouvertures suivantes restaurent les dimensions et l’état maximisé de la
  dernière fenêtre fermée.
- Sommaire repliable vers la gauche via le bouton **Sommaire** ou Ctrl/Cmd+T.
  Le repli libère la colonne de lecture. Son état et sa largeur sont mémorisés.

### Changed

- Un lancement de `gnu-mdv` démarre une fenêtre indépendante. La commande
  **Ouvrir**, les liens locaux et le dépôt ouvrent le document dans la fenêtre
  courante.
- Les fenêtres partagent les réglages et les documents récents. Leurs
  écritures concurrentes préservent les mises à jour des autres processus.

## [0.4.0-unreleased]

### Added

- Packs de qualification portables pour Ubuntu (G3/L25) et le Ryzen de référence
  (L24), avec scénarios, empreintes des artefacts et export des rapports en ZIP.
- Pilote de mesure Linux des temps d’ouverture et de la mémoire, avec une
  campagne exploratoire sous Xvfb.

### Changed

- Préparation de la qualification des DEB et AppImage sur Ubuntu 24.04.5,
  avec recettes d’installation, de rendu hors ligne, de retrait et d’accessibilité.
- Les notices et textes de licence communs sont embarqués dans l’AppImage Ubuntu.
  Les rapports identifient par empreinte les prépaquets de recette numérotés 0.3.0.

### Fixed

- Le surlignage du résultat courant sous WebKit conserve le focus et le curseur
  dans le champ de recherche. Les recettes vérifient son retrait à la fermeture
  de la recherche et au rechargement du document.

### Security

- Mise à jour de markdown-it, DOMPurify, Mermaid et des dépendances Rust de
  lecture et de validation. Les résultats des audits sont consignés en L23.

## [0.3.0] - 2026-10-07 — en implémentation, non publiée

### Added

- Largeur du sommaire réglable par glissement de sa bordure droite, mémorisée
  entre les lancements ; réglage au clavier et réinitialisation par double-clic.

- Entrées CLI (`--help`, `--version`, `--`), transfert à l’instance active,
  dépôt natif et métadonnées d’association des quatre extensions Markdown.
- Recherche littérale dans le texte rendu et le code : casse ignorée, accents
  conservés, compteur, suivant/précédent et sélection sans réécriture HTML.
- Commandes Ctrl/Cmd, aide des raccourcis, focus de recherche et respect de la
  réduction de mouvement ; prépaquets Linux internes DEB/RPM/AppImage configurés.

- Préférences locales persistantes (thème, zoom, sommaire) et vingt documents
  récents au plus, réouverture contrôlée, retrait individuel et effacement.
- Rechargement automatique après modification externe ou remplacement atomique,
  maintien de position et dernier rendu conservé en cas d’erreur ; commande Recharger.
- Coloration différée pour JavaScript, TypeScript, JSON, HTML/XML, CSS, Bash,
  Python et Rust ; texte copiable intact, fallback et cache bornés.
- Formules KaTeX différées avec polices embarquées, erreurs locales et macros
  isolées ; délimiteurs explicites sans interpréter les montants en dollars.
- Ouverture P3/V4 : diagrammes Mermaid différés, file bornée, sources et
  erreurs locales conservées ; flowcharts et séquences, sans interactions.

### Fixed

- Tableaux larges défilables horizontalement, sans colonnes comprimées lettre
  par lettre ; diagrammes Mermaid avec liaisons sans aplats noirs, libellés
  centrés dans leurs cadres et dimensions des flèches conservées.

- Saisie continue dans la recherche sous WebKit : focus et curseur conservés
  après sélection d’un résultat ; zoom courant annoncé par son contrôle accessible.
- Libellés texte des diagrammes Mermaid conservés par la sanitisation SVG,
  avec suppression maintenue des conteneurs et contenus actifs interdits.
- Saisie IME préservée dans le champ de recherche, sans interception de la
  touche Entrée pendant une composition.
- Lanceur AppImage compatible avec les options CLI et chemins relatifs depuis
  le répertoire d’invocation en mode FUSE, y compris lors du transfert à
  l’instance active ; mode extraction par chemin absolu (limite documentée).
- Une fermeture lente ne remplace plus le document ouvert entre-temps ; les
  lectures annulées sont libérées avant parsing et les travaux Mermaid en file
  reçoivent le signal d’annulation de leur session.

## [0.2.0] - 2026-10-04 — lecteur P2, non publiée

### Added

- Chemins locaux URI décodés une seule fois, fragments entre documents et
  sélection native d'un dossier parent/projet autorisé pour la session.
- Choix clair/sombre/système réactif, zoom de lecture 80–200 % par pas de
  10 points et remise à 100 %, sans reparsing du document.
- Ancres documentaires avec focus clavier, section active du sommaire et
  panneau masquable, sans navigation de la WebView.
- Tâches en lecture seule avec nom accessible, notes avec renvois locaux
  conservés après sanitisation et alertes GitHub dans le profil Markdown.
- Les cinq alertes GitHub ont un repère de lecture et des bordures distinctes ;
  les tâches imbriquées et les notes répétées restent navigables ensemble.
- Première tranche P2/V2 : dialogue natif, lecture seule UTF-8 bornée, moteur
  Markdown autonome, rendu sanitisé et interface de lecture avec conservation
  du dernier document valide en cas d'échec.
- Tables, barré, autolinks, titres Unicode déterministes, code échappé et
  placeholders d'images distantes dans le profil Markdown initial.

### Changed

- Dialogue document détenu par Rust avec sélection opaque à usage unique ; les
  chemins natifs ne traversent pas le DOM. Liens HTTP(S) confirmés puis
  revalidés côté Rust avant ouverture dans le navigateur système.

### Fixed

- Section active du sommaire correcte après défilement rapide ou entre deux
  titres éloignés, sans déplacer le focus ni perdre la sélection de texte.
- Ancres Unicode décomposées et titres Setext multilignes ; les renvois de
  notes ne sont plus détournés par un titre homonyme.
- Lecture des paragraphes arabes et mixtes dans leur sens naturel en fenêtre
  étroite, sans changer la direction du code ni de l'interface.

### Security

- Extension de racine bornée à un ancêtre choisi par dialogue natif, jamais
  une racine disque/home ; nouvelle session et nouveaux jetons d'images même
  lorsque le contenu Markdown est identique. Encodages invalides, queries,
  séparateurs Windows et chemins absolus restent refusés.
- Navigation Markdown relative : racine initiale conservée après changement
  de document, contrôle du handle ouvert sur Linux et révocation des
  sélections liées à une session fermée. Les erreurs relatives conservent le
  document affiché et signalent leur cause.
- Refus des fichiers trop grands, non UTF-8, spéciaux, remplacés ou à suffixe
  trompeur ; HTML brut, protocoles dangereux et chargements distants restent
  inertes avant insertion.

Cette section conserve l’étape `0.2.0` du lecteur P2, sans tag,
installateur, publication ni promesse de support de plateforme. P2/G2 est clos
sur la matrice Linux après V3 ; les changements non encore rattachés à une version restent sous
`[Unreleased]`.

## [0.1.0] - 2026-10-04 — socle P1, non publiée

### Added

- Pack initial de documentation, de gouvernance GitHub et de règles de contribution.
- Cadrage V0 : matrice de stack, audit de provenance, politiques de sécurité,
  ADR de lecture locale et rapports de clôture L00/L01.
- Corpus Markdown déterministe, fixtures hostiles et protocole de performances
  avec critères d'acceptation explicites.
- Socle Tauri 2 / Svelte 5 compilable, fenêtre minimale, lockfiles exacts,
  contrôles TypeScript/Rust et compilation release Linux sans installateur.
- Binaire technique `gnu-mdv`, identifiant provisoire `com.levitastech.gnu-mdv`,
  configuration Tauri minimale et sans installateur automatique.
- Interface minimale Svelte affichant l'identité et la version de travail, avec
  icônes originales générées localement depuis le SVG du projet.
- Outillage local figé : pnpm, Vite, TypeScript strict, ESLint, Prettier,
  Vitest, rustfmt, Clippy et tests de contrats de version.
- Rapport de bootstrap L03, notices des dépendances résolues et suivi des avis
  transitifs GLib/GTK issus de l'audit Rust.
- Contrats d'ouverture, de rendu et de ressource ; prototypes de sanitisation,
  de bornes d'enrichissement et de service de ressources Linux documentés en L04.

### Changed

- Remplacement de la notice MIT abrégée par le texte intégral, attribution
  existante conservée dans l'attente de la validation du titulaire.
- Source de version unifiée dans `package.json`, contrôlée contre les manifestes
  Tauri et Rust.
- CSP étendue uniquement au protocole d'images locales à jetons ; commandes IPC
  de ressources limitées à la fenêtre principale et revalidées côté Rust.

### Security

- CSP release restrictive, sans CDN, contenu distant ni privilège Tauri exposé
  au contenu Markdown.
- Prototype Linux de ressources locales : cache borné, jetons 256 bits
  révocables sans chemin dans le DOM, contrôle du handle, de la racine et de la
  session.

Cette section conserve l'historique du socle P1 `0.1.0`. Cette version n'a pas
été taguée, empaquetée ni publiée.
