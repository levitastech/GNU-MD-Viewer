# Recettes portables GNU-MD Viewer 0.3.0

Les deux archives contiennent l’application, les pilotes, les instructions et
un manifeste de vérification. Elles génèrent des ZIP de résultats dans le
répertoire où le terminal a lancé la recette. Les ZIP contiennent les
empreintes, les observations et l’environnement utiles à la qualification.

| Archive | Ordinateur et session | À renvoyer |
| --- | --- | --- |
| `GNU-MD-Viewer-G3-Ubuntu.tar.gz` | Ubuntu 24.04 x86_64 avec bureau, Orca et audio. Le rapport relève X11 ou Wayland. | `rapport-G3-*.zip` |
| `GNU-MD-Viewer-L24-Ryzen.tar.gz` | Ryzen 5 7530U, 16 Go, SSD et Radeon, Linux natif sous X11, de préférence Ubuntu 24.04. | `rapport-L24-*.zip` de la série complète, ou le rapport partiel si la série échoue |

## Ubuntu · G3 et L25

Dans le dossier extrait, installez le DEB du pack si vous acceptez de
remplacer celui déjà présent. Si la même version est installée, utilisez
`sudo apt install --reinstall ./GNU-MD-Viewer-0.3.0-amd64.deb`.
Activez Orca et vérifiez le son, puis lancez `./lancer.sh`. Indiquez les
annonces réellement entendues pour `Tab`, `k` et `h`. Le guide embarqué
détaille les documents, le double-clic, le glisser-déposer, les commandes,
le rendu et les deux modes de lancement de l’AppImage. La purge du DEB est
facultative.

Pour compléter L25, effectuez ces mêmes gestes sous **Wayland** sur Ubuntu,
si cette session est disponible. Le rapport sépare plateforme et mode de
lancement. La recette X11 déjà enregistrée couvre l’installation, le
remplacement du DEB, les associations, le dépôt, le rendu hors ligne et la purge.
Sous Wayland, le rendu a déjà été vérifié avec l’AppImage dans KWin virtuel.
Le double-clic, le glisser-déposer quotidien et le parcours Orca sur un
bureau Wayland réel restent à observer. [Matrice et empreintes L25](L25_REPORT.md).

## Ryzen · L24

Démarrez Linux sur le Ryzen, ouvrez une session X11, branchez l’alimentation
et gardez la fenêtre visible. Dans le dossier extrait, lancez
`./lancer.sh --rapide`, puis `./lancer.sh` pour la série complète.
Le guide embarqué donne les paquets système à installer si nécessaire.
Le pilote relève les temps individuels, les repères AT-SPI et visibles, le
PSS de l’arbre des processus, les cycles et les rechargements. La recette
prend au moins 20 minutes. Transmettez le ZIP partiel en cas d’interruption.
[Protocole et profil de référence](../benchmarks/README.md).

## Régénérer les archives

```sh
python3 -B tests/qualification/build_packs.py \
  --deb '/chemin/du/deb-interne.deb' \
  --appimage '/chemin/de/l-appimage-interne.AppImage' \
  --output target/packs-qualification
```

Le dossier de sortie doit être neuf. Le générateur vérifie les empreintes des
deux paquets identifiés dans les rapports L25/L26. Après extraction,
`./lancer.sh --verifier` contrôle le manifeste et produit un rapport
d’intégrité. Conservez `SHA256SUMS` avec les archives.
