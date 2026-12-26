# P4 · Préparation des mesures Linux

Le pilote [measure_linux_opening.py](../benchmarks/measure_linux_opening.py)
lance un binaire release sur deux copies identiques d’une fixture, avec des
noms distincts. En froid, chaque processus part avec un profil XDG neuf et
le cache disque système dans son état courant. En chaud, les deux chemins sont
transmis alternativement à la même instance. Le titre doit être présent dans
l’article du document attendu. Le pilote conserve les erreurs, les mesures
individuelles et le PSS de l’arbre de processus après cinq secondes de repos,
en relevant l’identifiant de démarrage de chaque processus.

Il mesure l’apparition d’un titre dans AT-SPI. La recette contractuelle
mesure le premier rendu utile affiché, le rendu principal complet, les pics
de PSS et la stabilité sur 50 cycles. Ces mesures et les budgets de référence
sont définis dans le [protocole L01](../benchmarks/README.md).

## Conditions exploratoires

Garuda x86_64, Intel Core i7-7700HQ, 16 241 976 Kio de mémoire visible,
noyau 7.3.5-zen1-1-zen, Xvfb 1280 × 900 et D-Bus privé. La fixture
`prose-100000.md` est issue du corpus L01, manifeste SHA-256
`0449b567cf7c224920ce9a477286814f312b7fbb502aaaab07818fa39389486d`.
Elle répète des blocs de prose, des titres et du code court. Le pilote a
vérifié l’intégrité des deux copies.

Une première série avec le binaire Ubuntu extrait du DEB, lancé avec les
bibliothèques système de Garuda, a réussi deux démarrages à froid. Le premier
processus de transfert a terminé sur SIGSEGV. La pile du processus secondaire
montre une interruption pendant `XOpenDisplay`, alors qu’un autre thread
se trouve dans `exit`. L’origine précise reste à déterminer. Cette
configuration exploratoire emploie le binaire extrait en dehors de sa
plateforme d’installation Ubuntu. Le premier essai sur l’AppImage Ubuntu
en FUSE a réussi deux démarrages à froid et deux transferts à chaud sur le
même hôte. Les journaux des deux essais sont conservés.

## Série de 20 ouvertures de prose 100 Ko par mode

AppImage Ubuntu en FUSE, SHA-256
`597f14eeb430b79db13c498dbc6ad3608cc69418511c56ecf8260bf803da7f06`.
WebKitGTK embarqué 2.52.6. La fixture compte 769 titres. Le cache disque
système reste dans son état courant. Aucun échantillon n’a été écarté.

| Mode | Réussites | p50 | p95 | Max | PSS après 5 s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Froid, processus et profil neufs | 20/20 | 5 097,927 ms | 5 851,442 ms | 5 922,289 ms | 499 116 Kio au premier lancement |
| Chaud, transfert à l’instance active | 20/20 | 1 954,312 ms | 2 139,048 ms | 2 143,965 ms | 485 535 Kio après le dernier transfert |

Les mesures brutes, les relevés par PID et le journal du viewer sont conservés
dans `target/p4-verification.IeeUeD/opening-appimage-20/`. Le fichier
`result.json` a pour SHA-256
`2f8aec14b47bbbfd981fe473d72d7b2c843a1efce32921ad6d2b8b336612ca89`.

Un contrôle exploratoire a remplacé les marques Markdown de 768 titres par
des espaces, en conservant le texte et les 100 000 octets. Les deux
démarrages à froid et les deux transferts à chaud passent, avec des médianes
respectives de 5 062,768 ms et 1 665,043 ms. Le PSS au repos relevé après
le dernier transfert est de 445 658 Kio. Cette comparaison motive un examen
du coût du sommaire et du rendu une fois la campagne de référence lancée.
Deux répétitions et un signal AT-SPI laissent la cause précise ouverte.

L24 reste ouvert. La campagne contractuelle exige le Ryzen 5 7530U démarré sous
Linux natif et les points de mesure du protocole L01.

Le [pack portable Ryzen](QUALIFICATION_PORTABLE.md) ajoute la comparaison
de pixels du titre visible, un repère de fin de document, les échantillons
de PSS, 50 cycles, les rechargements atomiques et le contrôle de la limite
de taille. Le temps mesuré est le temps jusqu’à l’observation externe.
Le rapport permet de décider quelles mesures internes ou de composition
complémentaires restent nécessaires sur le Ryzen.

L’essai court sous Xvfb sur Garuda a couvert le corpus de prose de 100 Ko,
les ouvertures à froid et à chaud, deux cycles et deux rechargements. Le
premier essai GFM de 1 Mo a dépassé le délai de recherche du repère. Le pilote
isole chaque classe et garde le rapport de la série précédente si un accès
au bus d’accessibilité se bloque. La reprise après dépassement du délai
a été vérifiée par un essai de la supervision.
