# 02 — Proposition d'ontologie pour un corpus philosophique

Statut : **proposition à valider** (étape (a) de la politique graduée). Rien n'est construit.
Échantillon lu : extraits des huit œuvres, repérés par comptage de termes et de noms propres sur `data/processed/chunks/*.json`, puis lus en contexte. Toutes les citations ci-dessous sont copiées mot pour mot des chunks indexés ; la page est celle du `PageRef` du chunk (pagination des fac-similés, voir `01-audit.md` §2.1).

---

## 1. Principes

1. **Le passage est l'ancre, pas une entité sémantique.** Toute assertion du graphe pointe vers au moins un `Passage` (span de texte : passage stable et décalages). Le graphe ne contient aucune connaissance qui ne soit pas rattachable au texte.
2. **On distingue ce que dit le texte de ce qu'on en interprète.** Deux niveaux de relation :
   - *attestée* : un extrait la porte explicitement ;
   - *suggérée* : elle est inférée par rapprochement. Elle ne sert jamais de preuve (règle (e)).
3. **Le noyau est petit** : 8 types d'entités et 9 relations. Il est ouvert à l'évolution par versionnage du schéma (`schema_version`) ; une règle d'évolution est donnée au §6.
4. **On ne réifie pas l'interprétation de Bergson par la tradition.** Le graphe dit « dans PM p. 177, Bergson attribue à Zénon la naissance de la métaphysique », pas « Zénon a fondé la métaphysique ».

---

## 2. Types d'entités

Pour chaque type : sa justification par le corpus et les questions qu'il permet.

### 2.1 Types retenus

