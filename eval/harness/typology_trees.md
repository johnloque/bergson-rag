# Arbres de questions des dix questions de S9, déroulés sur le papier

Typologie et règles : `brain/wiki/generation/dec-query-typology-graph.md`. Rien n'a été exécuté. Les sous-questions
restent neutres : elles ne contiennent pas de réponse, et les axes attendus de `eval/s9/questions_draft.md` n'ont pas
été lus pour les écrire.

## Règles de déroulement

- Chaque nœud porte son type entre crochets. Types : [1] repérer, [2] définir, [3] qualifier, [4] suivre à travers les
  œuvres, [5] relier, [6] image, [7] problème ou argument, [8] autre auteur, [9] transposer.
- Le graphe dit quels types un nœud peut ouvrir, pas qu'il doit tous les ouvrir : l'agent n'ouvre un enfant que si la
  sous-question le demande, avec un contenu propre à la question.
- Une notion déjà définie ailleurs dans l'arbre n'est pas redéfinie.
- Un type déjà présent sur le chemin depuis la racine n'est pas redéroulé : le nœud devient une feuille.
- Profondeur au plus 3 sous la racine.
- Chaque arbre finit par une contre-épreuve : chercher ce qui contredit ou nuance.

## Budget proposé (appels d'outils par nœud, à juger)

| Type | Appels | Lesquels |
|---|---|---|
| [1] repérer | 1 | `search` |
| [2] définir | 2 | `lookup_terms`, `search` |
| [3] qualifier | 2 | champ lexical depuis un concept, `search` |
| [4] suivre à travers les œuvres | 0 | ses enfants, un par œuvre, portent les appels |
| [5] relier | 2 | co-occurrence, `search` |
| [6] image | 2 | champ lexical depuis une image, `search` |
| [7] problème ou argument | 1 | `search`, puis extraction sur les passages lus (non comptée) |
| [8] autre auteur | 1 | `search` avec les noms |
| [9] transposer | 1 | `lookup_terms` |
| contre-épreuve | 1 | `search` |

`read_span` n'est pas compté. Une réserve de 25 % couvre les réorientations de l'arbre. Pour comparaison : `dissect`
v3 fait 5 recherches, et les pages de S9 avaient droit à 5 recherches plus 10 appels de liens, soit 15 appels.

## C01. Le virtuel est-il chez Bergson autre chose que le possible, et cette distinction tient-elle de « Matière et mémoire » à « La Pensée et le mouvant » ?

Types : [5] et [4].

- [5] Le virtuel et le possible sont-ils deux notions distinctes ? (2)
  - [2] Qu'est-ce que le virtuel ? (2)
  - [2] Qu'est-ce que le possible ? (2)
  - [4] La distinction tient-elle de *Matière et mémoire* à *La Pensée et le mouvant* ? (0)
    - [2] Virtuel et possible dans *Matière et mémoire* (2)
    - [2] Virtuel et possible dans *L'Évolution créatrice* (2)
    - [2] Virtuel et possible dans *La Pensée et le mouvant* (2)
- Contre-épreuve : des passages où les deux mots semblent interchangeables ? (1)

Budget : 13 appels, 16 avec la réserve.

## C02. Les faux problèmes que Bergson dénonce (la liberté, le néant, le désordre, le possible) naissent-ils tous de la même confusion ?

Type : [7].

- [7] D'où naissent les faux problèmes ? (1)
  - [2] Qu'est-ce qu'un faux problème pour Bergson ? (2)
  - [5] Liberté : de quelle confusion naît le problème ? (2)
    - [2] Définir la liberté (2)
  - [5] Néant : de quelle confusion naît le problème ? (2)
    - [2] Définir le néant (2)
  - [5] Désordre : de quelle confusion naît le problème ? (2)
    - [2] Définir le désordre (2)
  - [5] Possible : de quelle confusion naît le problème ? (2)
    - [2] Définir le possible (2)
  - [5] Les quatre confusions n'en font-elles qu'une ? (2)
- Contre-épreuve : un faux problème qui ne relèverait pas de la même confusion ? (1)

Budget : 22 appels, 28 avec la réserve. C'est le plus gros arbre : voir la question 2 en fin de fichier.

## C03. Comment Bergson peut-il tenir le langage pour infidèle à la durée et confier pourtant aux images la tâche de la faire saisir ?

Type : [7].

- [7] Comment concilier l'infidélité du langage et le recours aux images ? (1)
  - [5] En quoi le langage est-il infidèle à la durée ? (2)
    - [2] Que désigne ici le langage : mot, concept, symbole ? (2)
    - [2] Définir la durée (2)
  - [6] Quelles images Bergson donne-t-il de la durée, et où ? (2)
    - [3] Que font saisir ces images que les mots ne disent pas ? (2), feuille : [6] est déjà sur le chemin, et la
      durée est définie dans la branche voisine
  - [2] Qu'est-ce qu'une image pour Bergson, par différence avec le concept ? (2)
- Contre-épreuve : des passages où l'image est dite insuffisante elle aussi ? (1)

Budget : 14 appels, 18 avec la réserve.

## C04. La vie dure-t-elle au même sens que la conscience, ou la durée change-t-elle de sens entre l'« Essai » et « L'Évolution créatrice » ?

Types : [4] et [5].

- [4] Le sens de « durée » change-t-il de l'*Essai* à *L'Évolution créatrice* ? (0)
  - [2] La durée dans l'*Essai* (2)
  - [2] La durée dans *Matière et mémoire* (2)
  - [2] La durée dans *L'Évolution créatrice* (2)
