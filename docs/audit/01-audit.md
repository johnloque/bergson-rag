# 01 — Audit de la codebase Bergson-RAG

Date : 2026-11-30. Commit audité : `7bd0fba` (branche `main`, arbre propre).
Méthode : lecture seule du code, des docs, des résultats d'évaluation et des données dérivées présentes en local (`data/processed/`, `data/app.db`, `data/raw/corpus/`). Aucun test, aucune indexation, aucun appel à un modèle n'a été lancé.

Convention : **[O]** observé (fichier et lignes cités), **[D]** déduit d'observations, **[NV]** non vérifié.

---

## 0. Correction préalable du brief

Le brief décrit « un seul pipeline de retrieval (similarité sémantique, cross-encodeur, top-k) ». C'est inexact : le retrieval est **déjà hybride**.

- [O] Dense BGE-M3 et sparse BM25 sur racines Snowball, fusionnés par RRF dans Qdrant (`src/retrieval/hybrid.py:104-167`), puis reranker `bge-reranker-v2-m3` (`src/retrieval/reranking.py:30,72-111`).
- [O] Des filtres par œuvre et par date existent déjà (`src/retrieval/filtering.py:1-31`, `src/api/schemas.py:145-157`).

L'écart avec l'architecture cible porte donc moins sur le retrieval textuel que sur quatre points : le couplage retrieval ↔ persistance ↔ génération, l'absence de graphe, l'absence de MCP et un jeu d'évaluation trop petit.

---

## 1. Vue d'ensemble

### 1.1 Structure
[O] 361 fichiers suivis par git. Environ 14 400 lignes de Python (`src/`, `scripts/`, `eval/scripts/`) et environ 10 500 lignes de TypeScript/TSX (`frontend/src`).

| Dossier | Rôle | Remarque |
|---|---|---|
| `src/ingestion/` | TEI → Work/Section/Paragraph → Chunk | ~400 l. |
| `src/indexing/` | lemmes, racines, embeddings, upsert Qdrant | ~380 l. |
| `src/retrieval/` | hybride, filtres, reranking | ~550 l. |
| `src/generation/` | prompt, génération, garde-fous, fidélité (RAGAS), juge de chunk | ~2 100 l. : le plus gros bloc |
| `src/api/` | FastAPI, 13 routes, SQLite (SQLModel) | `main.py` 684 l. |
| `src/ml_service/` | service natif embeddings et reranker (MPS) | 98 l. |
| `src/prompts/` + `prompts/` | prompts versionnés (Jinja2 + en-tête YAML, hash) | bonne pratique |
| `eval/` | 16 scripts, 12 questions gold, ~60 rapports | dont ~5 000 l. de calibration du juge |
| `frontend/` | React 19, Vite 8, Tailwind 4, TanStack Query 5 | 33 fichiers de test |
| `tests/` | 344 fonctions de test, dont 58 marquées `slow` | [O] `grep` |

### 1.2 Dépendances et versions
[O] `pyproject.toml:19-45` : `fastapi==0.141.1`, `fastembed==0.8.0`, `qdrant-client==1.19.0`, `sentence-transformers==5.7.0`, `spacy==3.8.15` + `fr-core-news-lg==3.8.0`, `snowballstemmer==3.1.1`, `litellm==1.97.0`, `ragas==0.3.9`, `langchain-community==0.3.30`, `langchain-litellm==0.7.0`, `sqlmodel==0.0.29`, `torch` (non épinglé, CPU sous Linux, `pyproject.toml:85`).

- [O] Révisions HF épinglées pour BGE-M3 et le reranker (`pyproject.toml:94-101`). C'est un bon point de reproductibilité.
- [O] `ragas` et `langchain-community` sont bloqués sous leurs dernières versions à cause d'un import cassé en amont (`pyproject.toml:7-15`). C'est une dette : la pile RAGAS/LangChain est la plus fragile du dépôt.
- [O] Les images Docker `qdrant/qdrant:latest` et `ollama/ollama:latest` ne sont pas épinglées (`docker-compose.yml:3,32`).
- [O] Le corpus est récupéré depuis la tête de `master` de `johnloque/bergson-synoptique`, sans commit épinglé (`scripts/fetch_corpus.sh:17-18,37`). La copie locale est au commit `a5e5b0f` (2021-06-14). [D] Un changement en amont modifierait silencieusement le corpus, donc les identifiants de paragraphe (voir §2.4).

