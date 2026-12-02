# 03 — Plan de refonte

Objectif : faire de Bergson-RAG le **banc d'essai du moteur de retrieval** de la médiathèque personnelle. Le service est local, il est le seul écrivain de l'index, il expose MCP et HTTP, et il ne dépend plus d'un LLM pour fonctionner. Chaque phase se termine par un **rejeu du jeu de questions** (`04-evaluation.md`), comparé à la phase précédente.

L'effort est exprimé en jours-personne de travail concentré ; [D] il faut le multiplier par environ 2 en temps partiel. Ce sont des ordres de grandeur, pas des engagements.

## Vue d'ensemble

| # | Phase | Effort | Dépend de | Gain mesuré |
|---|---|---|---|---|
| 0 | Spikes de faisabilité S1 à S7 | 6 à 9 j | — | décisions documentées |
| 1 | Socle d'évaluation et ligne de base | 3 à 4 j | S7 | ligne de base chiffrée sur 30 à 40 questions |
| 2 | Corpus comme source de vérité, identifiants stables | 4 à 6 j | 1 | ∆ = 0 attendu (non-régression), index reconstructible |
| 3 | Service de retrieval et interface `Store` | 4 à 6 j | 2, S1 | ∆ = 0 ; interface inchangée ; latence mesurée |
| 4 | Serveur MCP et traces | 3 à 4 j | 3, S5 | outils utilisables par 2 clients ; traces |
| 5 | Améliorations du retrieval textuel | 4 à 8 j | 4 | ∆ recall@10 et nDCG@10 sur `semantique`, `exacte`, `terminologique` |
| 6 | Ontologie : schéma, extraction, revue | 8 à 12 j | 2, S4, validation de `02` | taux auto, précision par audit |
| 7 | Canal graphe (`associate`) | 4 à 6 j | 6, S1 | ∆ sur `relationnelle` et `multi_oeuvres` |
| 8 | Interface : mode graphe, file de revue, monitoring | 5 à 8 j | 4, 7 | utilisable ; revue par lots |
| 9 | Nettoyage et désengagement du LLM local | 2 à 3 j | 4 | dépendances réduites, CI plus rapide |

---

## Phase 0 — Spikes (avant tout engagement)

Chaque spike vit dans une branche `exp/…` et **ne touche pas `main`**. Il produit une note de 1 à 2 pages dans `docs/spikes/`, avec un verdict et des chiffres.