- [5] La durée de la conscience et celle de la vie ont-elles le même sens ? (2)
  - [3] Comment Bergson qualifie-t-il la durée du vivant ? (2)
    - [6] Par quelles images ? (2)
- Contre-épreuve : un changement de sens, ou une extension du même sens ? (1)

Budget : 13 appels, 16 avec la réserve.

## C05. L'intuition prolonge-t-elle l'instinct ou dépasse-t-elle l'intelligence ?

Type : [5].

- [5] Quels rapports entre intuition, instinct et intelligence ? (2)
  - [2] Définir l'intuition (2)
  - [2] Définir l'instinct (2)
  - [2] Définir l'intelligence (2)
  - [5] L'intuition prolonge-t-elle l'instinct ? (2), feuille
  - [5] L'intuition dépasse-t-elle l'intelligence ? (2), feuille
  - [4] Le sens d'« intuition » change-t-il de *L'Évolution créatrice* à *La Pensée et le mouvant* ? (0)
    - [2] Dans *L'Évolution créatrice* (2)
    - [2] Dans *La Pensée et le mouvant* (2)
- Contre-épreuve : l'alternative de la question est-elle exclusive ? (1)

Budget : 17 appels, 21 avec la réserve.

## C06. Que reproche Bergson aux différentes psychologies de son temps (associationnisme, psychophysique, parallélisme), et leur fait-il un reproche commun ?

Type : [8].

- [8] Que reproche Bergson aux psychologies de son temps ? (1)
  - [1] Où nomme-t-il ces doctrines et leurs auteurs, œuvre par œuvre ? (1)
  - [7] La critique de l'associationnisme (1)
    - [2] L'associationnisme tel que Bergson le présente (2)
  - [7] La critique de la psychophysique (1)
    - [2] La psychophysique telle que Bergson la présente (2)
  - [7] La critique du parallélisme (1)
    - [2] Le parallélisme tel que Bergson le présente (2)
  - [5] Les trois critiques ont-elles un ressort commun ? (2)
- Contre-épreuve : un point où Bergson donne raison à l'une d'elles ? (1)

Budget : 14 appels, 18 avec la réserve.

## C07. Le corps est-il pour l'esprit un instrument, un obstacle ou une condition ?

Type : [5].

- [5] Quel rapport entre le corps et l'esprit ? (2)
  - [2] Définir le corps (2)
  - [2] Définir l'esprit (2)
  - [3] Où Bergson présente-t-il le corps comme instrument, comme obstacle, comme condition ? (2)
    - [6] Par quelles images du corps ? (2)
  - [4] Le rapport change-t-il d'une œuvre à l'autre ? (0)
    - [2] Dans *Matière et mémoire* (2)
    - [2] Dans *L'Énergie spirituelle* (2)
    - [2] Dans *Les Deux Sources* (2)
- Contre-épreuve : les trois options s'excluent-elles ? (1)

Budget : 17 appels, 21 avec la réserve.

## C08. Que Bergson garde-t-il de Kant, et que rejette-t-il ?

Type : [8].

- [8] Que garde Bergson de Kant, et que rejette-t-il ? (1)
  - [1] Où Kant est-il nommé, œuvre par œuvre ? (1)
  - [7] Ce qu'il rejette : reconstruire la critique (1)
    - [5] La notion kantienne en cause, et celle que Bergson y oppose (2)
  - [7] Ce qu'il garde (1)
    - [5] La notion kantienne reprise, et ce qu'elle devient (2)
- Contre-épreuve : un même point à la fois gardé et rejeté ? (1)

Budget : 9 appels, 11 avec la réserve.

## C09. L'opposition du temps réel et des temps fictifs dans « Durée et simultanéité » reprend-elle celle de la durée et de l'espace dans l'« Essai » ?

Types : [5] et [4].

- [5] Les deux oppositions sont-elles la même ? (2)
  - [7] L'opposition du temps réel et des temps fictifs dans *Durée et simultanéité* (1)
    - [2] Définir les temps fictifs (2)
  - [7] L'opposition de la durée et de l'espace dans l'*Essai* (1)
    - [2] Définir l'espace dans l'*Essai* (2)
  - [4] L'opposition entre 1889 et 1922 (0)
    - [2] Dans *Matière et mémoire* (2)
    - [2] Dans *L'Évolution créatrice* (2)
- Contre-épreuve : « reprend » au sens de la même opposition, ou d'une transformation ? (1)

Budget : 13 appels, 16 avec la réserve.

## C10. La raideur du personnage comique, l'habitude motrice et l'obligation morale relèvent-elles d'un même automatisme ?

Type : [5].

- [5] Raideur, habitude, obligation : un même automatisme ? (2)
  - [3] Comment Bergson qualifie-t-il la raideur du personnage comique ? (2)
    - [6] Par quelles images ? (2)
  - [2] Définir l'habitude motrice (2)
  - [2] Définir l'obligation morale (2)
  - [2] Que veut dire « automatisme » chez Bergson ? (2)
- Contre-épreuve : en quoi les trois diffèrent-ils (fonction, valeur) ? (1)

Budget : 13 appels, 16 avec la réserve.

## Ce qu'il y a à juger

Trois réponses courtes suffisent, sans note par arbre :

1. Les arbres ressemblent-ils à la démarche d'un doctorant ? S'il y en a un qui sonne faux, lequel, et pourquoi ?
2. Budget : de 9 à 22 appels (11 à 28 avec la réserve), contre 15 dans S9. C02 dépasse parce que chaque problème
   redéfinit sa notion. Faut-il un plafond, par exemple 20 appels, et laisser l'agent élaguer ?
3. Une seule contre-épreuve par arbre suffit-elle, ou faut-il une par nœud de type [5] et [7] ?