### 1.3 Points d'entrée
- [O] `Makefile` : `fetch-data → build-index → setup-ollama → setup-ml-service → run` (`Makefile:83`).
- [O] API : `src/api/main.py` (uvicorn). Service ML : `src/ml_service/main.py`. Scripts CLI : `scripts/query_*.py`, `scripts/smoke_test.py`. Évaluation : `eval/scripts/run_*.py`.
- [O] Il n'existe **aucun code MCP**, qui n'est qu'au plan (« Sprint 13 », `docs/ROADMAP.md`, dernière section).

### 1.4 Configuration
[O] Elle est dispersée en constantes de module et en variables d'environnement :
- `QDRANT_URL` et `ML_SERVICE_URL` : `src/api/dependencies.py:46,55`.
- `QDRANT_URL` codé en dur dans `scripts/build_index.py:34`.
- `RRF_K` et `DEFAULT_PREFETCH_LIMIT` : `src/retrieval/hybrid.py:41-42`.
- `DEFAULT_RERANK_CANDIDATES` : `src/retrieval/reranking.py:35`.
- `DEFAULT_TOP_K = 3` : `src/api/schemas.py:48`.
- Modèles : `src/generation/generate.py:63-65`, `src/generation/chunk_judge.py:74`, `src/generation/faithfulness.py:191`.
- Seuils : `src/generation/signals.py:62,75-79`.

Il n'y a pas de fichier de configuration unique.

### 1.5 Tests et CI
[O] La CI exécute ruff, puis `pytest -m "not slow"`, puis oxlint, vitest et le build (`.github/workflows/ci.yml`). Les tests `slow` (modèles réels, Qdrant vivant) sont exclus de la CI. Des snapshots de prompts sont versionnés (`tests/fixtures/prompt_snapshots/`). [NV] Je n'ai pas exécuté les tests.

### 1.6 Dette technique notable
1. **Docstrings devenues fausses.**
   - [O] `hybrid.py:116` annonce un k RRF « Cormack et al. 2009 standard » alors que `RRF_K = 1` (`hybrid.py:41`), choisi sur un balayage à n=10.
   - [O] `qdrant_index.py:51` parle de « ~900 chunks » alors qu'il y en a 2 164 (§2.3).
   - [O] La ROADMAP décrit un découpage « hiérarchique parent/enfant » ; le code fait 1 chunk = 1 paragraphe, sans parent (`src/ingestion/chunking.py:1-4`).
2. **Documentation très verbeuse dans le code.** Les docstrings racontent l'historique des sprints (par exemple `src/api/main.py:1-94`). Ces commentaires narratifs se périment vite et ralentissent la lecture. Ce n'est pas bloquant.
3. **Machinerie de calibration du juge disproportionnée** (`eval/scripts/judge_*.py`, `calibration_set.py`, `freeze_judge.py`, `prompt_variants.py`, `run_prompt_comparison.py` : ~3 900 l.). Elle a servi à stabiliser un juge Mistral 7B qui reste aveugle aux inversions de polarité (`eval/frozen_judge.json` : `"gate": {"passed": false ...}` et une « accepted_miss » sur une négation).
4. **Tables dupliquées.** [O] `frontend/src/lib/works.ts:1,14` déclare lui-même être un miroir manuel de `src/works.py`.

