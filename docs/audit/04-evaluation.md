# 04 — Évaluation et monitoring

Convention : **[O]** observé, **[D]** déduit, **[NV]** non vérifié. Les outils externes sont décrits d'après mes connaissances (arrêtées à mi-2026). **Leur état, leur licence et leur capacité à tourner hors ligne sont à revérifier** au moment du choix : voir la colonne « À vérifier ».

---

## 1. Évaluation actuelle

### 1.1 Ce qui existe
| Volet | Implémentation | Juge LLM ? |
|---|---|---|
| Retrieval : recall@{1,3,5,10}, MRR, ventilations par catégorie, vocabulaire, difficulté, style | `eval/scripts/metrics.py:20-90`, `run_eval.py`, `run_hyperparam_sweep.py`, `run_reranking_comparison.py` | **Non** |
| Génération : fidélité, précision de contexte, rappel de contexte (RAGAS 0.3.9) | `eval/scripts/run_ragas_eval.py`, `src/generation/faithfulness.py` | **Oui** : `ollama_chat/mistral` |
| Garde-fous structurels : identifiant cité inconnu, titre inventé, année erronée | `src/generation/guardrail.py` | **Non** |
| Calibration du juge (perturbations : négation, nom propre, phrase non supportée) | `eval/scripts/judge_*`, `calibration_set.py`, `freeze_judge.py`, `eval/frozen_judge.json` | Oui |
| Comparaison de variantes de prompt | `run_prompt_comparison.py`, `eval/prompt_variants/` | Oui |

