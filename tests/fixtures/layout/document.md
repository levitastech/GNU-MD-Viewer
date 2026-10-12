# Confort de lecture — tableaux et diagrammes

## Tableau à colonnes larges

| Plan | Vagues | Lots | Résultat vérifiable | Gate de sortie | Fichiers à étudier | Décision proposée | Lot cible |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 — Cadrage et fondations | V0–V1 | L00–L04 | Décisions, contrats, socle compilable et prototypes de faisabilité | G1 | `src/core/markdown.ts` | Réimplémenter un moteur minimal indépendant ; reprendre les choix utiles après tests | L06 |

## Deux sous-graphes utiles

```mermaid
flowchart TD
  C["L04 : contrats"] --> S["L05 : fichiers"]
  C --> M["L06 : moteur"]
  C --> P["L07 : politiques"]
  C --> U["L08 : interface"]
  S --> I["L09 : intégration native"]
  M --> I
  P --> I
  U --> I
  I --> R["L10 : ressources locales"]
  I --> N["L11–L13 : navigation et rendu"]
  R --> G["G2 : lecteur utilisable"]
  N --> G
```

## Séquence avec libellés

```mermaid
sequenceDiagram
  participant A as Lecteur
  participant B as Document
  A->>B: Ouvrir le document
  B-->>A: Rendu hors ligne
```