| Type | Définition | Justification (passages) | Questions rendues possibles |
|---|---|---|---|
| **Œuvre** | Ouvrage de Bergson, ou **Texte** (sous-type) d'un recueil, avec édition, date et pagination | ES et PM sont des recueils de textes datés individuellement, déjà modélisés par `src/works.py` (`TEXTS`). Bergson renvoie à ses propres œuvres. | « Dans quels textes antérieurs à 1907 apparaît X ? » |
| **Personne** (au lieu d'« Auteur ») | Philosophe, savant ou écrivain *mentionné* | Comptage d'occurrences : Ravaisson 93 (PM), Aristote 81, Kant 72, Einstein 57 (DS), Platon 42, James 41, Descartes 38, Lorentz 35, Berkeley 35, Spinoza 28, Spencer 25, Zénon 24… | « Que dit Bergson de Spencer ? », « Quels savants dans DS ? » |
| **Concept** | Notion que Bergson thématise, au sens philosophique (pas le mot) | Occurrences : durée 687, intuition 296, souvenir pur 37, perception pure 45, fonction fabulatrice 24. PM p. 205 : « Nous appelons ici intuition la sympathie par laquelle on se transporte à l'intérieur d'un objet pour coïncider avec ce qu'il a d'unique et par conséquent d'inexprimable. » | « Où Bergson définit-il l'intuition ? », « Quels concepts dans MM ? » |
| **Terme** | Forme lexicale (lemme ou expression figée) qui exprime un ou plusieurs concepts | « image » : 466 occurrences dans MM, au sens technique de la théorie des images, contre un usage courant ailleurs. « élan vital » n'apparaît que 2 fois dans EC, qui dit surtout « élan originel de la vie » (EC p. 95). | Questions terminologiques : « quand l'expression "élan vital" apparaît-elle ? », « sens de "image" dans MM ». Ce type évite de fusionner mot et concept. |
| **Distinction** | Couple ou triplet de concepts que Bergson oppose ou différencie explicitement. **Nouveau type, à la place d'« Organisation ».** | EDIC p. 122 : « la distinction que nous avons établie plus haut entre la multiplicité de juxtaposition et la multiplicité de fusion ou de pénétration mutuelle ». 2S p. 287 : « distinguer profondément, dans le domaine social, le clos de l'ouvert ». Aussi : intelligence et instinct (EC), religion statique et dynamique (2S, 12 et 9 occ.). | « Quelles grandes distinctions par œuvre ? », « Durée et espace : où la distinction apparaît-elle ? » C'est la structure argumentative dominante chez Bergson. |
| **Doctrine** (« courant ou école ») | Position théorique nommée que Bergson discute | EC p. 40 : « Le mécanisme radical implique une métaphysique où la totalité du réel est posée en bloc, dans l'éternité… » ; EC p. 42 : « Mais le finalisme radical nous paraît tout aussi inacceptable, et pour la même raison. » ; pragmatisme de James (PM p. 267) ; associationnisme ; relativité (DS). | « Quelles doctrines Bergson renvoie-t-il dos à dos ? » |
| **Thèse** | Proposition attribuée à quelqu'un (Bergson ou un autre), formulée en une phrase normalisée | EC p. 165 : l'illusion de Spencer, « qui a cru que l'intelligence était suffisamment expliquée quand on la ramenait à l'empreinte laissée en nous par les caractères généraux de la matière ». | « Quelle thèse Bergson attribue-t-il à Spencer et comment la réfute-t-il ? » |
| **Image** (au lieu d'« Événement ») | Exemple, métaphore ou image récurrente qui *illustre* un concept ou une thèse | Le jeu gold actuel en est rempli : boule de neige (Q001), morceau de sucre (Q002), manteau accroché à un clou (Q008), chevauchée du vivant (Q009), gerbe (Q012). Le Rire p. 28 : « Du mécanique plaqué sur du vivant, voilà une croix où il faut s'arrêter, image centrale d'où l'imagination rayonne ». EC p. 329 : la « bande cinématographique ». | « Quelle thèse illustre l'image du sucre ? », « Les images récurrentes d'une œuvre à l'autre ». C'est la classe de questions que le README classe aujourd'hui « hors de portée ». |

### 2.2 Types écartés ou différés
- **Organisation, Événement** : écartés. Presque aucune occurrence utile ; les rares cas (une Académie, une guerre dans 2S) peuvent être de simples mentions sans type dédié.
- **Problème** : **différé, fusionné provisoirement dans Thèse et Concept**. Le type est séduisant : Bergson thématise les *faux problèmes* (le possible, le néant, le désordre, avec 67 occurrences de « néant » et 52 de « désordre »), et EDIC pose « le problème de la liberté ». Mais la frontière entre Problème et Concept est floue pour un extracteur. Proposition : un attribut `role: probleme | faux_probleme` sur Concept, promu en type si l'échantillon de revue montre qu'il est discriminant.
- **Argument** : fusionné dans Thèse, car un extracteur distingue mal argument et thèse. On peut le relier par `appuie` dans une v2.

---

## 3. Relations

Chaque relation est **orientée**, typée par ses domaines, et porte les métadonnées de provenance du §4.

### 3.1 Relations retenues (9)

| Relation | Domaine → portée | Exemple réel tiré du corpus | Mode d'extraction |
|---|---|---|---|
| `definit` | Passage → Concept | PM p. 205 « Nous appelons ici intuition la sympathie… » → `concept:intuition` | Règles lexicales (« nous appelons », « entendons par », « c'est-à-dire ») plus LLM ; souvent explicite, donc bon candidat à « auto » |
| `exprime` | Terme → Concept | « élan originel de la vie » (EC p. 95) → `concept:elan_vital` | Gazetier et lemmes ; **jamais auto** quand un terme a plusieurs sens |
| `pole_de` | Concept → Distinction | `multiplicité de juxtaposition` et `multiplicité de fusion` → `dist:multiplicites` (EDIC p. 122) | LLM ; « distinction », « distinguer », « opposer » comme indices |
| `critique` | Œuvre, Passage ou Thèse de Bergson → Doctrine, Thèse ou Personne | EC p. 42 « le finalisme radical nous paraît tout aussi inacceptable » → `doctrine:finalisme_radical` ; EC p. 165 « dupes d'une illusion comme celle de Spencer » → `these:spencer_intelligence_empreinte` | LLM ; **polarité sensible** (voir §7) |
| `attribue_a` | Thèse → Personne ou Doctrine | `these:spencer_intelligence_empreinte` → `personne:spencer` | LLM, plus résolution d'entité |
| `illustre` | Image → Concept ou Thèse | `image:mecanique_plaque` → `these:comique_raideur` (Le Rire p. 28) ; `image:cinematographe` → `concept:mecanisme_cinematographique_pensee` (EC p. 329) | LLM ; la section de rattachement aide (titre « Le mécanisme cinématographique de la pensée… ») |
| `implique` (au lieu de `presuppose`) | Doctrine, Thèse ou Concept → Thèse ou Concept | EC p. 40 « Le mécanisme radical implique une métaphysique où la totalité du réel est posée en bloc » | LLM, **seulement sur marqueur explicite** (« implique », « suppose », « présuppose ») ; sinon « suggéré » |
| `mentionne` | Passage → Personne, Œuvre ou Doctrine | PM p. 177 « La métaphysique est née, en effet, des arguments de Zénon d'Élée… » → `personne:zenon_elee` | Sans LLM : NER spaCy et gazetier. Attribut `mode: citation | mention | discussion` |
| `reprend` | Passage → Passage (autre œuvre) | Renvois de Bergson à ses ouvrages antérieurs (« dans un travail antérieur », « notre Essai ») | Règles et LLM ; contrôle anachronique : la cible doit être antérieure |

### 3.2 Relations écartées et pourquoi
- `s_oppose_a` : symétrique et vague. Elle est couverte par `Distinction` quand l'opposition est conceptuelle, et par `critique` quand elle vient de Bergson.
- `distingue_de` : remplacée par le nœud `Distinction` et la relation `pole_de`. La distinction a ainsi sa propre provenance et peut avoir plus de deux pôles (souvenir pur, image-souvenir, perception dans MM).
- `cite` : fusionnée dans `mentionne` (attribut `mode`). Les citations ne sont pas balisées dans le TEI (`01-audit.md` §2.2), donc la distinction ne serait pas fiable.
- `influence` : écartée. C'est une relation d'historiographie, rarement attestée dans le texte et très exposée à l'anachronisme d'interprétation. Elle peut exister au statut « suggéré » mais n'apporte rien au retrieval.
- `etend` : écartée, faute de critère distinctif par rapport à `reprend` et `implique`.
- `evolue_vers` (même concept d'une œuvre à l'autre) : **remplacée par une construction**, et non par une relation extraite. Chaque Concept a des `occurrences` (Passages typés `definit`, `mentionne` ou usage) datées par l'Œuvre ou le Texte. L'évolution se **lit** en ordonnant ces occurrences par date ; elle n'est pas affirmée par le graphe. Une note « évolution » rédigée par l'utilisateur ou par l'agent peut y être attachée, au statut « suggéré ».

---

## 4. Métadonnées portées par chaque relation (et chaque entité)

```yaml
id: rel:01J…                 # ULID stable
type: critique
source: these:bergson_finalisme_inacceptable
target: doctrine:finalisme_radical
evidence:                    # au moins un pour être « attestée »
  - passage_id: EC.1907.s1.p52        # identifiant stable (voir 03-plan, phase 2)
    span: [0, 74]                     # décalages dans le texte normalisé du passage
    quote: "Mais le finalisme radical nous paraît tout aussi inacceptable, et pour la même raison."
    quote_sha256: …                   # empreinte de l'extrait normalisé
    page: "42"
status: auto                 # suggere | auto | en_revue | valide | rejete
confidence: 0.87             # voir §5.2
extraction:
  run_id: ext-2026-12-03-001
  model: <modèle>            # chaîne LiteLLM
  prompt: {id: extract.relations, version: v1, hash: …}
  rules: [R-QUOTE-EXACT, R-TYPES, R-ENTITY-UNIQUE, R-EXPLICIT-CUE]
created_at: 2026-12-03T10:00:00Z
reviewed: {by: null, at: null, decision: null}
schema_version: 1
```

Stockage : un fichier YAML par entité et un fichier JSONL par lot de relations, sous `knowledge/`. C'est la source de vérité versionnée par git ; l'index graphe est dérivé (voir `03-plan.md`).

---

## 5. Politique de validation graduée

### 5.1 Étapes
- **(a) Schéma.** Vous validez ce document : types, relations, domaines, règles. Toute évolution ultérieure du schéma passe par une PR qui incrémente `schema_version` (§6).
- **(b) Acceptation automatique.** Le statut est « auto » si **toutes** les conditions suivantes sont réunies :

  | Règle | Vérification |
  |---|---|
  | R-QUOTE-EXACT | L'extrait figure **mot pour mot** dans le passage, après une normalisation réversible : apostrophes `’`→`'`, guillemets `« »`→`"`, espaces multiples→1, NFC. La recherche se fait en sous-chaîne exacte, pas en flou. |
  | R-QUOTE-LEN | L'extrait fait de 8 à 60 mots (assez pour porter la relation, assez court pour être citable) |
  | R-TYPES | Source et cible respectent les domaines du schéma |
  | R-ENTITY-UNIQUE | Chaque extrémité se résout vers **un seul** identifiant canonique (§5.3) |
  | R-SUPPORT | Soit (i) l'extrait contient un **indice explicite** propre au type de relation (liste versionnée : `definit` = « nous appelons / entendons par / c'est-à-dire / se définit », `critique` = « illusion / erreur / inacceptable / on a eu tort », `implique` = « implique / suppose / présuppose », `pole_de` = « distinction / distinguer / opposer »…) ; soit (ii) la relation est extraite indépendamment dans au moins 2 passages distincts |
  | R-SELF-CONSISTENCY | La même relation sort dans au moins 2 des 3 extractions (échantillonnages ou formulations de prompt différents) |
  | R-NO-CONFLICT | Pas de contradiction avec une relation au statut « valide » (§5.4) |

- **(c) File de revue** (« en_revue »). Elle reçoit :
  - les cas ambigus (plusieurs candidats d'entité) ;
  - les relations sans indice explicite et attestées par un seul passage ;
  - les confiances entre 0,5 et 0,8 ;
  - toute contradiction avec une relation validée ;
  - toute relation `critique` dont la polarité diverge entre extractions ;
  - toute nouvelle entité de type Concept ou Doctrine.

  Elle est **présentée par lots de 20**, triés par **impact**, c'est-à-dire le nombre de passages et de requêtes du jeu d'évaluation que la décision touche : degré de l'entité multiplié par la fréquence dans les traces de recherche. Les décisions possibles sont : accepter, rejeter, corriger le type, fusionner l'entité, et « appliquer à toutes les instances similaires » (voir 5.5).
- **(d) Audit par échantillon.** Après chaque lot d'extraction, on tire **au hasard** des instances « auto » : 5 %, avec au minimum 30 par type de relation. On calcule la précision avec un intervalle de Wilson à 95 %.
  - Si la borne basse est sous 0,85 pour un type, on relève le seuil de confiance de ce type de 0,05, ou on le bascule en « revue obligatoire ».
  - Si la borne basse dépasse 0,95 sur deux audits consécutifs, l'audit de ce type passe à 2 %.
- **(e) Usage comme preuve.** Seules les relations ayant au moins un `evidence` avec R-QUOTE-EXACT vérifié et un statut `auto` ou `valide` peuvent apparaître dans les résultats de `associate` comme **justification**. Les relations « suggéré » peuvent orienter l'exploration (propagation sur le graphe, avec un poids réduit) mais ne sont jamais renvoyées comme preuve. L'outil MCP renvoie l'extrait, pas la relation seule.

### 5.2 Calcul de la confiance (proposition à calibrer)
`confidence = 0,4·s_coh + 0,3·s_indice + 0,2·s_multi + 0,1·s_resol`, où :
- `s_coh` est la fraction d'extractions concordantes (0, 1/3, 2/3 ou 1) ;
- `s_indice` vaut 1 si un indice explicite est présent ;
- `s_multi` vaut min(1, nombre de passages / 3) ;
- `s_resol` est la marge du meilleur candidat d'entité sur le deuxième.

Seuils de départ : **auto ≥ 0,80**, revue entre 0,50 et 0,80, rejet sous 0,50 (conservé avec le statut « rejeté » pour l'audit). Ce sont des valeurs de départ arbitraires, que l'étape (d) ajuste.

### 5.3 Résolution d'entités
- **Identifiant canonique** : un slug typé (`personne:zenon_elee`, `oeuvre:EC`, `concept:souvenir_pur`) avec une liste `aliases` versionnée dans le YAML de l'entité.
- **Personnes.** Forme pleine, forme courte et forme avec qualificatif : « Zénon d'Élée » / « Zénon », « William James » / « James ». Un homonyme au sein du corpus (deux « James », deux « Mill ») envoie toutes les instances en revue. Une résolution utilisant uniquement le nom de famille n'est automatique que si l'alias est **unique** dans le gazetier.
- **Œuvres.** Titres complets, abrégés et variantes : « Essai sur les données immédiates de la conscience », « Essai », « Données immédiates » ; « L'Évolution créatrice », « Évolution créatrice ». Les auto-renvois (« notre Essai », « dans un travail antérieur ») se résolvent avec une **contrainte chronologique** : la cible est antérieure à l'œuvre courante, et l'ambiguïté envoie en revue. Plusieurs éditions sont représentées par *une* entité Œuvre et *n* entités `Edition` (attribut, ou sous-type plus tard pour la médiathèque) ; les passages pointent vers l'édition.
- **Concepts.**
  - Les variantes flexionnelles (« souvenir pur » / « souvenirs purs ») sont rattachées par lemme, automatiquement.
  - Deux Concepts distincts **ne sont jamais fusionnés automatiquement** : « mémoire pure » et « souvenir pur », ou « élan vital » et « élan originel de la vie », sont proches mais doivent être tranchés par vous.
  - Un Terme polysémique (« image », « intuition », « possible ») est rattaché par passage, jamais globalement.

### 5.4 Contradictions
Un conflit est détecté quand une même paire (source, cible) porte deux relations incompatibles : `critique` contre une adhésion explicite, ou deux domaines incompatibles. La relation la plus récente passe « en_revue » avec un lien vers la relation validée. On ne résout jamais automatiquement : Bergson peut critiquer *une version* d'une doctrine et en reprendre une autre. L'entité trop grossière est alors à scinder (« finalisme radical » contre « finalisme »).

### 5.5 Correction en bloc d'une erreur systématique
Les corrections sont des **règles déclaratives** versionnées (`knowledge/patches/*.yaml`), appliquées de façon idempotente à chaque reconstruction de l'index. On ne modifie jamais les instances à la main :
```yaml
- id: P-0007
  reason: "« image » dans MM est un terme technique, pas une Image-exemple"
  match: {type: illustre, source_type: Image, evidence.work: MM, source.label_lemma: image}
  action: retype_source {to: Terme}
- id: P-0008
  match: {entity: personne:james, evidence.work: [EDIC]}
  action: merge_into {target: personne:william_james}
- id: P-0009
  match: {extraction.run_id: ext-2026-12-03-001, type: critique, rules_missing: R-EXPLICIT-CUE}
  action: set_status {to: en_revue}
```
Chaque instance garde `extraction.run_id`, le hash du prompt et le modèle. On peut ainsi invalider un lot entier, par exemple tout ce qu'a produit un prompt défectueux, en une règle.

---

## 6. Règles d'évolution du schéma
- On n'ajoute un type ou une relation qu'après **au moins 15 instances en revue** qui n'entrent dans aucune case existante (étiquette « hors schéma » dans la file).
- On ne retire un type que si moins de 5 requêtes du jeu d'évaluation et des traces l'utilisent sur trois mois. [D] Ce dernier seuil n'a de sens qu'une fois le monitoring en place.
- Toute migration (renommage, fusion, scission de type) est un patch §5.5 plus une incrémentation de `schema_version`.

---

## 7. Procédure d'extraction

1. **Pré-annotation sans LLM** :
   - `mentionne` (spaCy NER `PER` et gazetier de personnes construit à partir des comptages ci-dessus) ;
   - Termes (lemmes déjà calculés, `data/processed/lemmas/`) ;
   - indices lexicaux par type de relation.
2. **Extraction LLM par passage**, en sortie structurée (schéma JSON imposé : `{"entities":[…], "relations":[{"type","source","target","quote"}]}`). Contexte : passage, titre de section, œuvre et date, plus la liste des entités canoniques déjà connues pour aider la résolution. Trois exécutions (température > 0, ou deux formulations).
3. **Vérification automatique** : règles du §5.1, puis attribution du statut.
4. **Agrégation** : fusion des relations identiques entre passages (R-SUPPORT (ii)).
5. **File de revue**, puis audit par échantillon.

### Exemples de propositions réelles (attendues en sortie)

| # | Proposition | Extrait (mot pour mot) | Statut attendu |
|---|---|---|---|
| 1 | `definit`(PM p. 205 → `concept:intuition`) | « Nous appelons ici intuition la sympathie par laquelle on se transporte à l'intérieur d'un objet pour coïncider avec ce qu'il a d'unique et par conséquent d'inexprimable. » | auto (indice « nous appelons ») |
| 2 | `pole_de`(`concept:multiplicite_juxtaposition`, `concept:multiplicite_fusion` → `dist:deux_multiplicites`) | « …la distinction que nous avons établie plus haut entre la multiplicité de juxtaposition et la multiplicité de fusion ou de pénétration mutuelle. » (EDIC p. 122) | auto |
| 3 | `pole_de`(`concept:societe_close`, `concept:societe_ouverte` → `dist:clos_ouvert`) + `definit`(→ `concept:societe_close`) | « Un des résultats de notre analyse a été de distinguer profondément, dans le domaine social, le clos de l'ouvert. » ; « La société close est celle dont les membres se tiennent entre eux, indifférents au reste des hommes… » (2S p. 287) | auto |
| 4 | `critique`(Bergson → `doctrine:finalisme_radical`) | « Mais le finalisme radical nous paraît tout aussi inacceptable, et pour la même raison. » (EC p. 42) | auto (indice « inacceptable ») |
| 5 | `implique`(`doctrine:mecanisme_radical` → `these:reel_donne_en_bloc`) | « Le mécanisme radical implique une métaphysique où la totalité du réel est posée en bloc, dans l'éternité… » (EC p. 40) | auto |
| 6 | `attribue_a`(`these:intelligence_empreinte_matiere` → `personne:spencer`) + `critique` | « Nous serions alors dupes d'une illusion comme celle de Spencer, qui a cru que l'intelligence était suffisamment expliquée… » (EC p. 165) | `attribue_a` auto ; `critique` auto (« illusion ») |
| 7 | `mentionne`(PM p. 177 → `personne:zenon_elee`) + thèse « la métaphysique naît des arguments de Zénon » | « La métaphysique est née, en effet, des arguments de Zénon d'Élée relatifs au changement et au mouvement. » | `mentionne` auto (sans LLM) ; thèse en revue (nouvelle Thèse) |
| 8 | `illustre`(`image:mecanique_plaque` → `these:comique_raideur`) | « Du mécanique plaqué sur du vivant, voilà une croix où il faut s'arrêter, image centrale d'où l'imagination rayonne dans des directions divergentes. » (Le Rire p. 28) | revue (nouvelle Image et nouvelle Thèse) |
| 9 | `exprime`(« élan originel de la vie » → `concept:elan_vital`) | « …celle d'un élan originel de la vie, passant d'une génération de germes à la génération suivante… » (EC p. 95) | **revue** : rapprochement de termes, jamais auto |
| 10 | relation entre `concept:depersonnalisation` et `concept:fausse_reconnaissance` | « Cette dernière illusion poussée jusqu'au bout et devenue " dépersonnalisation ", n'est pas indissolublement liée à la fausse reconnaissance ; » (ES p. 117) | **piège de polarité** : la phrase *nie* un lien indissoluble. Un extracteur faible produira un lien positif. Doit aller en revue. |
| 11 | `pole_de` ou `definit` autour du souvenir pur (virtuel et actuel) | « Virtuel, ce souvenir ne peut devenir actuel que par la perception qui l'attire. » (MM p. 142) | revue (la distinction virtuel / actuel est implicite) |

### Risques
- **Hallucination d'extrait.** Le modèle paraphrase au lieu de citer. R-QUOTE-EXACT l'élimine mécaniquement ; [D] c'est la règle la plus rentable.
- **Polarité.** Négations et concessions (« n'est pas indissolublement liée », « tout aussi inacceptable »). [O] Le juge Mistral 7B du dépôt est déjà documenté comme **aveugle aux inversions de polarité** : dans `eval/frozen_judge.json`, le portail est en échec et l'item `Q008-p1-negation` est jugé « supported » 6 fois sur 6. Une tentative de correction par règle de polarité a été rejetée parce qu'elle effondrait la moyenne de la classe fidèle (résultats `judge-negation-opt`). C'est la principale raison pour laquelle `critique` passe par un indice explicite et l'auto-cohérence.
- **Sur-extraction de concepts triviaux** (« chose », « fait », « idée »). Parade :
  - liste d'exclusion ;
  - un Concept n'est créé que s'il a au moins 3 passages ou un `definit` ;
  - toute création de Concept passe en revue.
- **Ambiguïté terminologique** (« image », « intuition » avant et après 1903, « possible »). Elle est gérée par le type Terme et un rattachement au niveau du passage.
- **Anachronisme d'interprétation.** Le risque est de projeter des catégories de la littérature secondaire (« bergsonisme », « vitalisme ») ou de faire « évoluer » un concept par inférence. Parades :
  - pas de Doctrine absente du texte sans statut « suggéré » ;
  - pas de relation `evolue_vers` extraite ;
  - contrainte chronologique sur `reprend`.
- **Voix du texte.** Les citations ne sont pas balisées : une thèse rapportée (James, Delage, Spencer) peut être attribuée à Bergson. L'attribut `locuteur` (Bergson ou autre) est obligatoire en sortie d'extraction, et un passage entre guillemets droits va en revue.

### Ce que le modèle local actuel peut ou ne peut pas faire (Mistral 7B via Ollama)
- [O] **Sortie structurée fragile.** Le rapport RAGAS mentionne des réponses en prose au lieu du JSON demandé, d'où des valeurs `nan` (`eval/results/eval_ragas_n10_20260816T203232Z.md`, « Note on nan entries »). Il a fallu une réparation de l'analyse et des tentatives (`src/generation/judge_output.py`).
- [O] **Polarité non fiable** (voir plus haut). [O] Surmarquage de 50 % des items en mode génération seule à n=20 (`docs/ROADMAP.md`, Sprint 10).
- [D] **Faisable en local de manière fiable** : `mentionne` (sans LLM), Termes, `definit` sur indice explicite (règle plus vérification de l'extrait), et la proposition de candidats que les règles filtrent.
- [D] **Non fiable en 7B** : `critique`, `implique`, `attribue_a`, création de Thèses, `illustre`. Il faut soit un modèle local plus grand ([NV] selon votre matériel : la famille Qwen3 ou Mistral Small en 20 à 30 milliards de paramètres, quantifiés), soit faire l'extraction **par l'agent de votre choix** via un outil MCP `propose_relations` qui écrit dans la file de revue, avec les mêmes règles automatiques. Le spike S4 (`03-plan.md`) mesure le taux d'acceptation automatique et la précision par modèle avant tout engagement.
