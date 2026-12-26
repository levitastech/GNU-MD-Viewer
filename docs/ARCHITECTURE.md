# Architecture visée

Ce document définit les frontières logiques du code. L04 matérialise les
contrats dans `src/lib/contracts/`, l'automate dans `src/lib/state/`, les profils
de rendu dans `src/lib/rendering/` et l'adaptateur de ressource dans
`src/lib/platform/`. V2 ajoute le service document Rust, le dialogue natif à
jeton opaque, le moteur Markdown indépendant et la coque Svelte. Le service de
ressources complet relève de L10 et le watcher de L17.

## Flux de lecture

```mermaid
flowchart TD
  A["Fichier local non fiable"] --> B["Lecture contrôlée Rust"]
  B --> C["Parser markdown-it et plugins TS"]
  C --> D["HTML sanitisé DOMPurify"]
  D --> E["DOM Svelte"]
  E --> F["Mermaid et KaTeX contrôlés"]
```

Le moteur TypeScript est indépendant des composants Svelte ; seuls des types et interfaces explicites le relient à l'UI. Plugins GFM, footnotes, alerts, ancres et mathématiques sont isolés, testés par fixtures. La fidélité GitHub se mesure sur exemples ciblés ; les extensions non standard sont activées explicitement.

Le profil actuel applique NFC, minuscules, conservation des lettres/chiffres
Unicode, suppression de la ponctuation et regroupement des espaces/tirets/
underscores en tiret pour les titres. Les titres vides ou uniquement emoji
utilisent `section` ; les collisions reçoivent un suffixe unique. C'est un
sous-ensemble documenté, pas une reproduction exhaustive des slugs GitHub.
Les minuscules ne dépendent pas de la locale ; les sauts de ligne des titres
Setext deviennent des espaces. Les ancres percent-encodées sont décodées une
fois puis normalisées NFC, dans le document courant uniquement. Les cibles
exactes de notes et de titres priment sur les alias courts des titres : un
titre `mdv-note-1` ne détourne pas le renvoi de note homonyme. Les IDs du chrome
applicatif ne sont jamais des cibles.

La section active utilise un index de positions recalculé aux changements de
taille du document, de la zone de lecture ou du sommaire, au chargement d'une
image et au redimensionnement. Le défilement déclenche au plus un callback
par frame et une recherche binaire sans reparcourir ni mesurer tous les titres.
Le suivi ne modifie ni focus ni sélection ; listeners, observer et frame en
attente sont libérés au remplacement du document.

La lecture en petite fenêtre laisse le code déborder dans son propre bloc ;
les cellules de tableau se replient si leur texte le permet. Les paragraphes,
listes, titres et cellules emploient `unicode-bidi: plaintext` pour déterminer
leur sens de base à partir du contenu, sans forcer tout le document en RTL.
La coque fournit des variables claires/sombres pour code, liens et alertes,
ainsi que des couleurs/surfaces réservées aux maths et diagrammes futurs.
L15/L16 doivent encore vérifier le rendu réel de ces deux enrichisseurs.

Les titres et notes portent des attributs inertes distincts, jamais des `id`
libres. Le renderer footnote 4.0.0 conserve le parser amont mais adapte ses
règles de liens au routage local contrôlé ; todo-lists 0.1.8 conserve son
parser et produit des marqueurs accessibles en lecture seule. Aucun `input`
ni `href` n'est nécessaire pour ces interactions après sanitisation.
Ordre figé : markdown-it 15.0.3 (`html: false`, `breaks: false`,
`linkify: true`, `typographer: false`), puis todo-lists 0.1.8
(`enabled: false`), footnote 4.0.0 et github-alerts 1.0.1 (cinq marqueurs
standards), enfin les règles de rendu locales. Les adaptations ne copient pas
les parsers amont : tâches inertes, notes à cibles opaques et rôle `note` posé
sur les cinq alertes après sanitisation. Les faux marqueurs en code et les
citations ordinaires restent du texte.

## Contrats figés en L04

`DocumentSnapshot`, `RenderResult`, `HeadingEntry`, `ResourceRequest`,
`ResolvedResource`, `DocumentService`, `WatchService`, `PreferenceService`,
`RenderGeneration` et `AppError` sont définis sans import Svelte/Tauri. ESLint
rend cette frontière vérifiable. Les chemins natifs ne figurent pas dans les
snapshots ou requêtes frontend ; seuls des identifiants opaques traversent IPC.

```mermaid
stateDiagram-v2
  [*] --> Active
  Active --> Candidate: intention N
  Candidate --> Active: échec, candidat libéré
  Candidate --> Superseded: intention N+1
  Candidate --> Activated: lecture + rendu réussis
  Superseded --> Active: résultat ignoré et libéré
  Activated --> Active: génération avancée puis ancienne session révoquée
```

