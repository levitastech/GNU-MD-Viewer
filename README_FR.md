# GNU-MD Viewer · Présentation technique

[README public en anglais](README.md) · [Historique en français](CHANGELOG_FR.md)

**Lecteur Markdown desktop, local et hors ligne.** Ouvrir un fichier et naviguer dans son contenu avec un rendu fidèle, une interface sobre et des limites de sécurité explicites. Linux est la cible initiale ; Windows et macOS restent des cibles de conception.

**[Télécharger l’alpha Linux x86_64](https://github.com/levitastech/GNU-MD-Viewer/releases/tag/v0.5.1%2Balpha)** ·
[Instructions d’installation](https://github.com/levitastech/GNU-MD-Viewer/releases/download/v0.5.1%2Balpha/INSTALLATION.md) ·
[Exemple Markdown](docs/demo/field-notes.md)

## Présentation en 32 secondes

https://github.com/user-attachments/assets/2e020831-a851-41ce-baa3-8cf1644ff345

[Télécharger le MP4 en français](docs/demo/presentation-fr.mp4)

> La préversion publique est `0.5.1+alpha`. P1/G1 est clos et
> P2/G2 (L05–L13) est qualifié sur la matrice Linux active.
> L'application ouvre par dialogue un
> document Markdown réel, le lit en UTF-8 borné et lecture seule, le rend puis le
> sanitise avant affichage. Images et liens locaux, sommaire, thèmes/zoom,
> tâches, notes et alertes sont implémentés. P3/V4 ajoute coloration, maths,
> diagrammes, rechargement et préférences/récents locaux. V5 implémente les
> entrées système, la recherche et les commandes ; la recette installée reste ouverte.
> Windows et macOS restent différés. Le tag stable `v0.5.1` est réservé à `main`.

## Cible MVP

- Ouvrir `.md`, `.markdown`, `.mdown` et `.mkd` par dialogue, glisser-déposer, argument CLI (`gnu-mdv`) ou association système.
- Afficher CommonMark et les extensions GFM utiles aux README : tables, tâches, liens, autolinks, code ; plus footnotes, alerts GitHub, Mermaid et KaTeX.
- Lire les images et documents liés avec résolution relative au document source, sans dépendance réseau ; proposer une table des matières, des ancres, la navigation, la coloration, thèmes, zoom et raccourcis.
- Recharger après une modification externe et retrouver les fichiers récents.

Le contenu Markdown est considéré non fiable : HTML brut désactivé par défaut, HTML produit sanitisé, permissions Tauri minimales, pas de chargement distant automatique. Détails dans [docs/SECURITY.md](docs/SECURITY.md).

## Essayer l’alpha sur Ubuntu

Téléchargez le DEB ou l’AppImage depuis la page de la préversion. Depuis le
répertoire qui contient le DEB, sur Ubuntu 24.04 x86_64, APT installe le paquet
et résout ses dépendances GTK et WebKitGTK.

```sh
sudo apt install ./gnu-md-viewer_0.5.1-alpha_amd64.deb
gnu-mdv -- '/chemin/Mon document.md'
```

`sudo apt purge gnu-md-viewer` retire le paquet. Les préférences et les récents
restent dans le profil utilisateur.

Sur un poste avec FUSE, lancez l’AppImage comme suit.

```sh
chmod +x GNU-MD-Viewer_0.5.1-alpha_amd64.AppImage
./GNU-MD-Viewer_0.5.1-alpha_amd64.AppImage -- '/chemin/Mon document.md'
```

En l’absence de FUSE, ajoutez `--appimage-extract-and-run` avant `--` et
fournissez un chemin absolu. Les résultats d’essai et les empreintes de
cette version figurent sur la [page de la préversion](https://github.com/levitastech/GNU-MD-Viewer/releases/tag/v0.5.1%2Balpha).

## Partager un retour

Indiquez la version du lecteur, le format du paquet, votre distribution et,
si pertinent, la session de bureau. Un court exemple Markdown partageable
aide à reproduire un problème de rendu.
[Signaler un problème](https://github.com/levitastech/GNU-MD-Viewer/issues/new/choose) ·
[Trouver une première contribution](https://github.com/levitastech/GNU-MD-Viewer/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22)

Si GNU-MD Viewer vous est utile, une étoile sur GitHub est bienvenue.

## Développer et contribuer

Lire [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) pour les prérequis et les commandes de build, [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) pour les frontières techniques, puis [guide de contribution technique](CONTRIBUTING_FR.md) pour proposer un changement. Les règles de travail se trouvent dans `.rules/`.

Le cadrage V0 est engagé : [matrice candidate du stack](docs/STACK_MATRIX.md),
[registre de provenance](docs/UPSTREAM_REUSE.md),
[critères d'acceptation](docs/ACCEPTANCE.md) et
[rapport L01](docs/L01_REPORT.md) avec son [corpus/protocole](benchmarks/README.md).
Le rapport [L03](docs/L03_BOOTSTRAP_REPORT.md) distingue les builds locaux des
jobs natifs encore non exécutés ; le rapport [L04](docs/L04_RISK_PROTOTYPES_REPORT.md)
consigne les prototypes de risque Linux ; le rapport [V2/L05–L09](docs/L05_L09_V2_REPORT.md)
et le [dossier P2/G2](docs/P2_G2_CLOSURE.md) détaillent le lecteur `0.2.0`.
Le HTML brut des README reste
du texte inerte ; images distantes et images SVG locales ne sont pas chargées
dans le profil MVP.

## Licence et nom

Le code du projet est prévu sous [licence MIT](LICENSE). « GNU » dans le nom du projet n'implique pas GPL ni appartenance au projet GNU. Le nom public doit être vérifié avant publication ; voir [ADR 0001](docs/adr/0001-licence-et-nom.md). Les dépendances et ressources tierces conservent leurs propres licences.

P3/V4 (L14–L18) est clos sur la matrice automatisée Linux pour `0.3.0` non publiée : [rapport V4](docs/V4_REPORT.md). V5/L19–L22 est implémentée et en qualification ; G3 reste ouverte. Voir [rapport V5](docs/V5_REPORT.md).

La [qualification G3 en cours](docs/G3_REPORT.md) regroupe les contrôles sur
le DEB installé en rootfs isolé et les essais utilisateur sur Linux Mint,
Ubuntu et Arch Linux. Le DEB et l’AppImage ont également été reconstruits et
testés dans des [VM Ubuntu 24.04.5](docs/L25_REPORT.md). La qualification
complète reste ouverte, notamment sur les annonces Orca. Les
[contrôles L23](docs/L23_REPORT.md) décrivent les mises à jour de sécurité.

Les [packs de recette portables](docs/QUALIFICATION_PORTABLE.md) permettent
d’exécuter le parcours G3 sur Ubuntu et les mesures L24 sur la machine de
référence, puis de transmettre un ZIP de rapport. Les
[notes de prépaquet 0.3.0](docs/RELEASE_0.3.0.md) décrivent le contenu et les limites.

Maths : `\(…\)` en ligne, `$$` ou `\[…\]` sur des lignes séparées ; dollars simples conservés. Mermaid : flowcharts et séquences, sans directives ni interactions ; autres familles en source. Voir [critères de lecture](docs/ACCEPTANCE.md).

## Entrées V5

`gnu-mdv --help`, `gnu-mdv --version`, `gnu-mdv -- "/chemin/Mon document é.md"`.
L’icône **Paramètres** regroupe le thème, le zoom, le sommaire et le mode de
lecture de plusieurs documents. En mode **Onglets**, **Ouvrir**, les récents,
le dépôt et Ctrl/Cmd+N ajoutent une lecture dans la fenêtre. Ctrl+Tab permet
de changer d’onglet. Ctrl/Cmd+W ferme l’onglet courant.

En mode **Fenêtres indépendantes**, Ctrl/Cmd+N ou l’icône **Nouvelle fenêtre…**
ouvre un autre processus. **Ouvrir**, les récents et le dépôt utilisent la
fenêtre courante. Les liens Markdown naviguent dans la lecture courante.
Chaque lancement de `gnu-mdv` crée une fenêtre indépendante. Si une commande
ou un dépôt fournit plusieurs chemins, le premier est traité et les autres
sont signalés.

La première fenêtre s’ouvre en **1350 × 950 pixels logiques**, dans la limite
de l’espace disponible. Les lancements suivants reprennent les dimensions
et l’état maximisé de la dernière fenêtre fermée.

Recherche Ctrl/Cmd+F ; Entrée/Maj+Entrée suivant/précédent ; Échap fermer ; F1 aide.
[État V5 et limites de qualification](docs/V5_REPORT.md).

L’icône intégrée au **sommaire** ou Ctrl/Cmd+T replie le panneau à gauche.
L’icône reste accessible sur son bord pour le rouvrir. Le lecteur mémorise
l’état du volet et rétablit sa largeur au dépliage.

Le sommaire latéral se redimensionne par sa bordure droite ; la largeur est
mémorisée localement. Une fois la bordure sélectionnée au clavier, les flèches
gauche/droite ajustent la largeur, Début/Fin atteignent les bornes ; un
double-clic rétablit la largeur par défaut. Dans une fenêtre étroite, le
sommaire passe au-dessus du document et retrouve sa largeur au retour en mode
latéral. Les tableaux larges disposent d’un défilement horizontal.