### 1.2 Ce que RAGAS mesure réellement ici
- **Fidélité** : une étape de segmentation propre au projet (et non le prompt RAGAS d'origine), puis un appel NLI **par affirmation** (`faithfulness.py:95-110,353-371`). Elle mesure la part d'affirmations de la réponse que le juge estime soutenues par les chunks fournis. Elle ne mesure ni la justesse philosophique, ni la pertinence de la réponse à la question, ni l'exactitude de la citation au niveau de la phrase.
- **Précision et rappel de contexte** : ils sont calculés par le LLM à partir de la réponse de référence (`expected_anwser`). [O] Sur n=10, les valeurs sont saturées : précision 0,98–1,00, rappel 0,97–1,00 (`eval/results/eval_ragas_n10_20260816T203232Z.md`). [D] Elles ne discriminent donc rien ; recall@k et MRR, calculés sans juge, disent la même chose plus sûrement.

### 1.3 Fiabilité avec un juge local faible
- [O] Le portail du juge figé est **en échec** (`eval/frozen_judge.json` : `"passed": false`). On y voit une « accepted_miss » sur une négation (Q008-p1) et une moyenne de 0,67 sur la classe fidèle, c'est-à-dire 33 % de faux négatifs sur des réponses correctes.
- [O] 50 % des items sont surmarqués en mode génération seule à n=20 (`docs/ROADMAP.md`, Sprint 10). [O] Des `nan` apparaissent quand le juge répond en prose (rapport RAGAS ci-dessus).
- [O] Le jeu gold ne compte que **12 questions** (cible déclarée : 50, `docs/gold_dataset_protocol.md:52`). La **ligne 12** (Q011) a 11 champs au lieu de 10, à cause d'un `;` non échappé dans la réponse attendue. Les colonnes `vocabulary_type` et `difficulty` de Q011 sont donc décalées : on y lit respectivement un morceau de réponse et « bergsonien ». Le jeu ne contient que des questions « définitionnelles » et « factuelles » : aucune question relationnelle, multi-œuvres comparative, terminologique ou sans réponse.
- [D] **Conclusion.** Les scores de fidélité actuels sont trop bruités pour arbitrer entre deux configurations. Le travail de calibration a été rigoureux, mais il bute sur la capacité du juge. Dans la cible MCP, la génération sort du périmètre du service. **L'évaluation principale doit porter sur le retrieval et sur la vérifiabilité des citations**, qui se mesurent sans juge.

---

## 2. Comparaison des options

| Option | Ce qu'elle mesure | Juge LLM ? | 100 % local ? | Intégration avec un service MCP | Coût de mise en place | À vérifier |
|---|---|---|---|---|---|---|
| **Script maison** (étendre `metrics.py`) + **ranx** ou **ir-measures / pytrec_eval** | recall@k, MRR, nDCG@k, MAP, tests de significativité appariés (ranx), fusion de runs | Non | Oui | Appelle `search()` directement ou le client MCP ; format TREC qrels / run | **Très faible** : ½ à 1 j | Licences (ranx : MIT ; ir-measures : Apache-2.0 [NV]), compatibilité Python 3.12 |
| **RAGAS** | fidélité, précision et rappel de contexte, pertinence de la réponse… | Oui pour la plupart des métriques ; quelques métriques non-LLM (correspondance de chaînes, BLEU/ROUGE) | Oui avec Ollama | Faible : évalue des triplets question / contexte / réponse, pas des appels d'outils | Déjà intégré, mais **pile épinglée et fragile** (`pyproject.toml:7-15`) | État de la 0.4.x et suivantes (bug d'import langchain résolu ?), API instable d'une version à l'autre |
| **DeepEval** | métriques G-Eval, fidélité, pertinence contextuelle ; tests au format pytest ; métriques « agentiques » (justesse des appels d'outils) | Oui pour l'essentiel | Oui avec un modèle local (Ollama pris en charge [NV]) ; télémétrie à désactiver ; plateforme Confident AI facultative | Moyenne : évaluation d'appels d'outils et de traces | 1 à 2 j | Licence Apache-2.0 [NV] ; désactivation effective de la télémétrie |
| **TruLens** | « RAG triad » (pertinence du contexte, ancrage, pertinence de la réponse) ; instrumentation de l'application | Oui | Oui (tableau de bord Streamlit local, SQLite) | Moyenne : instrumentation OpenTelemetry dans les versions récentes [NV] | 1 à 2 j | Licence MIT [NV] ; rythme de maintenance depuis le rachat par Snowflake |
| **Phoenix (Arize)** | traces (OpenInference / OTel), évaluations LLM, jeux de données et expériences | Évaluations LLM : oui ; traces : non | Oui (`pip` ou Docker, stockage SQLite ou Postgres) | **Bonne** : ingère l'OTLP, donc les spans du service MCP | 1 j | **Licence Elastic License 2.0** (pas OSI) [NV] ; poids de l'installation |
| **Langfuse** | traces, sessions, scores, gestion de prompts, jeux de données | Facultatif | Oui en auto-hébergement, mais la v3 demande Postgres, ClickHouse, Redis et un stockage S3 [NV] | Bonne (SDK, OTel) | 1 à 2 j, **infrastructure lourde** pour un usage solo | Licence MIT pour le cœur, certaines fonctions sous licence entreprise [NV] |
| **promptfoo** | évaluation de prompts et de modèles par assertions (contains, regex, javascript, llm-rubric), red-teaming | Facultatif : beaucoup d'assertions sont déterministes | Oui (CLI Node, fournisseur Ollama) | Moyenne : fournisseur HTTP vers l'API ; [NV] prise en charge MCP | ½ à 1 j | Licence MIT [NV] ; **gouvernance actuelle du projet à vérifier** |
| **Datasette** (pour la visualisation) | lecture et requêtes sur SQLite, graphiques par plugin | Non | Oui | Lit la base de traces | ½ j | Licence Apache-2.0 [NV] |

**Un même outil pour l'évaluation et l'observabilité ?** Phoenix et Langfuse couvrent les deux : traces plus jeux de données et expériences. Pour un service local à un seul utilisateur et un corpus de 2 000 passages, [D] leur coût d'exploitation dépasse le bénéfice. Une **base SQLite unique** (traces et exécutions d'évaluation) suffit, avec une page de tableau de bord. Phoenix reste l'option de repli si l'on veut une interface de traces toute faite. Les spans OpenTelemetry sont prévus au §5 pour que cette bascule ne coûte rien.