### 1.7 Couplages (le cœur du problème pour la refonte)
- **Retrieval ↔ persistance conversationnelle.** [O] `POST /retrieve` crée un tour et une conversation **avant** de chercher, puis persiste les chunks (`src/api/main.py:239-268`). Un appel de recherche « pur », comme l'exigerait un outil MCP, n'existe pas.
- **Génération ↔ store.** [O] `generate_from_chunks` relit les vecteurs denses dans Qdrant pour calculer un signal de convergence (`src/generation/generate.py:79-101,158`). La génération dépend donc du store vectoriel.
- **Évaluation ↔ store et LLM.** [O] `/evaluate` relit le texte des chunks dans Qdrant (`main.py:418-423`) puis lance RAGAS avec un juge Ollama.
- **Texte non snapshotté.** [O] Les tours persistés ne stockent pas le texte (`main.py:571-587`) ; il est relu dans Qdrant à chaque `GET /turns/{id}`. [D] Une ré-indexation qui changerait les `chunk_id` casserait l'historique, qui afficherait « Œuvre inconnue ».
- **Point positif.** [O] Les fonctions métier sont déjà séparées des routes : `filtered_hybrid_search`, `rerank`, `generate_from_chunks` et `judge_chunk` sont appelables sans FastAPI. L'extraction d'un service de retrieval est donc surtout un travail de **découpage d'interface**, pas une réécriture.

---

## 2. Corpus et indexation

### 2.1 Source, éditions, provenance et licence
[O] 8 fichiers TEI P5 (`data/raw/corpus/raw/src/*.xml`, 6,2 Mo) plus `metadata.csv`. Encodage réalisé par Michel Capot (M2 Humanités numériques PSL / École des chartes), d'après `teiHeader/respStmt`.

| Œuvre | `sourceDesc` (édition du texte) | `publicationStmt/date` | Fac-similé (`distributor/@facs`) |
|---|---|---|---|
| 1888_EDIC | « 144e édition de **L'Energie spirituelle** (1970) », UQAC | 1888 | Gallica bpt6k20529g |
| 1896_MM | 72e éd. (1965), UQAC | 1896 | Gallica bpt6k20535d |
| 1900_R | « Édition de 1924 », UQAC | **1932** | Gallica bpt6k205311 |
| 1907_EC | 86e éd. (1959), UQAC | 1907 | Gallica bpt6k991406s |
| 1919_ES | 132e éd. (1959), UQAC | 1919 | Gallica bpt6k3045298n |
| 1922_DS | 7e éd. (1968), UQAC | 1922 | Gallica bpt6k9678p |
| 1932_2S | 58e éd. (1948), UQAC | 1932 | Gallica bpt6k1520943s |
| 1934_PM | 79e éd. (1969), UQAC | 1934 | Gallica bpt6k3045287v |

Constats :
- [O] **Le texte vient des « Classiques des sciences sociales » de l'UQAC**, qui reprennent des rééditions PUF de 1948 à 1970, et non des éditions Alcan originales. La pagination (`<pb facs=…>`) pointe vers des fac-similés Gallica.
  - [D] Le texte d'une édition tardive est donc aligné sur la pagination d'une autre édition. Les pages citées correspondent à l'édition des fac-similés, pas à l'édition dont provient le texte.
  - [NV] Je n'ai pas vérifié quelles éditions sont réellement numérisées sous ces identifiants Gallica, ni l'absence de variantes textuelles entre éditions. Bergson a remanié certains textes : par exemple un avant-propos ajouté à *Matière et mémoire* en 1908. À contrôler sur un échantillon.
- [O] **Erreur de copier-coller** dans `1888_EDIC.xml` : le `sourceDesc` décrit *L'Énergie spirituelle*. C'est déjà relevé dans `docs/xml_audit_report.md` §5.
- [O] **Incohérence pour *Le Rire*** : `publicationStmt/date` = 1932 et `sourceDesc` = « édition de 1924 ».
- [NV] *L'Essai* porte la date de 1888 dans `metadata.csv` et dans `src/works.py:73`. L'édition Alcan porte habituellement le millésime 1889 (thèse soutenue en 1889). À vérifier sur le fac-similé.
- **Licence.**
  - [O] Le `teiHeader` déclare `<licence>Domaine public</licence>`. Le dépôt `bergson-synoptique` ne contient pas de fichier de licence dans la partie extraite : seul `README.md` est présent à la racine du checkout clairsemé. Ce README dit « Feel free to use this project for your own purpose ».
  - [NV] Bergson est mort en 1941 : ses textes sont dans le domaine public en France depuis 2012 (voir README du projet). Mais **les fichiers UQAC sont distribués sous des conditions d'utilisation propres au site** (usage non commercial, restrictions sur la rediffusion des fichiers, selon mon souvenir). Il faut les relire à la source. Ce point concerne la rediffusion du corpus dérivé, pas la lecture privée. C'est une question pour vous (voir `05-questions-ouvertes.md`).