| Spike | Question | Protocole | Critère de réussite | Effort |
|---|---|---|---|---|
| **S1. Store : LadybugDB ou repli** | LadybugDB (fork de Kuzu) couvre-t-il FTS en français, vecteurs filtrés et PPR, de façon stable ? | Charger 2 164 passages, 2 000 nœuds factices et 10 000 arêtes. Tester : FTS avec racinisation française ([NV] options de l'extension FTS) ; HNSW avec filtre sur une propriété (œuvre, date) ; PPR natif, sinon PPR externe ; reconstruction complète. **Comparer** à (a) **Qdrant actuel, plus graphe en SQLite et PPR NetworkX ou igraph en mémoire**, et (b) SQLite FTS5 + sqlite-vec + graphe SQLite. | Retenir LadybugDB **seulement si** : (1) FTS français au moins égal à BM25-Snowball actuel sur les 12 items (recall@10) ; (2) recherche vectorielle filtrée exacte (pas de perte de rappel sous filtre) ; (3) reconstruction en moins de 10 min ; (4) le projet a eu une release dans les 3 derniers mois, a une licence MIT confirmée et au moins 2 contributeurs actifs. Sinon, garder Qdrant derrière `Store`. | 2 à 3 j |
| **S2. BM25 en français** | Racines Snowball, lemmes spaCy ou tokenisation brute ? Effet des mots vides après racinisation ? | Trois index sparse sur les 12 items actuels plus 10 nouvelles questions de type `exacte` ; recherche de phrase exacte (FTS5 ou index de n-grammes) | Choisir la variante au meilleur recall@10 ; écart signalé seulement s'il dépasse 2 items | 1 j |
| **S3. Recherche dense** | Pourquoi BGE-M3 rate-t-il Q001, Q003 et Q004 (`eval_hyperparam_sweep_n10…md`) ? Les spans courts aident-ils ? Qwen3-Embedding fait-il mieux ? | Re-encoder en spans de 120 à 200 mots (fenêtre glissante dans le paragraphe) ; requête brute ou débarrassée de « Bergson / thèse / image » ; BGE-M3 contre Qwen3-Embedding-0.6B ([NV] licence, poids local) | Le dense seul trouve au moins 8 des 12 items dans son top 10 avec la meilleure variante ; temps d'encodage du corpus mesuré | 1 à 1,5 j |
| **S4. Extraction d'entités et de relations** | Quel taux d'acceptation automatique, et avec quelle précision, pour Mistral 7B, un modèle local plus grand et un agent externe ? | 40 passages d'au moins 5 œuvres, choisis pour contenir les cas du tableau du §7 de `02` ; prompt à sortie structurée ; règles du §5.1 de `02` ; vous relisez 100 % des instances | Pour au moins un modèle acceptable pour vous : **JSON valide ≥ 98 %**, **précision des instances « auto » ≥ 0,90**, **taux auto ≥ 40 %**, polarité correcte sur les pièges (ES p. 117) | 1,5 à 2 j, dont 3 à 4 h de relecture |
| **S5. Exposition MCP** | Le SDK Python MCP officiel ([NV] version) fonctionne-t-il en stdio et en HTTP « streamable » avec les clients visés ? | Serveur jouet `search` et `read_span` ; tests avec Claude Desktop ou Claude Code (stdio), OpenCode et un modèle Ollama (stdio), ChatGPT ([NV] : exige a priori un serveur distant joignable en HTTPS, donc un tunnel, ce qui entre en tension avec le « 100 % local ») | Au moins 2 clients appellent les 2 outils et citent un `passage_id` renvoyé ; réponse lisible par un modèle local de 7 à 8 milliards de paramètres (outils peu nombreux, schémas simples) | 1 j |
| **S6. PPR / HippoRAG** | La propagation sur le graphe apporte-t-elle quelque chose sur un graphe minimal ? | Graphe construit **sans LLM** (cooccurrence de Termes et `mentionne`) ; PPR amorcé par les entités de la requête ; mesure sur 6 questions `relationnelle` et `multi_oeuvres` | Gain de couverture des œuvres@10 d'au moins 1 item sur 6 sans perte de recall@10 sur le reste. Sinon le canal graphe est repoussé après la phase 6. | 1 j |
| **S7. Outil d'évaluation** | Script maison avec ranx, ou outil tiers ? | Porter `metrics.py` sur ranx (nDCG, tests appariés) ; essayer Phoenix ou promptfoo une demi-journée chacun | Rejeu complet en moins de 5 min, sortie Markdown et SQLite, aucun appel réseau | ½ à 1 j |

**Livrable vérifiable** : 7 notes de spike et une décision d'architecture (`docs/adr/0001-store.md`). **Risque** : un spike S1 trop long ; le limiter à 3 jours et trancher pour le repli si ce n'est pas concluant.

---

## Phase 1 — Socle d'évaluation et ligne de base
- **Objectif** : disposer d'une mesure fiable avant de changer quoi que ce soit.
- **Tâches** :
  1. Corriger Q011 et convertir le CSV en `eval/questions.yaml` (gabarit du §4 de `04`).
  2. Vous rédigez 18 à 28 questions supplémentaires selon les quotas du §3.2 de `04`.
  3. Construire le pool des top 10 de `bm25`, `dense`, `rrf` et `rrf+rerank`, puis vous posez les jugements gradués.
  4. Écrire `eval/run_retrieval.py` (ranx), avec `eval_runs` et `eval_items` en SQLite et un rapport Markdown.
  5. Lancer la ligne de base des 4 configurations.
- **Livrable** : `eval/questions.yaml` (≥ 30 questions), rapport `eval/results/baseline_*.md`.
- **Critère de réussite** : rejeu déterministe (deux exécutions identiques), en moins de 5 min, sans réseau.
- **Risques** : le temps d'annotation, qui est le vrai goulet d'étranglement ; on peut démarrer à 30 questions.
- **Effort** : 3 à 4 j, dont 1,5 à 2 j pour vous.

## Phase 2 — Corpus comme source de vérité, identifiants stables
- **Objectif** : une base reconstructible et des identifiants qui résistent aux corrections du corpus.
- **Tâches** :
  1. Épingler le commit du corpus (`fetch_corpus.sh`), puis stocker chaque fichier source par empreinte : `store/raw/sha256/<hash>.xml` et un manifeste `sources.yaml` (URL, commit, licence, édition, fac-similé).
  2. Exporter en **Markdown et YAML** : un fichier par œuvre ou par texte, avec un front-matter (œuvre, édition, date de première publication, date de l'édition source, licence) et chaque paragraphe précédé d'un ancre `{#p:<id>}` et de sa page.
  3. Schéma d'identifiant :
     - `passage_id = <oeuvre>/<section_ord>/<para_ord>` sert de clé de lecture ;
     - `content_sha = sha256(texte normalisé)[:12]` détecte les changements ;
     - une table `id_history` relie les anciens identifiants aux nouveaux par alignement de contenu (même empreinte, ou distance minimale).
     Les identifiants actuels `_p{n}` et `_c{n}` sont repris dans `legacy_ids`.
  4. Corriger les métadonnées d'édition (EDIC, *Le Rire*) et ajouter l'édition source et l'édition de pagination.
  5. Filtrer les paragraphes qui ne contiennent qu'un titre (« I », « II »).
  6. Construire l'index **dérivé uniquement** de ces fichiers : `make index` reconstruit tout depuis zéro.
- **Livrable** : `corpus/` (Markdown et YAML), `store/raw/`, `make index`, migration du jeu de questions vers les nouveaux identifiants.
- **Critère de réussite** :
  - deux reconstructions donnent un index au contenu identique (même liste d'identifiants et d'empreintes) ;
  - rejeu de phase 1 avec ∆ recall@10 = 0 ± 1 item ;
  - durée de reconstruction mesurée et documentée.
- **Risques** : l'alignement des anciens identifiants (historique SQLite, jeu de questions) ; écrire un script de migration testé.
- **Dépendances** : phase 1. Licence du corpus clarifiée (question Q1 de `05`) si vous voulez le versionner dans ce dépôt.
- **Effort** : 4 à 6 j.

## Phase 3 — Service de retrieval et interface `Store`
- **Objectif** : un paquet `bergson_retrieval` (puis `mediatheque_retrieval`) sans FastAPI ni SQLite conversationnel.
- **Tâches** :
  1. Définir `Store` (Protocol) : `upsert_passages`, `search_lexical`, `search_dense`, `get(passage_id)`, `neighbors`, puis plus tard `graph_*`. Première implémentation : `QdrantStore` (code actuel de `hybrid.py` et `filtering.py`), ou le store retenu par S1.
  2. `search(query, filters, k, channels)` est **pur** : il renvoie des `Hit` contenant `passage_id`, un **span court** (phrase ou fenêtre de 40 à 80 mots autour du meilleur score), la page, l'œuvre, l'édition, les canaux et les scores.
  3. `read_span(passage_id, start, end)` et `neighbors(passage_id, before, after)`.
  4. Exposer une API HTTP locale `/v1/search`, `/v1/read_span`, `/v1/neighbors`, `/v1/works`.
  5. L'API FastAPI existante (`/retrieve`, etc.) **délègue** à ce service. Elle conserve la création de tours et la persistance, et **l'interface ne change pas**.
  6. Centraliser la configuration (`config.toml`) et désactiver le repli vers l'API hébergée (`generate.py:155-182`).
- **Livrable** : paquet et tests ; API `/v1` ; interface fonctionnelle à l'identique.
- **Critère de réussite** :
  - rejeu avec ∆ = 0 ± 1 item ;
  - tests vitest et pytest au vert ;
  - `search` p95 < 1,5 s en local sur la machine de développement, reranker compris ([D] le chiffre de 8,3 s pour 15 candidats impose la phase 5 ou une coupe de longueur dès cette phase).
- **Risques** : la régression silencieuse de l'interface (la couvrir par les tests d'intégration existants) ; la latence du reranker.
- **Effort** : 4 à 6 j.

## Phase 4 — Serveur MCP et traces
- **Objectif** : brancher l'agent de votre choix.
- **Tâches** :
  1. Serveur MCP (SDK retenu en S5) en stdio, et en HTTP local en option. Outils : `search`, `read_span`, `neighbors`, `list_works`. Descriptions courtes, schémas simples, résultats bornés (k ≤ 10, spans ≤ 80 mots), chaque résultat avec une chaîne de citation prête à l'emploi (« EC, éd. Alcan 1907, chap. I, p. 42 »).
  2. Table `tool_calls` et spans OTel (§5 de `04`), avec un `client` identifié.
  3. Un rejeu d'évaluation via le client MCP, pour vérifier la parité avec l'appel direct.
- **Livrable** : `bergson-mcp` documenté (configuration pour Claude Desktop et OpenCode), `service.db`.
- **Critère de réussite** :
  - 2 clients au moins fonctionnent ;
  - le rejeu via MCP donne les mêmes classements que l'appel direct ;
  - 100 % des appels sont tracés, avec la latence par étape.
- **Risques** : une compatibilité client changeante ; les petits modèles locaux qui appellent mal les outils (garder 3 ou 4 outils au maximum).
- **Effort** : 3 à 4 j.

## Phase 5 — Améliorations du retrieval textuel
- **Objectif** : profiter des conclusions de S2 et S3.
- **Tâches** (une à la fois, chacune mesurée) :
  1. Indexation en spans (enfants) avec paragraphe parent pour la lecture.
  2. Variante BM25 retenue, plus une recherche de phrase exacte.
  3. Embedding retenu.
  4. `max_length` et coupe du reranker.
  5. Diversification par œuvre (MMR ou quota) pour `multi_oeuvres`.
  6. Seuil d'abstention calibré sur `sans_reponse`.
  7. Filtres par type de section et par texte de recueil.
- **Livrable** : un rapport d'ablation par tâche.
- **Critère de réussite** : gain d'au moins 2 items de recall@10, ou d'au moins 0,05 de nDCG@10, sur les types visés, sans perte supérieure à 1 item ailleurs ; latence p95 dans la cible.
- **Risques** : le surapprentissage sur 40 questions ; garder 10 questions « gelées » non consultées pendant le réglage.
- **Effort** : 4 à 8 j.

## Phase 6 — Ontologie : schéma, extraction, revue
- **Objectif** : un graphe attesté par extraits, avec validation graduée (`02-ontologie-proposition.md`).
- **Tâches** :
  1. Vous validez le schéma v1.
  2. Gazetiers (personnes, œuvres) et pré-annotation sans LLM (`mentionne`, Termes).
  3. Pipeline d'extraction avec le modèle retenu en S4 ; règles automatiques ; statuts.
  4. Stockage `knowledge/` (YAML et JSONL), patchs, reconstruction dans le `Store`.
  5. File de revue : API `/v1/review`, et outil MCP `propose_relations` en option.
  6. Audit par échantillon et tableau de précision.
  7. Démarrer sur **2 œuvres** (EC et PM, riches en doctrines et en personnes), puis étendre.
- **Livrable** : `knowledge/` pour 2 œuvres ; rapport de précision ; seuils ajustés.
- **Critère de réussite** :
  - précision des instances « auto » ≥ 0,90 (borne basse de Wilson ≥ 0,85) sur l'audit ;
  - aucune relation sans extrait mot pour mot ;
  - file de revue de 300 éléments au plus pour 2 œuvres, ce qui correspond à votre budget de revue (question Q5 de `05`).
- **Risques** : le coût de revue, la polarité, le temps d'extraction local (à mesurer en S4).
- **Effort** : 8 à 12 j, dont 1 à 2 j de revue pour vous.

## Phase 7 — Canal graphe : `associate`
- **Objectif** : répondre aux questions relationnelles et multi-œuvres.
- **Tâches** :
  1. `associate(query | entity_ids, k)` : entités amorces (correspondance avec les alias), PPR sur le graphe des relations `auto` et `valide` (les « suggéré » pèsent moins), retour des **passages** porteurs des arêtes avec leurs extraits.
  2. Fusion optionnelle avec `search` (RRF à 3 canaux).
  3. `neighbors` étendu aux voisins dans le graphe.
- **Livrable** : outil MCP `associate` et rapport d'ablation `+graphe`.
- **Critère de réussite** : gain d'au moins 2 items sur 12 en couverture des œuvres@10 et en recall@10 pour `relationnelle` et `multi_oeuvres`, sans perte sur les autres types.
- **Risques** : un graphe trop clairsemé ; dans ce cas, étendre à d'autres œuvres avant de conclure.
- **Effort** : 4 à 6 j.

## Phase 8 — Interface
- **Objectif** : interface existante enrichie, sans changer de stack.
- **Tâches** :
  1. `GET /works` à la place de `lib/works.ts`.
  2. Affichage des spans et des canaux.
  3. Route `/graph` (Cytoscape.js, format du §5.4 de `01`).
  4. Route `/review` pour la revue par lots.
  5. Route `/monitoring`.
  6. Génération facultative, configurable vers un modèle au choix.
- **Livrable** : écrans testés (vitest).
- **Critère de réussite** :
  - un lot de 20 éléments se revoit en 10 min ou moins ;
  - le sous-graphe d'un concept s'affiche en moins d'1 s pour 200 nœuds ;
  - les tests existants restent verts.
- **Effort** : 5 à 8 j.

## Phase 9 — Nettoyage et désengagement du LLM local
- **Tâches** :
  1. Archiver la calibration du juge (`eval/scripts/judge_*` et associés) dans `archive/` avec un README.
  2. Retirer RAGAS et LangChain des dépendances si `/evaluate` devient facultatif ; sinon les isoler dans un extra `[eval-llm]`.
  3. Supprimer les seuils posés à la main.
  4. Mettre à jour README et ROADMAP.
- **Critère de réussite** : `uv sync` sans ragas ni langchain par défaut ; CI plus rapide ; rejeu inchangé.
- **Effort** : 2 à 3 j.

---

## Risques transverses
1. **Identifiants instables** : la phase 2 doit précéder toute ontologie.
2. **Capacité du modèle d'extraction** : la mesurer en S4 ; repli possible sur l'agent externe et la file de revue.
3. **Budget d'annotation et de revue** : c'est le principal goulot ; le dimensionner dès maintenant (Q5 de `05`).
4. **Écart d'édition entre texte et pagination** (`01` §2.1) : les citations de page peuvent être fausses pour certaines œuvres ; à contrôler sur un échantillon en phase 2.
5. **Dette documentaire** : les docstrings narratives se périment ; adopter des ADR courts et des docstrings factuelles pour le nouveau code.