---

## 3. Stratégie recommandée

### 3.1 Principes
1. **Séparer retrieval et génération.** Le service MCP ne génère pas ; ses métriques sont celles du retrieval et des citations. La génération (agent ou interface) s'évalue à part, et moins souvent.
2. **Mesurer d'abord sans juge.** Les métriques avec juge LLM sont secondaires et rapportées avec leur variance.
3. **Le jeu de questions est l'unité de mesure de chaque phase.** On le rejoue après chaque changement, et les résultats sont stockés et comparés à la phase précédente.

### 3.2 Jeu de questions (40 visées, 30 au minimum avant la phase 3)
| Type | Quota | Ce qu'il teste | Exemple (à rédiger par vous) |
|---|---|---|---|
| `exacte` | 6 | expression, citation ou nom propre (BM25, phrase exacte) | « Où apparaît "du mécanique plaqué sur du vivant" ? » |
| `semantique` | 10 | paraphrase sans les mots du texte (dense) | « Pourquoi rit-on de quelqu'un qui agit comme une machine ? » |
| `terminologique` | 5 | sens technique d'un terme dans une œuvre | « Que désigne "image" au chapitre I de MM ? » |
| `relationnelle` | 6 | critique, distinction, attribution (graphe) | « Quelle thèse de Spencer Bergson critique-t-il dans EC ? » |
| `multi_oeuvres` | 6 | couverture d'au moins 2 œuvres | « Comment l'intuition est-elle caractérisée dans EC et dans PM ? » |
| `image` | 4 | image ou exemple vers concept (déjà bien représenté) | les 12 items actuels, à reprendre |
| `sans_reponse` | 3 | abstention : rien de pertinent dans le corpus | « Que pense Bergson de Heidegger ? » |

On reprend les 12 items actuels, en corrigeant Q011 et en convertissant leurs identifiants vers les nouveaux identifiants stables.

### 3.3 Métriques de retrieval (sans juge)
- **recall@k** (k = 1, 5, 10, 20) et **MRR**, avec la sémantique « au moins un passage attendu » quand `ground_truth: any` : c'est la sémantique OR actuelle.
- **nDCG@10** avec pertinence graduée (2 = passage central, 1 = passage utile). Il faut annoter des jugements gradués sur un **pool** : l'union des top 10 de chaque configuration d'ablation, à juger une fois pour toutes, puis seulement les nouveaux passages qui entrent dans le pool.
- **Couverture des œuvres@10** pour les questions `multi_oeuvres` : part des œuvres attendues présentes.
- **Abstention** pour `sans_reponse` : le score maximal du reranker doit rester sous un seuil, sinon c'est un faux positif. On rapporte ensemble le taux de faux positifs sur `sans_reponse` et le taux de faux négatifs sur les autres questions.
- **Latence** p50 et p95 par outil, mesurée sur le rejeu.
- Tests appariés (bootstrap ou randomisation, avec ranx) entre configurations. Avec n=40, on rapporte les items qui changent de rang, et pas seulement la moyenne.

### 3.4 Vérification des citations (sans juge)
Pour toute réponse, qu'elle vienne de l'agent ou de l'interface :
1. **Identifiant valide** : l'identifiant cité existe et figure parmi les résultats renvoyés. C'est l'équivalent de l'actuel `check_structure`.
2. **Extrait présent** : tout passage entre guillemets ou tout `quote` renvoyé se trouve **mot pour mot** dans le texte source, après normalisation (apostrophes, guillemets, espaces, NFC). Métrique : *taux d'extraits exacts*.
3. **Page cohérente** : la page citée correspond au `PageRef` du span.
4. **Couverture** : part des phrases de la réponse portant au moins une citation.