`OpenCoordinator` applique cette transition. Une annulation logique empêche un
résultat tardif d'être activé ; elle ne prétend pas interrompre un calcul
synchrone. Le scheduler démarre au plus deux enrichissements et conserve au plus
32 demandes en file, tandis que les précontrôles refusent les blocs hors budget.

## Frontières proposées

| Responsabilité | Placement suggéré | Contrat |
| --- | --- | --- |
| Parser, règles d'extension, résolution des références | `src/lib/markdown/` | Entrée texte + contexte du fichier ; sortie sanitisable, liens typés et diagnostics |
| Composants et navigation | `src/lib/components/` | Reçoit le modèle de rendu ; n'accède pas aux chemins système arbitraires |
| Orchestration et préférences | `src/lib/app/` | État UI, thèmes, zoom, récents, erreurs |
| Commandes, filesystem, CLI, watcher | `src-tauri/src/` | Ouvre seulement les fichiers demandés ; valide et borne les opérations |
| Capacités et configuration Tauri | `src-tauri/` | Permissions et CSP au strict nécessaire |

Le socle garde `src/` pour le frontend et `src-tauri/` pour le processus natif.
Le moteur `src/lib/markdown/engine.ts` reste indépendant de Svelte, du DOM et de
Tauri ; ESLint vérifie cette frontière.

## Autorisation d'ouverture V2

Le dialogue s'exécute dans Rust. Il ne retourne au frontend qu'un jeton aléatoire
à usage unique, conservé dans un registre borné ; aucun chemin natif n'entre dans
le snapshot ou le DOM. `open_document` consomme le jeton, revalide extension,
identité, type de fichier, taille et stabilité des métadonnées, puis décode
l'UTF-8 strict. Une sélection forgée, réutilisée ou remplacée est refusée.

Le moteur produit des titres déterministes, des déclarations de ressources et
des liens inertes `data-mdv-*`. DOMPurify retire les attributs URL avant le seul
point d'insertion Svelte. Un clic HTTP(S) exige confirmation puis une seconde
validation Rust avant ouverture dans le navigateur système ; une cible locale
reste inactive jusqu'à L10.

## Chemins, URLs et confiance

À l'ouverture, l'OS fournit un chemin ; Rust résout et valide les fichiers autorisés. Pour une référence relative, la base est le répertoire du **document qui contient la référence**. Un lien vers un autre `.md` change la base après ouverture. Traiter Unicode, espaces, chemins Windows, liens symboliques, traversées `..`, schémas interdits et ressources inexistantes. Définir séparément les règles pour chemins locaux, ancres et HTTP/HTTPS externes. L'application n'accorde pas la lecture illimitée du disque aux balises de contenu. La politique d'accès aux images hors du document doit être conçue et testée avant implémentation.

Le cadrage V0 définit la politique dans [ADR 0003](adr/0003-lecture-et-ressources.md)
et [SECURITY](SECURITY.md) : racine de session, extension native explicite,
handles opaques, raster local contrôlé et révocation. [ADR 0004](adr/0004-contrats-sessions-et-prototypes-l04.md)
retient un protocole à jetons : contrôle du handle effectivement ouvert sous
Linux, cache borné et suppression de tous les jetons à la révocation. Les
équivalents Windows/macOS restent à implémenter et qualifier, sans fallback
permissif.

Le HTML brut issu de la source reste désactivé ; tout HTML produit passe par la sanitisation avant insertion dans le DOM. Les plugins qui génèrent des URLs ou du HTML passent par le même contrôle. Mermaid et KaTeX sont chargés à la demande ; traiter leurs entrées et sorties comme non fiables, interdire toute exécution script et vérifier les contraintes CSP. Détails : `docs/SECURITY.md`.

## Événements et performance

Une ouverture par dialogue, CLI, association ou glisser-déposer converge vers un même flux d'ouverture validé. Le watcher surveille uniquement le fichier courant, ferme l'ancien watcher, absorbe les événements rapprochés et préserve lecture, position et erreurs si le fichier disparaît. Les fichiers récents enregistrent des chemins locaux explicitement ouverts ; les préférences sont locales.

Mesurer latence premier affichage, consommation mémoire et navigation sur documents volumineux. Charger Mermaid, KaTeX et langages de highlight.js selon présence ; ne pas recalculer l'intégralité du DOM au moindre changement d'UI. Documenter le banc d'essai avant toute optimisation.

## Portabilité

Isoler les différences Linux/Windows/macOS dans l'intégration système : chemins, associations, WebView, installateurs, dialogues et comportement des liens. Construire les installateurs sur les plateformes natives appropriées ; valider l'ouverture CLI et par association sur chaque OS avant la release.

## État P3/V4

Le parser produit des blocs d'enrichissement avec occurrence/source séparées
du HTML : Mermaid, maths et code. Le composant document possède son signal
d'annulation ; `enrich-document.ts` vérifie ce signal après imports/rendus et
avant insertion. Profils SafeHtml distincts pour document, spans de coloration,
HTML/MathML KaTeX et SVG Mermaid. Les imports lourds et polices sont locaux.
Le cache de coloration appartient à un passage et est libéré en finally.