### 2.2 Qualité de l'extraction
- [O] **Pas d'OCR** : il s'agit d'une transcription numérique. Aucun mojibake n'a été détecté (`docs/xml_audit_report.md` §3).
- [O] **Pas de notes de bas de page.** Aucun élément `<note>`, `<quote>`, `<cit>` ni `<bibl>` dans le corpus (même rapport, §4). Seuls 6 chunks sur 2 164 contiennent un motif évoquant une note (« (1) », « Cf. », « op. cit. »), d'après mon comptage. [D] Les éditions sources contiennent des notes (références à Ribot, Janet, Delage, James…) ; elles ont été **omises** à l'encodage. Conséquence pour l'ontologie : les relations `cite` vers la littérature secondaire de l'époque sont largement perdues.
- [O] Les citations d'autres auteurs ne sont pas balisées. Elles apparaissent sous forme de `" … "` droits, entre 91 et 517 par œuvre. On ne peut donc pas distinguer automatiquement la voix de Bergson d'une citation, ce qui compte pour les relations « Bergson affirme » et « Bergson rapporte ».
- [O] Typographie : apostrophes droites et courbes mélangées dans 1907_EC, guillemets `« »` présents uniquement dans 1907_EC (rapport §3). [D] Cela affecte la vérification mot pour mot des extraits : il faut normaliser avant de comparer.
- [O] Il n'y a pas de tableaux. Les vers (`<lg>`, `<l>`) sont traités comme des paragraphes (`src/ingestion/parser.py:14-19,55`).
- [O] Des titres de sous-parties ont été encodés comme paragraphes. Les chunks `1900_R_c6` (« I »), `1900_R_c11` (« II »), `c20`, `c27` et `c38` ne contiennent qu'un chiffre romain. 39 chunks font moins de 20 mots (mon comptage). C'est du bruit pour le retrieval et pour le calcul de l'IDF.

### 2.3 Découpage
- [O] 1 chunk = 1 paragraphe, sans chevauchement, sans franchir les limites de section (`src/ingestion/chunking.py:1-4,32-38`). On obtient 2 164 chunks pour 8 œuvres et environ 593 000 mots (`docs/xml_audit_report.md` §2).
- [O] La taille est très variable (mon comptage sur `data/processed/chunks/`) : médiane entre 146 mots (*Le Rire*) et 342 (*Deux Sources*), **440 chunks de plus de 400 mots**, maximum 2 279 mots (`1932_2S`).
  - [D] Un paragraphe de 2 000 mots dilue l'embedding dense et pénalise BM25 (normalisation par la longueur). Il dépasse probablement la fenêtre utile du reranker et le rend lent : 8,3 s pour 15 candidats en natif, d'après `src/ml_service/main.py:9-10`.
  - [O] Aucun `max_length` n'est passé au `CrossEncoder` (`reranking.py:66`). [NV] Je n'ai pas mesuré la longueur de troncature effective.
- [O] La structure retenue est œuvre / région (front, body, back) / section (`div`, un seul niveau) / paragraphe (`parser.py:3-6`). `section_path` vaut par exemple « body/De la sélection des images… ». La notion de « texte » au sein des recueils (ES, PM) est résolue à part par `src/works.py` (`TEXTS`).

### 2.4 Métadonnées et identifiants
- [O] Pour chaque chunk, Qdrant stocke `work_id`, `chunk_id`, `section_id`, `section_path`, `paragraph_ids`, `page_start` et `page_end` (`PageRef` : numéro et affichage), ainsi que le texte (`src/indexing/qdrant_index.py:24-33`). Le titre et l'année viennent d'une table à part (`src/works.py`), volontairement absente du payload (`filtering.py:5-10`).
- [O] La page est résolue proprement, y compris les pages non numérotées (« entre les p. 86 et 87 », `parser.py:78-111`). **C'est à conserver.**
- [O] **Identifiants séquentiels** : `{work_id}_p{n}` (`parser.py:229`) et `{work_id}_c{n}` (`chunking.py:53`). Ils sont stables à corpus inchangé, mais **l'insertion ou la suppression d'un seul paragraphe décale tous les identifiants suivants de l'œuvre**. Le `chunk_id` change même à chaque changement de stratégie de découpage (`docs/ingestion.md`). Le `point_id` Qdrant est un UUID5 du `chunk_id` (`qdrant_index.py:36-37`).
  - [D] Aucun identifiant ne dépend du contenu. Le jeu gold, l'historique SQLite et la future ontologie seraient tous invalidés par une correction du corpus. **C'est le premier point à corriger avant de construire un graphe.**
