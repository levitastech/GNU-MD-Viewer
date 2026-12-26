# L24 · Campagne Linux sur le Ryzen 5 7530U

Le pack contient une AppImage interne 0.3.0 x86_64, le générateur de
fixtures et un pilote qui produit un ZIP. La machine de référence est le
Ryzen 5 7530U avec 16 Go, SSD et Radeon intégrée, démarré directement sous
Linux. Sur Ubuntu 24.04, choisissez **Ubuntu sur Xorg** à la connexion.
Le pilote compare les pixels d’un repère visible sous X11.

1. Branchez l’alimentation et fermez les applications lourdes. Gardez le bureau
   déverrouillé et la fenêtre du viewer visible. Le pack ouvre ses propres
   documents d’essai dans un profil jetable.
2. Si des prérequis manquent, installez-les depuis Ubuntu.

   ```sh
   sudo apt install python3 python3-gi gir1.2-gtk-3.0 gir1.2-atspi-2.0 \
     dbus-daemon libglib2.0-bin libfuse2t64 pciutils mesa-utils
   ```
3. Extrayez l’archive, ouvrez un terminal dans le dossier extrait et
   lancez une vérification courte.

   ```sh
   ./lancer.sh --rapide
   ```
4. Si le rapport rapide contient une mesure à froid et une à chaud, lancez
   la série complète.

   ```sh
   ./lancer.sh
   ```

   Prévoyez au moins 20 minutes. La durée dépend de la machine. La série
   comprend 20 répétitions par mode et par classe, 50 cycles
   d’ouverture/fermeture avec repos et 20 rechargements atomiques.
   Pour reprendre une classe en particulier, ajoutez par exemple
   `--cas gfm-1000000`. Le rapport indique les classes réellement exécutées.
5. Transmettez le **`rapport-L24-….zip`** de la série complète. En cas d’erreur
   ou d’interruption, transmettez le ZIP partiel et indiquez ce qui s’est
   passé. Précisez si l’ordinateur était branché et si une autre fenêtre
   a recouvert le viewer pendant la mesure.

Le pilote consigne les empreintes, l’environnement, la présence des
titres de début et de fin, le repère visible, les rechargements et le PSS
de l’arbre de processus. Les pixels sont comparés en mémoire, sans capture
d’écran dans le rapport. La méthode donne une borne externe d’observation
du rendu. Selon les données, la composition du frame ou les coûts internes
d’enrichissement pourront nécessiter une mesure complémentaire.