`watch-document.ts` possède une seule boucle de polling par session ; Rust
observe les métadonnées et coalesce deux états stables. La relecture retrouve
le chemin depuis la session native, jamais depuis un chemin DOM, et passe par
une nouvelle sélection opaque confinée. `config.rs` détient les réglages et
chemins récents, expose seulement labels/IDs opaques et réautorise un récent au
clic. Aucun contenu ni racine élargie n'est conservé dans les préférences.
Détails, limites et preuves : [V4_REPORT](V4_REPORT.md). L21 conserve la recette
d'intégration complète ; ces modules ne clôturent pas G3.

## Entrées et recherche V5

Les arguments CLI, dépôts natifs et événements macOS arrivent côté Rust dans
`EntryQueue`. Une seule intention en attente est conservée : la plus récente,
avec le nombre total de chemins supplémentaires/supplantés à signaler. Dans
une invocation, seul le premier chemin est traité (SG07). La WebView réclame
une intention toutes les 200 ms ; la commande ne reçoit aucun chemin. Rust
réautorise ce premier chemin avec `DocumentRegistry` et renvoie une sélection
opaque à usage unique, consommée par le pipeline d’ouverture commun. Une
nouvelle intention annule les réponses des précédentes ; l’échec conserve le
rendu actif. Le démarrage transmet les chemins absolus calculés par le
précontrôle CLI à la file du nouveau processus. L’AppImage utilise le
répertoire d’invocation fourni par AppRun pour résoudre les arguments relatifs.

La recherche utilise les nœuds texte du document sanitisé, groupés par bloc,
et des `Range` DOM, sans insertion HTML. Les sources internes Mermaid/KaTeX et leurs
sorties rendues, les attributs et le texte caché sont exclus ; le code coloré reste
interrogeable à travers ses spans. NFD et minuscules, sigma grec normalisé,
accents conservés ; aucune expression régulière fournie par l’utilisateur.
Toutes les occurrences non chevauchantes sont comptées ; au plus 5 000 plages
sont gardées pour la navigation, avec indication visible. Les plages sont
recalculées après mutation/enrichissement ; un remplacement de document
réinitialise la requête. Le résultat courant est surligné par l’API CSS Custom
Highlight lorsqu’elle est disponible, avec sélection native en repli. Le
surlignage est retiré dès que la recherche perd son résultat ou se ferme.
Le DOM reste copiable et le champ conserve son curseur. Les compteurs de cycle
de vie sont activés par le
flag de build du harness V5 uniquement ; aucun endpoint de diagnostic public.

Les sources de fallback et diagnostics d’enrichissement réellement affichés
restent recherchables ; seules les sources internes et sorties SVG/MathML/KaTeX
rendues sont exclues.

## Lecture dans les fenêtres et les onglets

Chaque invocation du binaire démarre un lecteur indépendant. La commande
**Nouvelle fenêtre…** ouvre un dialogue natif, puis transmet le chemin choisi au
binaire courant, ou au lanceur AppImage pour lui laisser gérer son montage.
La commande ne reçoit aucun chemin de la WebView. Le processus lancé
réautorise le fichier par le pipeline natif habituel. Deux fenêtres peuvent
lire le même fichier. Chaque processus possède ses sessions, son rendu, sa
surveillance et ses ressources. En mode **Fenêtres indépendantes**, **Ouvrir**,
les récents et le dépôt utilisent la fenêtre courante.

En mode **Onglets**, ces trois entrées et **Nouvel onglet…** ouvrent un onglet
dans la fenêtre. Un échec ou une annulation conserve les onglets ouverts.
Les liens locaux et les rechargements utilisent la session de l’onglet actif,
avec ses autorisations natives. Chaque onglet conserve son contrôleur, son
rendu sanitisé, sa recherche et sa position. Seul l’onglet visible monte
l’article et surveille le fichier. La surveillance reprend à l’activation.
Fermer un onglet libère sa session native et ses ressources. Un changement
de mode s’applique aux prochaines ouvertures et les onglets déjà ouverts
restent accessibles.

Le mode d’ouverture, les autres préférences, les récents et la taille de fenêtre
partagent le JSON v1. Un profil antérieur utilise le mode fenêtres
indépendantes. Un
verrou de fichier stable sérialise la relecture, la mise à jour et le
remplacement atomique du profil. Une commande de préférence modifie uniquement
le champ concerné. Les récents sont relus à l’ouverture du volet et au retour
du focus. La géométrie native lit la dernière taille normale et l’état
maximisé à la création, puis les enregistre à la fermeture. Le premier
lancement utilise 1350 × 950 pixels
logiques, bornés par l’espace de travail.

Les résultats P4 de transfert à chaud correspondent aux artefacts antérieurs
à cette évolution. Une seconde invocation du binaire courant mesure le
démarrage d’un processus. Les recettes d’association et de distribution
restent liées à l’artefact exact.