- [O] Doublons : aucune déduplication. [D] Ce n'est pas un problème avec une seule édition par œuvre. Cela le deviendrait si l'on ajoutait d'autres éditions ou d'autres auteurs (médiathèque).
- [O] Les lemmes spaCy sont calculés et stockés (`data/processed/lemmas/`) mais **ne sont utilisés nulle part** (`normalize.py:4-8`).

### 2.5 Reproductibilité, coût et durée de reconstruction
- [O] Le pipeline est déterministe et documenté : `run_ingestion.py` puis `build_index.py [--rebuild]` (`docs/ingestion.md`). Sans `--rebuild`, un changement de découpage laisse des points orphelins (même doc). C'est un piège.
- [O] Les identifiants de point déterministes permettent un upsert idempotent. Le tri secondaire par `chunk_id` rend le classement RRF déterministe (`hybrid.py:133-167`).
- [NV] La durée de reconstruction n'est ni mesurée ni documentée dans le dépôt. [D] Ordre de grandeur : quelques minutes (2 164 passages BGE-M3 sur MPS, plus spaCy `lg` sur ~600 000 mots). À mesurer dans un spike.
- [D] Des facteurs restent non reproductibles : la tête de corpus non épinglée, l'image Qdrant `latest` et le `torch` non épinglé.

---

## 3. Retrieval

### 3.1 Pipeline actuel, pas à pas (`POST /retrieve`, `src/api/main.py:220-276`)
1. Création du tour, et de la conversation si nécessaire, en SQLite (`main.py:239-245`).
2. `candidate_limit = max(top_k, 15)` (`main.py:248`).
3. `filtered_hybrid_search` (`src/retrieval/filtering.py:163+`) :
   - le filtre `work_ids` et la date en mode « publication » sont traduits en filtre Qdrant natif sur `work_id`, appliqué aux deux préchargements ;
   - la date en mode « texte » (recueils ES et PM) est appliquée après le retrieval, sur un ensemble sur-échantillonné ×5, plafonné à 200 (`filtering.py:58-59`).
4. `hybrid_search` (`hybrid.py:104-167`) :
   - dense : BGE-M3 sur la requête brute, 50 candidats ;
   - sparse : requête découpée par `\w+`, en minuscules, racinisée Snowball, puis `Bm25.query_embed` de FastEmbed avec `disable_stemmer=True`, 50 candidats ;
   - côté Qdrant : vecteur sparse avec `Modifier.IDF` (`qdrant_index.py:48-50`) ;
   - fusion `RrfQuery(k=1)`, troncature côté client avec départage par `chunk_id`.
5. `rerank` : `bge-reranker-v2-m3` sur les 15 candidats, tri décroissant (`reranking.py:72-111`).
6. Coupe à `top_k` (3 par défaut, `schemas.py:48` ; l'interface en demande 15, d'après `docs/ROADMAP.md` Sprint 12), puis persistance.

Il n'y a ni reformulation de requête ni expansion, par choix assumé (`hybrid.py:5-16`).

### 3.2 Paramètres et résultats mesurés
- [O] Balayage sur n=10 (`eval/results/eval_hyperparam_sweep_n10_20260816T084507Z.md`) : **le canal dense seul ne trouve pas** le passage attendu dans le top 50 pour Q001, Q003 et Q004, alors que le sparse le classe 1er ou 2e. À l'inverse, le sparse rate Q006 (43e) et Q007 (21e) que le dense trouve.
  - [D] La complémentarité est réelle. Mais la faiblesse du dense sur des requêtes « framées » de type « Quel usage Bergson fait-il de l'image de la boule de neige… » est anormale pour BGE-M3. Trois hypothèses à tester en spike :
    - (a) la dilution due aux paragraphes longs ;
    - (b) le bruit de formulation (« Bergson », « thèse », « image ») ;
    - (c) une troncature côté encodeur.