La fidélité sémantique (l'extrait soutient-il l'affirmation ?) reste une métrique avec juge, **facultative**, rapportée avec la variance de trois répétitions. Le juge peut être plus fort que le 7B si vous l'acceptez, ou bien relu à la main sur un échantillon.

### 3.5 Ablations
Les configurations sont rejouées sur le même jeu, avec les mêmes questions et les mêmes passages attendus :

`bm25` · `dense` · `bm25+dense (RRF)` · `+rerank` · `+graphe (associate)` · variantes de découpage (paragraphe contre spans) · variantes d'embedding (BGE-M3 contre Qwen3-Embedding).

Chaque configuration est identifiée par un `config_hash` (modèles, révisions, k, prompts, version du schéma). [O] `run_hyperparam_sweep.py` le fait déjà partiellement pour dense, sparse et le k RRF : à généraliser.

### 3.6 Suivi dans le temps
- Table `eval_runs` (date, commit, `config_hash`, version du jeu) et table `eval_items` (question, rang du premier passage attendu, top 10, latence), dans la même base SQLite que les traces.
- Un **rapport Markdown** par exécution, généré comme aujourd'hui (les rapports actuels de `eval/results/` sont un bon modèle), plus une ligne de tendance dans le tableau de bord.
- **Portail de régression** : une PR qui touche au retrieval doit montrer un rejeu sans baisse de recall@10 de plus d'un item ni de hausse de la latence p95 au-delà de 20 %, sauf justification.

### 3.7 Ce qui ne demande pas de juge LLM
recall@k, MRR, nDCG (une fois les jugements posés), couverture des œuvres, abstention, latence, validité des identifiants, exactitude des extraits, cohérence des pages, précision de l'ontologie mesurée par échantillon relu à la main, et taux d'acceptation automatique.

### 3.8 Ce que vous devez faire à la main
| Tâche | Volume estimé [D] |
|---|---|
| Rédiger les 28 nouvelles questions et leurs passages attendus | 1 à 1,5 j |
| Jugements gradués sur le pool initial (≈ 40 questions × 30 passages uniques, après dédoublonnage) | 3 à 5 h |
| Jugements incrémentaux après chaque phase (nouveaux passages du pool) | 15 à 45 min par phase |
| Revue des échantillons de l'ontologie (§5.1 (d) de `02-ontologie-proposition.md`) | ≈ 30 min par lot de 30 instances |
| Lecture de 5 réponses générées par phase (contrôle qualitatif) | 30 min |

---

## 4. Gabarit du jeu de questions (YAML)

```yaml
# eval/questions.yaml
version: 1
corpus_snapshot: "bergson-synoptique@a5e5b0f"     # commit épinglé du corpus
id_scheme: "passage-v1"                          # voir 03-plan, phase 2
questions:
  - id: Q001
    type: image                # exacte | semantique | terminologique | relationnelle | multi_oeuvres | image | sans_reponse
    question: "Quel usage Bergson fait-il de l'image de la boule de neige pour illustrer la perception du changement ?"
    style: framed              # framed | keyword
    filters: {}                # ex. {works: [EC]} si la question l'impose
    ground_truth: any          # any = un des passages suffit ; all = tous attendus (multi_oeuvres)
    expected_passages:
      - id: "EC/p13"           # identifiant stable de passage
        grade: 2               # 2 = central, 1 = utile
        quote: "…"             # facultatif : extrait mot pour mot attendu dans la réponse
    expected_works: [EC]       # pour couverture des œuvres@k
    expected_answer: >
      Dans L'Évolution créatrice (1907), Bergson emploie l'image de la boule de neige…
    expected_entities: []      # pour les questions relationnelles : ids d'entités ou de relations attendues
    notes: ""
  - id: Q041
    type: sans_reponse
    question: "Que pense Bergson de la phénoménologie de Husserl ?"
    ground_truth: none
    expected_passages: []
    notes: "Aucune mention de Husserl dans le corpus (à vérifier par recherche exacte)."
```

---

## 5. Monitoring

