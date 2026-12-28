# Interroger Bergson

Vous posez une question sur Bergson. Un agent, Claude, cherche dans huit de ses livres, lit des passages et
rédige une réponse qui les cite. Vous pouvez ouvrir chaque passage cité et suivre le chemin de l'agent, question
par question.

Les huit livres : *Essai sur les données immédiates de la conscience*, *Matière et mémoire*, *Le Rire*,
*L'Évolution créatrice*, *L'Énergie spirituelle*, *Durée et simultanéité*, *Les Deux Sources de la morale et de la
religion*, *La Pensée et le mouvant*.

L'outil s'installe sur votre ordinateur et se sert de votre propre abonnement à Claude. Aucune connaissance en
informatique n'est nécessaire : il faut seulement copier quelques lignes.

## À savoir avant de commencer

- **L'agent peut se tromper.** Ses citations sont comparées mot pour mot au texte ; son interprétation ne l'est pas.
- **L'arbre des questions est le chemin suivi par l'agent**, et non le plan d'une démonstration. Certaines questions
  s'enchaînent lâchement.
- **Une enquête est décomptée de votre abonnement**, comme toute conversation avec Claude Code. Elle s'arrête si
  vous arrêtez l'outil, et au plus tard au bout de 20 minutes.
- **Vos questions partent chez Anthropic**, l'entreprise qui fait Claude, avec les passages lus. Elles peuvent servir
  à entraîner ses modèles, sauf si vous le refusez dans
  [les réglages de votre compte](https://claude.ai/settings/data-privacy-controls). Le reste demeure chez vous :
  l'outil n'est ouvert à aucun autre ordinateur.
- **Il faut avoir 18 ans**, comme le demande Anthropic.

## Ce qu'il faut

- **Un ordinateur** sous Windows 10 ou 11 (processeur Intel ou AMD), un Mac à puce Apple (M1 ou plus récent), ou
  Linux. Les Mac à puce Intel ne conviennent pas.
- **16 Go de mémoire** conseillés, et **10 Go libres** sur le disque. L'outil en occupe environ 7 une fois installé.
- **Un abonnement payant à Claude** (Pro ou supérieur). Le compte gratuit ne donne pas accès à Claude Code.
- **Deux programmes gratuits**, uv et Claude Code, dont voici l'installation.

## Installer

### 1. Ouvrir la fenêtre où l'on tape les commandes

- **Windows** : menu Démarrer, tapez « PowerShell », ouvrez « Windows PowerShell ».
- **Mac** : Cmd + Espace, tapez « Terminal », validez.
- **Linux** : ouvrez « Terminal ».

Chaque ligne ci-dessous se colle dans cette fenêtre, puis se valide par Entrée.

### 2. Installer uv

Windows :

```
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Mac et Linux :

```
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 3. Installer Claude Code et se connecter

Windows :

```
irm https://claude.ai/install.ps1 | iex
```

Mac et Linux :

```
curl -fsSL https://claude.ai/install.sh | bash
```

**Fermez la fenêtre, ouvrez-en une autre**, puis tapez `claude`. Suivez les indications pour vous connecter à votre
compte, puis tapez `/exit` pour sortir.

### 4. Télécharger l'outil

[Téléchargez-le ici](https://github.com/johnloque/bergson-rag/archive/refs/heads/main.zip), puis décompressez le
fichier à l'endroit où l'outil restera, par exemple dans vos Documents. Vous obtenez un dossier `bergson-rag-main`.
Évitez un dossier synchronisé (iCloud, OneDrive, Dropbox) : il y copierait plusieurs gigaoctets.

Dites ensuite à la fenêtre d'aller dans ce dossier : tapez `cd` suivi d'une espace, faites glisser le dossier dans la
fenêtre, puis validez. Sous Windows, si le dossier en contient un autre du même nom, prenez celui de l'intérieur.

### 5. Installer l'outil

```
uv run outil.py installer
```

La commande vérifie d'abord votre ordinateur et dit ce qui manque. Puis elle télécharge environ 6 Go : une vingtaine
de minutes avec une bonne connexion, davantage sinon. Si elle s'interrompt, relancez-la : ce qui est déjà là est
gardé. À la fin, elle fait quelques recherches et annonce la durée d'une enquête sur votre ordinateur.

## Lancer

Depuis le dossier de l'outil (voir l'étape 4) :

```
uv run outil.py lancer
```

La page s'ouvre dans votre navigateur. Cliquez sur « Commencer » et posez votre question. Vous pouvez
fermer la fenêtre des commandes, mais pas éteindre l'ordinateur pendant une enquête. Le guide, dans la page, explique
comment lire une réponse et la vérifier.

**Durée.** Une enquête prend de deux à quatre minutes sur un Mac récent. Sans carte graphique, comptez de six à
onze minutes : la recherche dans les textes est alors plus lente, mais trouve les mêmes passages. L'installation
annonce la durée probable chez vous. À une question brève, l'agent répond directement, plus vite. Le « coût estimé » affiché sous une réponse est
une indication : avec un abonnement, il ne vous est pas facturé.

## Arrêter

```
uv run outil.py arreter
```

L'outil occupe jusqu'à 7 Go de mémoire tant qu'il est lancé, même si la page est fermée. Vos conversations sont gardées.

## En cas de difficulté

- **« uv » ou « claude » n'est pas reconnu.** Fermez la fenêtre et ouvrez-en une autre.
- **« outil.py » est introuvable.** La fenêtre n'est pas dans le bon dossier : refaites la fin de l'étape 4.
- **Windows réclame « Visual C++ Redistributable ».** L'installation donne le lien de Microsoft : téléchargez,
  installez, recommencez.
- **Claude Code n'est pas connecté.** Tapez `claude`, connectez-vous, puis relancez l'outil.
- **La limite d'utilisation est atteinte.** C'est celle de votre abonnement : attendez qu'elle se renouvelle.
- **Les recherches sont très lentes.** La mémoire est sans doute pleine : fermez les autres programmes.
- **La page ne répond plus**, par exemple après une mise en veille. Arrêtez l'outil, puis relancez-le.
- **Rien de cela.** Décrivez ce que vous voyez [sur cette page](https://github.com/johnloque/bergson-rag/issues) ; elle
  est publique. Les fichiers du dossier `installation/journaux` aident à comprendre.

## Désinstaller

1. Arrêtez l'outil.
2. Supprimez son dossier. **Vos conversations et vos enquêtes sont dedans**, dans `installation` : elles partent avec lui.
3. Supprimez le dossier `.bergson-rag` de votre dossier personnel.
4. Pour récupérer aussi la place prise par les bibliothèques téléchargées : `uv cache clean`.

uv et Claude Code sont des programmes à part, que vous pouvez garder. Claude Code conserve de son côté une copie de
vos échanges sur votre ordinateur, 30 jours par défaut.

## Pour aller plus loin

- [`docs/`](docs/README.md) : comment l'outil est fait, ce qui reste à faire, comment y travailler (en anglais).
- [`brain/`](brain/) : la mémoire du projet, ses décisions et ses essais.

## Droits

Le code est sous licence MIT ([`LICENSE`](LICENSE)). Bergson est mort en janvier 1941 ; ses œuvres sont dans le domaine
public en France. Le texte numérique vient des « Classiques des sciences sociales » (UQAC). Les vecteurs de mots
téléchargés avec l'outil sont tirés de [fastText](https://fasttext.cc/docs/en/crawl-vectors.html), sous licence
[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