- [O] Le reranking fait passer le recall@1 de 0,40 à 0,90 et le MRR de 0,61 à 0,90 sur n=10. Q009 reste introuvable (`eval/results/eval_reranking_n10_20260816T122756Z.md`). Ces chiffres sont exploratoires de l'aveu même du rapport.
- [O] Les seuils de « confiance de retrieval » sont posés à la main d'après 3 ou 4 items (`signals.py:66-79`).

### 3.3 Limites prévisibles
- **Recherche lexicale.** Elle existe, sous forme de BM25 sparse. Mais [D] :
  - la liste de mots vides français de FastEmbed est appliquée **après** la racinisation, puisque le texte arrive déjà racinisé. [NV] L'effet n'est pas vérifié : certains mots vides peuvent passer ;
  - il n'y a **pas de recherche exacte de phrase ni de concordance** (« mécanique plaqué sur du vivant » en tant qu'expression), ni de recherche par lemme, alors que les lemmes sont calculés.
- **Questions terminologiques** (« image » dans *Matière et mémoire*, « intuition » avant et après 1903). [D] Aucun moyen de distinguer l'usage technique d'un terme de son usage courant. Le mot « image » apparaît 466 fois dans MM et 234 fois dans ES (mon comptage) ; BM25 et le dense noient le sens technique.
- **Questions relationnelles et multi-œuvres** (« comment Bergson critique-t-il Spencer à travers les œuvres ? »). [D] Un top-k de passages indépendants ne garantit ni la couverture des œuvres ni la diversité. Il n'y a pas de MMR ni de diversification par œuvre, et pas de graphe. Le README reconnaît d'ailleurs cette limite (« Known limitations »).
- **Questions sans réponse.** [D] Le système renvoie toujours k passages. Aucun mécanisme d'abstention au niveau du retrieval n'est mesuré (le palier « très faible » est seulement indicatif).
- **Filtres.** Ils existent par œuvre et par date. Il n'y en a pas par type de section (préface, appendice, conférence), par région ni par « texte » de recueil, sauf indirectement par la date.

---

## 4. Génération et agent

### 4.1 Où le modèle est appelé
| Appel | Fichier | Modèle par défaut | Rôle |
|---|---|---|---|
| Génération | `src/generation/generate.py:166-182` | `ollama_chat/mistral`, repli `mistral/mistral-small-latest` (**API hébergée**) | synthèse citée |
| Juge de chunk | `src/generation/chunk_judge.py:74` | `ollama_chat/mistral-nemo` | étiquette et justification de pertinence |
| Fidélité (RAGAS) | `src/generation/faithfulness.py:191` | `ollama_chat/mistral` | segmentation en affirmations, puis un appel NLI par affirmation |
| Garde-fou | `src/generation/guardrail.py` | même juge, plus règles | `should_auto_expand` |

- [O] **Le repli vers une API hébergée s'active dès que l'appel local échoue** (`generate.py:175-182`), sans demander l'avis de l'utilisateur. [D] Si `MISTRAL_API_KEY` est défini, la question et les extraits partent chez Mistral. C'est contraire à l'objectif « 100 % local » : à désactiver par défaut.
- [O] Latence de la fidélité : 30 à 45 s pour l'extraction et 60 à 120 s pour le NLI, avec 5 chunks (`faithfulness.py:44-56`).

### 4.2 Construction du prompt
[O] Un prompt système fixe (`prompts/generation/system.md`) et un gabarit Jinja2 (`prompts/generation/answer.md`, v2). Le gabarit contient :
- des consignes conditionnées par des signaux : plusieurs œuvres ou une seule, convergence (cosinus moyen ≥ 0,55), confiance du reranker ;
- un exemple de réponse citée ;
- les extraits avec un en-tête `[chunk_id] (work_id — titre (année), texte « … », section, p. X-Y)`.

