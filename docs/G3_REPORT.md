# G3 — qualification installée en cours

Au 11 octobre 2026, base `5664b440e0909188945f12e1d5de3a39c6b1eaad`,
version `0.3.0` non publiée. **G3 reste ouverte** : les essais ci-dessous
complètent V5, sans remplacer une recette sur OS propre démarré normalement.
Le diff courant est identifié par `G3_DIFF.sha256` ; aucun commit, tag ni
publication n’est déduit de cette qualification.

## Environnement et portée

Hôte Linux Mint 22.3 x86_64/X11, WebKitGTK 2.52.6. Un
[Ubuntu Base 24.04.5 amd64 officiel](https://cdimage.ubuntu.com/ubuntu-base/releases/24.04/release/)
a été téléchargé et son SHA256 vérifié :
`e77b6f10c2590cef872b33ee9f635a0e3fd1f57fb074c0e52b5c7f56147a0c86`.

Le rootfs est neuf, sans Node, pnpm, Rust ou Cargo. Le paquet est réellement
traité par dpkg, avec GTK 3.24.41 et WebKitGTK 2.52.6 issus des dépôts Ubuntu.
L’audit dpkg est vide après préparation. Les outils de recette (Python/GI,
PCManFM, Openbox, Orca) sont installés séparément ; ils ne constituent pas des
dépendances du lecteur.

Limite : le noyau et Xephyr viennent de l’hôte. Le namespace disponible ne
mappe qu’un UID ; fakeroot/PRoot simulent les propriétaires pendant certaines
configurations de dépendances. Il ne s’agit donc pas d’une installation
privilégiée sur une VM indépendante, et aucune qualification de cette dernière
n’est revendiquée. Les échecs initiaux de configuration sont conservés localement.
Le script de préparation rassemble les étapes corrigées ; il a été contrôlé
syntaxiquement, mais une deuxième préparation complète depuis zéro n’a pas été
exécutée. Les dépôts apt évoluent : conserver leur inventaire avant comparaison.

Pendant la recette, le binaire installé est le release normal, sans harness,
IPC de diagnostic, injection DOM ni devtools. Le rootfs est monté en lecture
seule ; HOME, fixtures et preuves sont jetables. Namespace réseau séparé,
bus D-Bus propre, GSettings en mémoire et serveur Xephyr dédié, sans modifier
les associations ni les préférences de l’hôte. MIT-SHM est désactivé sur Xephyr,
car ses segments ne traversent pas l’isolation IPC ; le sandbox WebKit reste
actif. Cela démontre une utilisation sans accès réseau dans cette configuration,
pas une absence universelle de tentatives réseau.

## Résultats et corrections

- Le DEB V5 refuse sa configuration en l’absence de GTK/WebKit, conformément
  aux dépendances déclarées ; installation possible après ajout du runtime.
- Base MIME installée : les quatre extensions sont reconnues `text/markdown`.
  Le choix du lecteur par défaut est fait explicitement dans le HOME jetable.
- Huit ouvertures réelles par double-clic PCManFM/XTest réussies sur le DEB final :
  `.md`, `.markdown`, `.mdown`, `.mkd`, chacune à froid et à chaud, avec nom
  espace/Unicode et titres observés par AT-SPI. Le mode liste du gestionnaire
  est activé par son action d’accessibilité ; les fichiers sont ensuite ouverts
  par deux événements souris X11, et non par `xdg-open` ou une action simulée du
  lecteur.
- La saisie lente a révélé un défaut absent des tests DOM : sélectionner le
  premier résultat dans WebKit empêche les lettres suivantes d’entrer dans le
  champ. `revealMatch` restaure désormais le focus et le curseur du champ actif.
  Un test de régression couvre ce contrat. La recette native sur le DEB final
  corrigé observe `e → ec → eco → ecol → ecole`, le focus conservé et un seul
  résultat pour `ecole`, distinct de `école`.
- Le nom accessible du bouton de réinitialisation du zoom expose désormais le
  zoom courant, qui n’était pas disponible dans l’arbre AT-SPI.
- Les libellés Mermaid étaient supprimés par la sanitisation SVG : avec
  `KEEP_CONTENT=false`, DOMPurify 3.4.16 ne conserve pas implicitement les nœuds
  texte. L’autorisation explicite de `#text` restaure les labels sans autoriser
  de nouveaux éléments, attributs ou URLs. La régression vérifie aussi que le
  contenu de `foreignObject` et des liens interdits reste supprimé. Le DEB final
  expose réellement « Début » et « Fin » via AT-SPI. Les anciens comptages SVG
  V4/V5 ne prouvaient pas la lisibilité des libellés.
- **38 contrôles natifs réussis sur le DEB final** : associations et huit
  doubles-clics, aide/version, recherche continue, zoom 200 % en 640×480 puis
  remise à zéro, dépôt multiple réel et notice, sauvegarde atomique, erreur
  UTF-8 conservant le document précédent, coloration/math/labels Mermaid et
  fallback de diagramme invalide. Les documents contrôlés restent inchangés.
- Désinstallation finale réussie : exécutable, entrée desktop et XML MIME
  retirés ; 111 fichiers du profil utilisateur conservés à l’identique ; aucune
  association Markdown restante vers le lecteur, audit dpkg vide.
- 75 tests frontend (21 fichiers), Svelte/TypeScript, lint et format réussis.
  Compilation release normale et construction DEB/RPM/AppImage réussies.
  AppImage finale : cinq smokes natifs réussis (aide/version, FUSE froid/chaud
  depuis des CWD différents, extraction avec chemin absolu tracée sans IP observée).
  Les 41 tests Rust et Clippy de V5 sont des preuves héritées : aucun code Rust
  modifié et aucune nouvelle exécution de cette suite ici.

Les empreintes finales, résultats natifs et inventaire du runtime sont dans
[G3_EVIDENCE.json](G3_EVIDENCE.json), avec le diff exact
[G3_DIFF.sha256](G3_DIFF.sha256). Les logs locaux conservent les essais antérieurs
et leurs paquets intermédiaires ; ils ne sont pas assimilés au paquet final.
La règle `KEEP_CONTENT` a été vérifiée dans la
[documentation et le code officiel DOMPurify](https://github.com/cure53/DOMPurify).

La documentation de [Selection et du focus](https://developer.mozilla.org/en-US/docs/Web/API/Selection#selection_and_input_focus)
a été consultée avant correction ; ce comportement dépend du navigateur.
Les appels de recette suivent la [référence AT-SPI](https://gnome.pages.gitlab.gnome.org/at-spi2-core/libatspi/)
et les [commandes structurelles Orca](https://help.gnome.org/orca/commands_structural_navigation.html).
Version Orca installée : 46.1. La tentative sur le DEB intermédiaire a produit
« Screen reader on », mais aucune annonce de titre après `h` ; le contrôle a
échoué et la navigation des liens n’a donc pas été exécutée. La cause n’est pas
isolée. Cette tentative ne qualifie pas Orca, ni le paquet final ; aucune écoute
humaine n’a été réalisée. Une trace d’énoncés Orca ne vaut pas une écoute
humaine ni une validation de confort avec un lecteur d’écran.

## Rejouer

Sur un hôte X11 disposant de bubblewrap, Xephyr, tar, Python et libtalloc,
prévoir environ 1,2 Go libres pour la préparation. Aucun sudo ni installateur
hôte n’est invoqué :

```sh
python3 tests/integration/prepare_g3_rootfs.py 'src-tauri/target/release/bundle/deb/GNU-MD Viewer_0.3.0_amd64.deb'
DISPLAY=:0 XAUTHORITY=/chemin/autorisé python3 tests/integration/run_g3_rootfs.py /tmp/gnu-mdv-g3.XXXX --extended
```

Le premier script imprime le chemin jetable. La recette exige ce chemin et
crée un serveur X11 isolé. `--keyboard-only` permet de cibler la recherche/zoom ;
`--reader` ajoute la tentative de navigation Orca. Ne jamais lancer le pilote
natif directement sur le bureau utilisateur : il génère des entrées et choisit
les associations du profil de test. L’inventaire exact des paquets, commandes,
logs et essais échoués de cette exécution est dans
`/tmp/gnu-mdv-g3.eo95nc43/evidence/` ; seuls les résultats synthétiques durables
sont versionnés.

## Checklist de gate

| Exigence | État |
| --- | --- |
| L14–L18, contrats de rendu/enrichissement | Preuves Linux V4 conservées |
| CLI/drop/instance unique et 50 cycles | Preuves V5 conservées ; périmètre exact dans V5_REPORT |
| Associations installées des quatre extensions | Double-clic froid/chaud réussi sur le DEB final |
| Recherche au clavier dans le release installé | Défaut corrigé, régression native démontrée |
| Zoom et accessibilité du paquet final | Zoom natif réussi ; lecteur d’écran non qualifié |
| Install/uninstall sur OS propre indépendant | Restant ; rootfs avec propriétaires simulés seulement |
| Corpus MVP complet et parcours accessibilité installés | Recette complète restante ; les scénarios partiels ne la remplacent pas |
| Windows/macOS | Non qualifiés, différés SG05 |
| RPM natif | Non qualifié, cible RPM indisponible |
| AppImage extraction avec chemins relatifs sans OWD | Limite V5 maintenue |

P4 n’est pas lancé tant que la checklist G3 n’est pas satisfaite. Les preuves
V4/V5 restent historiques, rattachées à leurs commits/diffs ; leur somme ne
transforme pas les recettes restantes en réussites.

Décision utilisateur du 11 octobre 2026 : conserver G3 ouverte avec ces preuves,
sans VM propre disponible. Aucune dérogation à la checklist n’est appliquée.

## Corrections de confort ultérieures

Le dossier ci-dessus a été committé dans `70cd5dc`. Les corrections demandées
ensuite sur les tableaux, les styles des diagrammes et la largeur persistante
du sommaire sont décrites dans [READING_LAYOUT_REPORT](READING_LAYOUT_REPORT.md).
Les recettes installées et hashes G3 restent des preuves historiques de
`70cd5dc` ; elles ne qualifient pas ces changements ultérieurs. G3 reste ouverte.
