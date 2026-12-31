// What the interface says of each tool of the agent: its name, and how to read it. The only place
// for these texts: the guide shows them whole, the window of a term shows them beside a result, without the example.
// Examples were computed on the index on 2026-12-26: check them again if the corpus or a tool changes.
//
// Markup: *work*, **strong**, ==words of Bergson==, {{reference of a passage}}.

/** Bars of an example. `expected` is what chance would give, `few` a word met in too few passages. */
export interface Row { word: string; value: number; shown?: string; expected?: number; few?: boolean }

/** What it answers in one sentence, then what it does, how to read it and what it does not prove. */
export interface Explanation {
  question: string
  short: string
  /** It computes nothing: it gives or keeps a text. */
  plain?: boolean
  /** When to take it rather than a tool close to it. */
  when?: string
  does: string
  reading: string
  limits: string
  /** What no trial has established. */
  open?: string
}
export interface ToolText extends Explanation {
  tool: string
  /** The name the interface gives the tool, with what tells its modes apart. */
  name: string
  detail?: string
  /** Whose voice the hue recalls: a tool, Bergson's text, a term, the agent. */
  hue: 'tool' | 'corpus' | 'term' | 'term-2' | 'agent'
  example: (string | Row[])[]
}

export const TOOL_TEXTS: ToolText[] = [
  {
    tool: 'search', name: 'Recherche', hue: 'tool',
    question: 'Quels passages parlent de cela ?',
    short: 'Rend les paragraphes les plus proches d’une question. Elle en rend toujours, même quand Bergson n’en dit rien.',
    does: 'La question est comparée aux 2 164 paragraphes du corpus de deux façons : par les mots communs, les mots rares comptant davantage, et par la proximité de sens. Les quinze meilleurs sont ensuite relus un à un face à la question, et reclassés. L’agent en reçoit cinq d’ordinaire, dix au plus.',
    reading: 'Le rang dit quel paragraphe ressemble le plus à la question, pas lequel y répond le mieux.',
    limits: 'Qu’un passage absent de la liste n’existe pas. Une autre formulation peut le faire sortir.',
    open: 'Les questions qui courent sur plusieurs œuvres, ou qui portent sur le rapport entre deux notions, sont encore mal servies par une seule recherche.',
    example: [
      'Recherche : « le mélange de sucre et d’eau, attendre que le sucre fonde ».',
      '1. {{*L’Évolution créatrice*, 1907, p. 10, § 15}}',
      '2. {{*L’Évolution créatrice*, 1907, p. 366-367, § 82}}',
      '3. {{« Introduction (première partie) » (1922), *La Pensée et le Mouvant*, 1934, p. 18-19, § 13}}',
      'Bergson revient trois fois sur le verre d’eau sucrée : ce sont les trois premiers résultats. Le cinquième, {{*L’Évolution créatrice*, 1907, p. 35-37, § 38}}, parle bien de sucre, mais pour imiter une cellule au microscope : même mot, autre sujet.',
    ],
  },
  {
    tool: 'read_span', name: 'Lecture', hue: 'corpus', plain: true,
    question: 'Que dit exactement ce passage ?',
    short: 'Donne le texte de Bergson, sans rien calculer. Un paragraphe isolé peut exposer une thèse que Bergson va rejeter.',
    does: 'L’outil donne le texte du paragraphe, par tranches de 800 mots. Il sert à lire la suite d’un passage long, ou à ouvrir un passage qu’un autre outil a seulement signalé.',
    reading: 'C’est la seule matière, avec les passages rendus par la recherche, que l’agent a le droit de citer.',
    limits: 'Que Bergson parle en son nom. Les paragraphes voisins ne sont pas donnés avec, et rien ne signale une objection ou une thèse adverse.',
    example: [
      'Le plus long paragraphe du corpus, {{*Les deux sources de la morale et de la religion*, 1932, p. 67-75, § 56}}, compte 2 279 mots. Il faut trois lectures pour en voir la fin.',
    ],
  },
  {
    tool: 'uses_by_work', name: 'Emplois', detail: 'par œuvre', hue: 'term-2',
    question: 'Dans quelles œuvres Bergson emploie-t-il ce mot ?',
    short: 'Compte un mot dans chaque livre. Il compte le mot, pas l’idée.',
    does: 'Toutes les formes d’un mot sont ramenées à une seule, pluriels et féminins compris. Un adjectif est compté avec le nom en -té et l’adverbe en -ment qui en viennent : « virtuel » avec « virtualité » et « virtuellement ». Une expression est comptée quand ses mots se suivent exactement.',
    reading: 'Les livres n’ont pas la même longueur : *L’Évolution créatrice* est trois fois plus longue que *Le rire*. Pour les comparer, triez par fréquence pour 10 000 mots plutôt que par nombre d’emplois.',
    limits: 'Qu’une notion est absente là où le mot manque, ni qu’un mot garde le même sens d’un livre à l’autre.',
    open: 'Le rattachement des formes est automatique et se trompe parfois.',
    example: [
      '« élan vital », 18 emplois en tout :',
      [
        { word: 'Les deux sources', value: 14 }, { word: 'L’Évolution créatrice', value: 2 },
        { word: 'L’Énergie spirituelle', value: 1 }, { word: 'La Pensée et le Mouvant', value: 1 },
      ],
      'L’expression qu’on attache à *L’Évolution créatrice* n’y figure que deux fois. Mais le livre dit six fois « élan originel », que ce compte ignore.',
    ],
  },
  {
    tool: 'cooccurrence', name: 'Associations', detail: 'dans la phrase', hue: 'term',
    question: 'Avec quels mots celui-ci va-t-il plus souvent que par hasard ?',
    short: 'Compte les phrases où deux mots se rencontrent. Il ne dit pas si Bergson les unit ou les oppose.',
    when: 'Pour examiner un lien entre deux mots et trouver les phrases à lire. Pour explorer le champ d’une notion, prenez plutôt les **spécificités**, qui comparent des paragraphes entiers.',
    does: 'L’outil compte les phrases qui contiennent les deux mots, puis le nombre qu’on attendrait si les mots étaient répartis au hasard. Il ne retient que les écarts très improbables (moins d’une chance sur mille) et au moins trois phrases communes. Il refait le calcul dans chaque œuvre.',
    reading: '« 24 pour 2,6 » : vingt-quatre phrases communes, là où le hasard en donnerait deux ou trois. Un lien fort dans l’ensemble et faible dans chaque livre dit seulement que les deux mots appartiennent au sujet d’un même livre.',
    limits: 'La nature du lien. Et comme beaucoup de mots sont essayés à la fois, quelques-uns passent par chance.',
    open: 'Dans un essai sur deux questions, une première version n’a pas rendu les réponses meilleures que la recherche seule.',
    example: [
      'Autour d’« intuition », dans tout le corpus. Le trait noir marque ce que le hasard donnerait.',
      [
        { word: 'métaphysique', value: 28, expected: 3.6 }, { word: 'analyse', value: 24, expected: 2.6 },
        { word: 'concept', value: 21, expected: 2.2 }, { word: 'intelligence', value: 36, expected: 9 },
      ],
      '« Analyse » est en bonne place parce que Bergson l’oppose à l’intuition : ==« de l’intuition on peut passer à l’analyse, mais non pas de l’analyse à l’intuition »== {{« Introduction à la métaphysique » (1903), *La Pensée et le Mouvant*, 1934, p. 229, § 37}}.',
    ],
  },
  {
    tool: 'lexical_field', name: 'Champ lexical', detail: 'mots voisins', hue: 'term',
    question: 'Quels autres mots pourraient dire la même chose ?',
    short: 'Propose les mots proches en français courant. Ce n’est pas l’usage de Bergson.',
    does: 'La proximité entre deux mots a été apprise sur une très grande masse de textes français du web et de Wikipédia. L’outil garde les mots les plus proches parmi ceux que Bergson emploie au moins trois fois. Il répond même pour un mot que Bergson n’emploie jamais.',
    reading: 'Plus le nombre approche de 1, plus les mots sont proches. Aucune valeur ne sépare les bons voisins des mauvais. Cette liste sert à trouver d’autres mots à chercher.',
    limits: 'Que Bergson tient ces mots pour voisins. Les contraires y figurent souvent, car ils s’emploient dans les mêmes phrases.',
    open: 'Relu à la main sur deux mots seulement, « possible » et « virtuel » : 15 et 16 voisins sur 20 étaient pertinents.',
    example: [
      'Les premiers voisins d’« intuition » :',
      [
        { word: 'intelligence', value: 0.65, shown: '0,65' }, { word: 'instinct', value: 0.6, shown: '0,60' },
        { word: 'imagination', value: 0.59, shown: '0,59' }, { word: 'pensée', value: 0.57, shown: '0,57' },
      ],
      'Le français courant met en tête l’intelligence et l’instinct, dont Bergson prend soin de distinguer l’intuition.',
    ],
  },
  {
    tool: 'lexical_field', name: 'Champ lexical', detail: 'spécificités', hue: 'term',
    question: 'De quoi Bergson parle-t-il quand il emploie ce mot ?',
    short: 'Montre les mots plus fréquents autour d’un terme qu’ailleurs dans les mêmes œuvres. Il ne dit pas quel rapport ils ont avec lui.',
    when: 'Pour explorer le champ d’une notion. Pour examiner un lien entre deux mots et trouver les phrases à lire, prenez plutôt les **associations**, qui comptent phrase par phrase.',
    does: 'Les paragraphes qui contiennent le terme sont comparés aux autres paragraphes des mêmes œuvres. L’outil retient les mots qui y reviennent nettement plus que prévu.',
    reading: '« 98 pour 25,1 » : le mot figure 98 fois dans ces paragraphes, contre 25 attendues. Une barre hachurée signale un mot présent dans moins de trois paragraphes : une seule page peut l’expliquer.',
    limits: 'Que le mot éclaire le terme. Il peut le définir, s’y opposer ou se trouver là par le sujet du chapitre.',
    open: 'L’agent reçoit aussi ces mots rangés en groupes. La limite à partir de laquelle deux mots sont mis ensemble a été fixée à la main et jamais validée : ne concluez rien d’un groupe. L’apport de cet outil aux réponses n’est pas établi non plus.',
    example: [
      'Autour d’« intuition » (144 paragraphes). Le trait noir marque le nombre attendu.',
      [
        { word: 'concept', value: 98, expected: 25.1 }, { word: 'unité', value: 80, expected: 18.5 },
        { word: 'durée', value: 114, expected: 63.2 }, { word: 'analyse', value: 49, expected: 19.6 },
        { word: 'symbole', value: 29, expected: 7.1 },
      ],
      'Et un piège, autour d’« impulsion » :',
      [{ word: 'justice', value: 24, expected: 3.9, few: true }],
      'Les 24 emplois de « justice » tiennent dans un seul paragraphe.',
    ],
  },
  {
    tool: 'sort_uses', name: 'Tri des emplois', detail: 'par contexte', hue: 'term-2',
    question: 'Ce mot a-t-il plusieurs types d’emploi ?',
    short: 'Range les emplois d’un mot selon la ressemblance de leurs contextes. Il fait toujours des groupes, même quand il n’y en a pas.',
    does: 'Pour chaque emploi, l’outil prend une soixantaine de mots de part et d’autre et en tire une mesure du contexte. Il rassemble les contextes semblables, en deux à six groupes, et garde le découpage le plus net. Sous vingt emplois, il ne groupe rien.',
    reading: 'Les groupes n’ont pas de nom : c’est l’agent qui leur en donne un après lecture. La netteté se compare à celle qu’on obtient en découpant un ensemble sans groupes.',
    limits: 'Que le mot a plusieurs sens. Un groupe peut suivre le pluriel, un livre ou le sujet d’une page.',
    open: 'Essayé de près sur deux mots, « possible » et « virtuel ». Sur le premier, le découpage a été jugé utile, de justesse.',
    example: [
      '« virtuel », 133 emplois. L’outil trouve d’abord deux groupes assez nets : l’un tient presque tout le singulier (95 emplois sur 97), l’autre presque tout le pluriel (35 sur 36). C’est de la grammaire.',
      'Une fois l’effet du nombre retiré, il en reste quatre. L’un vient presque entier de *Matière et mémoire* (26 sur 28), autour de l’action possible du corps ; un autre surtout de *Durée et simultanéité* (19 sur 27), autour du temps. Cela se lit bien, mais le découpage n’est pas plus net que sur un ensemble sans groupes.',
    ],
  },
  {
    tool: 'write_trace', name: 'Trace', detail: 'le carnet de l’enquête', hue: 'agent', plain: true,
    question: 'Par quel chemin l’agent est-il arrivé là ?',
    short: 'Garde les questions, les recherches, les citations et les conclusions. Elle rend l’interprétation contrôlable, pas vraie.',
    does: 'L’agent y écrit. Le serveur, lui, note chaque appel aux outils et vérifie chaque citation mot pour mot dans le passage. Il refuse de clore une enquête normale tant qu’un passage rendu n’est ni utilisé ni écarté avec une raison.',
    reading: 'C’est elle que vous voyez dans l’arbre des questions, le chemin d’un passage et la fenêtre d’un mot. Un trait plein est enregistré, un trait en tirets est déclaré par l’agent, un pointillé constate qu’un mot rendu a été repris ensuite.',
    limits: 'Que l’interprétation est juste, ni qu’un mot repris a causé la question suivante. Elle dit ce que l’agent déclare de son raisonnement.',
    open: 'On ne sait pas encore si un lecteur, seul devant elle, retrouve sans peine le chemin d’une réponse.',
    example: [
      'Dans {{*L’Évolution créatrice*, 1907, p. 291-294, § 92}}, Bergson compare l’humanité entière à ==« une immense armée qui galope »==. Quand on lui a demandé quelle thèse cette image explique, l’agent s’attendait à une impulsion unique qui traverse tous les vivants.',
      'Sa trace garde cinq questions, neuf appels aux outils et douze passages écartés, chacun avec sa raison. Elle note l’hypothèse **confirmée en partie** : le passage y ajoutait la force d’agir et l’ouverture sur la mort.',
    ],
  },
]

/** The path of a word is no tool: it is read in the trace. */
export const PATH_TEXT: Explanation = {
  question: 'Où ce mot a-t-il mené l’agent ?',
  short: 'Suit le mot demandé, et les mots rendus par l’outil, jusqu’aux passages cités. Qu’un mot revienne ne prouve pas qu’il a guidé l’agent.',
  plain: true,
  does: 'Il part de chaque outil interrogé sur ce mot. Chaque ligne est ensuite une recherche ou une lecture où revient quelque chose de ce que l’outil a donné.',
  reading: 'De gauche à droite, chaque ligne se lit comme une phrase. Un trait plein est enregistré, un trait en tirets est déclaré par l’agent, un pointillé constate seulement qu’un mot revient.',
  limits: 'Que le mot a causé la recherche : un mot courant peut revenir par hasard. Ni qu’un mot absent d’ici n’a servi à rien.',
}

export const toolText = (tool: string, detail?: string) =>
  TOOL_TEXTS.find((t) => t.tool === tool && (!detail || t.detail === detail))!

const NAMES = new Map(TOOL_TEXTS.map((t) => [t.tool, t.name]))
export const toolName = (tool: string) => NAMES.get(tool) ?? tool