Les prompts sont versionnés et hashés, et `prompts_used` est persisté à chaque génération (`src/prompts/loader.py`). **C'est une bonne pratique à conserver** pour tracer la provenance.

### 4.3 Production des citations
- [O] Le modèle cite par **identifiant** `[1907_EC_c5]` (`answer.md`, consignes ; motif `CITATION_PATTERN`, `src/generation/prompt.py`). [O] Le contrôle structurel vérifie que les identifiants existent dans la sélection, que les titres ne sont pas inventés et que l'année correspond au titre (`guardrail.py`, `check_structure`, `check_title_fabrication`, `check_title_year_mismatch`).
- [D] **Aucun extrait n'est cité mot pour mot** : on ne peut donc pas vérifier qu'une phrase attribuée figure dans la source. La granularité de citation est le paragraphe entier, jusqu'à 2 279 mots, ce qui est peu « citable ». La cible (« résultat court, identifié et citable ») demande des **spans** : identifiant de paragraphe plus décalages de caractères, ou identifiant de phrase.

### 4.4 Ce qui est couplé à Ollama et Mistral
- [O] Les constantes de modèle, `num_ctx` (`faithfulness.py:223,307`, `chunk_judge.py:70,118`) et les messages d'erreur 503 qui mentionnent Ollama (`main.py:205-217`).
- [O] LiteLLM sert d'abstraction de fournisseur (`generate.py:7-12`) : changer de modèle revient à changer une chaîne. [D] Le couplage vient donc moins du code que des **prompts calibrés pour un 7B** (exemple imposé, consignes très directives) et de la pile RAGAS.

