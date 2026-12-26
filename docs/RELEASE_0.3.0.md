# GNU-MD Viewer 0.3.0 · Notes de prépaquet

Version interne en qualification pour Linux x86_64. GNU-MD Viewer est
indépendant du projet GNU.

- Le lecteur ouvre les fichiers Markdown par dialogue, ligne de commande,
  glisser-déposer ou association système.
- La recherche accepte le texte rendu et les blocs de code. Le résultat
  courant est surligné en conservant la saisie active. Entrée et Maj+Entrée
  passent au résultat suivant ou précédent.
- Le lecteur affiche le sommaire, les tableaux défilants, le code coloré,
  les formules KaTeX et les diagrammes Mermaid pris en charge.
- Le zoom, la largeur du sommaire et les récents sont enregistrés localement.
  Le lecteur réagit aux sauvegardes externes et conserve la dernière lecture
  valide en cas d’erreur.

Consulter les instructions du [README technique](../README_FR.md) pour installer le DEB
sur Ubuntu 24.04 ou lancer l’AppImage avec FUSE. Le mode extraction prend un
chemin de document absolu. Les images distantes sont remplacées par leur
libellé et les liens externes demandent une action explicite.

Les preuves du DEB Ubuntu et de l’AppImage sont identifiées par empreinte.
L’AppImage a aussi été éprouvée sur Garuda. Le parcours Orca 46.1 sur Ubuntu
et la qualification Wayland complète restent ouverts. RPM, Windows et macOS
restent différés. [Matrice Linux et formats](L25_REPORT.md).

Pour contribuer aux recettes, utilisez les [packs G3 et L24](QUALIFICATION_PORTABLE.md)
et transmettez les rapports générés. La [licence du projet](../LICENSE) et
les [notices tierces](../THIRD_PARTY_NOTICES.md) sont incluses dans les paquets.
Le [suivi des notices de distribution](L26_REPORT.md) précise les contrôles
restants avant publication.
