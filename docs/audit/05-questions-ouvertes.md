# 05 — Questions ouvertes, hypothèses par défaut, points non vérifiés

## 1. Questions pour vous

| # | Question | Pourquoi c'est bloquant ou structurant | Hypothèse retenue par défaut |
|---|---|---|---|
| Q1 | **Licence du corpus.** Avez-vous relu les conditions d'utilisation des Classiques des sciences sociales (UQAC) dont vient le texte ? Le dépôt `bergson-synoptique` a-t-il une licence explicite ? | Elle conditionne la rediffusion du corpus dérivé (Markdown versionné, phase 2), pas l'usage privé | Usage privé et local uniquement ; le corpus dérivé n'est **pas** versionné publiquement tant que ce n'est pas clarifié |
| Q2 | **Édition de référence pour les citations.** Pagination des fac-similés Gallica, celle des éditions UQAC/PUF, ou les deux ? | Le texte et la pagination proviennent d'éditions différentes (`01` §2.1) | Pagination actuelle (fac-similés), avec mention explicite de l'édition source du texte |
| Q3 | **Notes de bas de page.** Faut-il les récupérer, par exemple depuis les éditions UQAC, pour `mentionne` et `cite` ? | Elles sont absentes de l'encodage ; une part des références aux savants est perdue | Non, pour la v1 |
| Q4 | **Matériel.** Machine (puce, mémoire unifiée) et modèle local le plus gros que vous acceptez de faire tourner ? | Faisabilité de l'extraction de relations en local (S4) | Apple Silicon et environ 32 Go supposés ([NV]) ; modèles de 7 à 14 milliards de paramètres quantifiés |
| Q5 | **Budget de revue et d'annotation.** Combien d'heures par semaine, et combien d'éléments en file de revue au maximum ? | Dimensionne les seuils et la phase 6 | 2 h par semaine ; 300 éléments au plus en file pour 2 œuvres |
| Q6 | **Données envoyées à un modèle externe.** Acceptez-vous que l'agent (Claude, ChatGPT) reçoive des extraits du corpus via MCP, ou que l'extraction de relations passe par un modèle hébergé ? | « 100 % local » côté service, mais l'agent choisi peut être distant | Service 100 % local ; envoi d'extraits uniquement à l'agent que vous branchez ; pas d'extraction hébergée sans accord |
| Q7 | **ChatGPT.** Est-ce un client prioritaire ? [NV] Il demande a priori un serveur MCP joignable en HTTPS (donc un tunnel) | Tension avec l'usage hors réseau | Priorité à Claude Desktop ou Claude Code et à OpenCode (stdio) |
| Q8 | **Interface et génération.** La génération dans l'interface doit-elle rester (modèle configurable) ou disparaître au profit d'un mode « recherche et lecture » seul ? | Elle décide si l'on garde LiteLLM, `/generate` et `/evaluate` | On la garde, facultative et configurable ; `/evaluate` devient facultatif |
| Q9 | **Périmètre médiathèque.** Quels autres types de sources sont prévus (notes personnelles, PDF, articles, autres auteurs) et quand ? | Influe sur le schéma d'identifiants, le modèle d'édition et le choix du Store | Le schéma d'identifiants et `sources.yaml` sont prévus multi-sources dès la phase 2, mais seul Bergson est ingéré |
| Q10 | **Validation du schéma d'ontologie.** Types et relations de `02` §2 et §3 : à valider, amender ou rejeter. Faut-il promouvoir `Problème` en type ? | Étape (a) de la politique graduée | Schéma tel que proposé, `Problème` comme attribut |
| Q11 | **Date de l'Essai.** 1888 (métadonnées actuelles) ou 1889 (millésime habituel de l'édition Alcan) ? | Filtres de date et citations | Garder 1888 en attendant votre vérification sur le fac-similé |
| Q12 | **Historique SQLite** (47 tours, 53 générations) : à migrer vers les nouveaux identifiants, ou peut-on le réinitialiser ? | Coût de la migration en phase 2 | Migration simple par `legacy_ids` ; perte acceptable si elle échoue |
| Q13 | **Machinerie de calibration du juge** : peut-on l'archiver (phase 9) ? Elle représente du travail récent et soigné. | Simplification du dépôt | Archivée, pas supprimée, avec un README qui renvoie aux résultats |

## 2. Hypothèses retenues dans les livrables
- Le service tourne sur une seule machine avec un seul utilisateur, et il est le seul écrivain de l'index.
- Taille du corpus : ~2 200 passages et ~600 000 mots. Toutes les opérations de graphe (PPR) tiennent en mémoire. [D] C'est pourquoi un PPR natif à la base de données n'est pas une exigence.
- Qdrant reste l'implémentation de référence du `Store` tant que S1 n'a pas démontré mieux.
- Les métriques sans juge priment ; les métriques avec juge LLM sont facultatives.
- Les efforts sont exprimés en jours de travail concentré.

## 3. Ce que je n'ai pas pu vérifier
- **Exécution** : je n'ai lancé aucun test, aucun rejeu d'évaluation ni aucune indexation (contrainte de lecture seule). Les chiffres de retrieval cités viennent des rapports de `eval/results/` (n=10, août 2026), pas d'une mesure de ma part.
- **Durée et coût de reconstruction de l'index** : ni mesurés ni documentés.
- **Concordance entre la pagination Gallica et le texte UQAC** : non contrôlée ; il faudrait comparer quelques pages au fac-similé.
- **Éditions réellement numérisées sous les identifiants Gallica** cités, et conditions d'utilisation de l'UQAC : non consultées, aucun accès réseau utilisé.
- **Comportement exact de FastEmbed `Bm25`** quand le texte arrive déjà racinisé (filtrage des mots vides) : déduit du code, non testé.
- **Longueur de troncature effective** du reranker et de BGE-M3 dans `sentence-transformers` 5.7 : non vérifiée.
- **Outils externes**, tous [NV] (état, dernière version, licence exacte, fonctionnement hors ligne) : LadybugDB et l'état des forks de Kuzu ; options françaises de son extension FTS ; filtrage vectoriel ; PPR ; sqlite-vec (filtrage par métadonnées) ; SDK MCP Python ; prise en charge de MCP par ChatGPT, OpenCode et Claude Desktop ; licences de Phoenix (Elastic License 2.0 selon mes connaissances), Langfuse (cœur MIT, dépendances lourdes en v3), promptfoo (gouvernance actuelle), DeepEval, TruLens, ranx ; Qwen3-Embedding (licence, taille). Chaque spike de la phase 0 inclut cette vérification.
- **Couverture de tests réelle** : nombre de fonctions de test compté (344), mais ni la couverture ni leur passage.