### 4.5 Ce qu'il faut isoler pour MCP
1. Une fonction `search(query, filters, k) -> list[Hit]` **sans effet de bord**, extraite de `/retrieve` (`main.py:247-266`), qui renvoie des spans courts et citables.
2. `read_span(passage_id, start?, end?)` et `neighbors(passage_id)`. Il existe déjà `GET /chunks/{id}/neighbors` (`main.py:496-547`), limité à ±1 paragraphe dans la même section.
3. Un module `store` (lecture des passages par identifiant) qui ne dépend ni de FastAPI ni de SQLite conversationnel.
4. La génération, le juge et la fidélité restent **côté client** (l'agent) ou en option derrière l'API HTTP pour l'interface. Ils ne font pas partie du service de retrieval.

---

## 5. Interface

### 5.1 Stack et fonctionnalités
[O] React 19.2, Vite 8.2, Tailwind 4.3, TanStack Query 5.101, react-router 7.18, react-markdown 10 + remark-gfm (`frontend/package.json`). Servie par nginx en Docker (`frontend/Dockerfile`, `nginx.conf`). Écrans (`frontend/src/App.tsx:33-43`) :
- accueil ;
- présentation ;
- conversation (`/new`, `/c/:id`) ;
- détail d'un chunk avec ses voisins (`/c/:id/turn/:turnId/chunk/:chunkId`) ;
- guide et sources.

Fonctions :
- filtres œuvre et date (`FilterControl`, `retrievalFilter.ts`) ;
- colonne de chunks à inclure ou exclure (`ChunkRail`) ;
- jauge de confiance (`ConfidenceGauge`) ;
- explication à la demande (juge de chunk) ;
- génération et régénération ;
- annotations de fidélité par segment (`SegmentPopover`, `segmentVerdicts.ts`) ;
- citations cliquables (`citationLinkPlugin.ts`) ;
- historique des conversations.

### 5.2 API consommée
[O] `frontend/src/api/client.ts:23,52-113` : `POST /retrieve`, `/generate`, `/confidence-preview`, `/evaluate`, `/judge-chunk`, `/turns/{id}/included-chunks`, `/turns/{id}/neighbor-chunks` ; `GET /turns/{id}`, `/chunks/{id}/neighbors`, `/conversations[/{id}]` ; `PATCH` et `DELETE /conversations/{id}`. La base est `VITE_API_BASE`, fixée au build (`docker-compose.yml`, `args`).

### 5.3 Ce qui peut rester inchangé et ce qu'il faut adapter
- **Inchangé.** Tout le client, si l'API FastAPI existante garde ses contrats. Elle devient une « façade interface » qui appelle le service de retrieval (en processus ou en HTTP) au lieu de Qdrant directement. C'est l'option de moindre risque : zéro changement côté frontend à la phase 3.
- **À adapter ensuite.**
  - Remplacer `lib/works.ts` par un `GET /works` (fin de la duplication).
  - Afficher des spans courts à la place des paragraphes entiers.
  - Rendre `/evaluate` et la jauge facultatifs, car ils dépendent du juge local.
  - Ajouter l'affichage du canal d'origine d'un résultat (bm25, dense, graphe) pour l'ablation visuelle.

### 5.4 Points d'accroche pour un futur mode graphe
- Route : un nouvel écran `/graph` (et `/graph/:entityId`) sous `AppShell`, à côté de `/guide/*` (`App.tsx:34-42`). Depuis `ChunkDetail`, un lien « entités de ce passage » vers le sous-graphe.
- Composants candidats ([NV] licence et état à vérifier au moment du choix) : **Cytoscape.js** (MIT, mûr, mises en page `cose` et `dagre`, bon pour une ontologie typée) ; **Sigma.js + graphology** (MIT, WebGL, adapté à des milliers de nœuds) ; **react-force-graph** (MIT). Pour un schéma d'ontologie de 10 à 20 types et quelques milliers d'instances, Cytoscape.js suffit et s'intègre simplement dans React.
- Format à fournir par le service : `GET /graph/schema` (types, relations, cardinalités) et `GET /graph/subgraph?seed=…&depth=…&status=validated,auto` qui renvoie
  ```json
  {"nodes":[{"id":"concept:duree","type":"Concept","label":"durée","status":"validated","degree":42}],
   "edges":[{"id":"e:123","source":"concept:intuition","target":"concept:duree","type":"porte_sur",
             "status":"auto","confidence":0.86,
             "evidence":[{"passage_id":"PM:…","quote":"…","page":"205"}]}]}
  ```
  Ce format se convertit trivialement en `elements` Cytoscape. Le champ `evidence` permet de cliquer une arête et d'ouvrir le passage dans l'écran `ChunkDetail` existant.

---

## 6. Synthèse : à conserver, à réécrire, à supprimer

| Conserver | Réécrire ou adapter | Supprimer ou archiver (après validation) |
|---|---|---|
| Parseur TEI et résolution des pages (`parser.py`) | **Schéma d'identifiants** : passage stable, empreinte de contenu, table de correspondance | Repli automatique vers l'API Mistral hébergée (`generate.py:155-182`) |
| Granularité paragraphe et respect des sections | Découpage : sous-spans pour les paragraphes de plus de 300 ou 400 mots, filtrage des titres-paragraphes (« I », « II ») | `/evaluate` RAGAS dans le chemin de requête (pile ragas 0.3.9, langchain épinglée) |
| Racinisation Snowball et BM25 sparse, Qdrant hybride, filtres, départage déterministe | `/retrieve` : séparer `search()` (pur) de la création du tour | Machinerie de calibration du juge (`eval/scripts/judge_*`, `calibration_set.py`, `freeze_judge.py`, variantes) : à archiver avec ses rapports |
| Reranker (module découplé) et révisions épinglées | Configuration centralisée (un fichier `config.toml` ou `settings.py`) | Seuils de confiance posés à la main (`signals.py`), à remplacer par des seuils mesurés sur le nouveau jeu |
| `src/works.py` (métadonnées œuvre et texte) | Métadonnées d'édition corrigées (EDIC, *Rire*), corpus épinglé sur un commit | Fichiers de lemmes, si le graphe lexical ne les utilise pas |
| Prompts versionnés et `prompts_used` | Jeu gold : YAML, 40 questions, types variés (voir `04-evaluation.md`) | |
| `eval/scripts/metrics.py` (recall@k, MRR, ventilations) | `lib/works.ts`, remplacé par `GET /works` | |
| `check_structure` (validité des identifiants cités) | Docstrings périmées (k RRF, « ~900 chunks », « hiérarchique ») | |
| Interface entière, persistance des conversations, CI | | |