### 5.1 Ce qui existe
- [O] Un seul log applicatif : le manifeste des prompts au démarrage (`src/api/main.py:183,191`).
- [O] Persistance **métier** en SQLite : conversations, tours, chunks récupérés, générations avec `prompts_used`, évaluations, jugements (`src/api/models.py:53-210`). En local (`data/app.db`) : 47 tours, 53 générations, 23 évaluations, 32 jugements.
- [O] Il n'y a **ni latences, ni traces par étape** (dense, sparse, fusion, rerank), ni journal des requêtes sans résultat, ni identifiant de requête.

### 5.2 Ce qu'il faut ajouter (observabilité des appels)
Une table `tool_calls` dans `data/service.db` (SQLite, écrite par le service, qui est le seul écrivain), avec un enregistrement par appel d'outil, MCP ou HTTP :

```sql
CREATE TABLE tool_calls (
  id TEXT PRIMARY KEY,            -- ULID
  ts TEXT NOT NULL,               -- ISO-8601 UTC
  client TEXT,                    -- mcp:claude-desktop | mcp:opencode | http:ui | eval
  tool TEXT NOT NULL,             -- search | associate | neighbors | read_span
  args_json TEXT NOT NULL,        -- requête, filtres, k
  config_hash TEXT NOT NULL,
  n_results INTEGER NOT NULL,
  top_score REAL,                 -- score reranker max
  channels_json TEXT,             -- {"bm25": 12, "dense": 9, "graph": 3} : contribution par canal au top-k
  latency_ms INTEGER NOT NULL,
  stages_json TEXT,               -- {"embed":35,"bm25":4,"dense":6,"fuse":1,"rerank":410,"graph":20}
  result_ids_json TEXT,           -- identifiants renvoyés, dans l'ordre
  error TEXT
);
CREATE TABLE review_events (      -- suivi qualité de l'ontologie
  id TEXT PRIMARY KEY, ts TEXT, instance_id TEXT, decision TEXT, reviewer TEXT, batch_id TEXT
);
```

Indicateurs dérivés :
- latence p50 et p95 par outil et par étape ;
- **requêtes sans résultat**, et requêtes dont le score maximal est sous le seuil d'abstention ;
- contribution des canaux ;
- taux de résultats ensuite lus avec `read_span`, qui sert de proxy d'utilité ;
- taux d'acceptation des propositions de l'ontologie (auto, en revue, validées, rejetées) ;
- précision par audit.

**Format.** SQLite plutôt que JSONL : on peut l'interroger directement, il est déjà utilisé dans le projet et un seul processus y écrit. Un export JSONL quotidien est facultatif pour l'archivage. En parallèle, des **spans OpenTelemetry** sont émis sans exporteur par défaut. Un exporteur OTLP vers un collecteur local (Phoenix, Jaeger) s'active par variable d'environnement, sans changer le code. **Aucun envoi externe.**

### 5.3 Tableau de bord minimal
- **Option A (recommandée)** : une route `/monitoring` dans l'interface existante. Elle se lit sur `GET /metrics/summary` du service et présente :
  - courbe de latence p95 ;
  - top des requêtes sans résultat ;
  - répartition des canaux ;
  - dernière exécution d'évaluation comparée à la précédente ;
  - état de la file de revue.
- **Option B (zéro code)** : Datasette pointé sur `service.db`, avec ses requêtes enregistrées.

### 5.4 Qualité ou observabilité
| | Suivi de qualité (évaluation) | Observabilité des appels |
|---|---|---|
| Question posée | « Le système trouve-t-il les bons passages ? » | « Que s'est-il passé lors de cet appel, et en combien de temps ? » |
| Données | jeu de questions et jugements | appels réels |
| Fréquence | à chaque changement (rejeu) | en continu |
| Tables | `eval_runs`, `eval_items` | `tool_calls`, `review_events` |
| Lien | `config_hash` commun : un rejeu d'évaluation est aussi tracé dans `tool_calls` avec `client = eval` | |
