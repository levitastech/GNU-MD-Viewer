# G3 · Recette utilisateur sur Ubuntu

Le pack contient le DEB et l’AppImage internes 0.3.0 pour Ubuntu x86_64,
deux documents et un questionnaire guidé. Comptez environ 15 minutes.
Utilisez de préférence Ubuntu 24.04 LTS sur le bureau à qualifier.

1. Extrayez l’archive, ouvrez un terminal dans le dossier extrait et fermez
   toutes les fenêtres de GNU-MD Viewer.
2. Si vous acceptez de remplacer le DEB présent, installez le paquet du pack.

   ```sh
   sudo apt install ./GNU-MD-Viewer-0.3.0-amd64.deb
   ```

   Si APT indique que la même version est déjà installée, utilisez
   `sudo apt install --reinstall ./GNU-MD-Viewer-0.3.0-amd64.deb`.
3. Activez Orca dans **Paramètres → Accessibilité → Lecteur d’écran** et
   vérifiez que le son fonctionne. Si Orca manque, vous pouvez installer le
   paquet `orca` avec APT.
4. Lancez la recette et laissez le terminal ouvert.

   ```sh
   ./lancer.sh
   ```

5. Exécutez chaque action demandée. Revenez au terminal et saisissez
   `o` pour réussite, `e` pour échec ou `n` pour non effectué. Précisez par
   exemple « Orca prononce seulement k » ou « le glisser-déposer échoue ».
   Le pilote ne modifie aucune préférence système ni association.
6. Transmettez le fichier **`rapport-G3-….zip`** indiqué par le terminal.
   Le pack produit aussi un rapport après Ctrl+C. Utilisez les documents du
   pack et évitez les informations privées dans vos notes.

Si le double-clic ouvre un autre lecteur, vérifiez avec **Ouvrir avec →
GNU-MD Viewer** et signalez cet écart. Faites le glisser-déposer depuis le
gestionnaire de fichiers. Pour Orca, depuis « Lien de départ », `k` doit
annoncer « Autre destination » et son rôle de lien. Depuis ce lien, `h`
doit annoncer « Section de recette » et le niveau de titre. Utilisez le
mode navigation du document.
[Commandes de navigation structurale d’Orca](https://gnome.pages.gitlab.gnome.org/orca/help/features_reading_documents_structural_navigation.html).

Suivez les deux commandes AppImage affichées par le pilote, en fermant le
viewer entre elles. Sur Ubuntu, FUSE peut nécessiter `sudo apt install
libfuse2t64`. La purge du DEB reste facultative.
