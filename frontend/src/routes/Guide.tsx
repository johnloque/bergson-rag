import { Marked, ToolGuide } from '../inquiry/ToolGuide'
import { TOOL_TEXTS } from '../inquiry/tools'
import './guide.css'

/** What the agent does and how to check it, for a reader who has not asked anything yet: no text
 * here may suppose that a conversation is known. */
export function Guide() {
  return (
    <article className="inq guide">
      <h1>Ce que fait l’agent, et ce que vous pouvez vérifier</h1>
      <p className="guide-lead">
        <Marked text="Vous posez une question sur Bergson. Un agent, Claude, cherche dans huit de ses livres, lit des passages et rédige une réponse qui les cite. Il peut se tromper. Tout ici est fait pour que vous puissiez refaire son chemin." />
      </p>
      <p>
        <Marked text="Pour une question de fond, il ouvre une enquête : il divise la question, écrit pour chaque partie ce qu’il s’attend à trouver, cherche, lit, puis dit ce que les textes ont confirmé ou démenti. Cela prend deux à quatre minutes. À une remarque ou à une question brève, il répond directement, sans enquête ni arbre." />
      </p>

      <h2>Lire une réponse</h2>
      <p>
        <Marked text="Prenons un exemple. Dans *L’Évolution créatrice*, Bergson compare l’humanité entière à ==« une immense armée qui galope »==. Un lecteur demande quelle thèse il explique par cette image. Voici deux phrases d’une réponse de l’agent." />
      </p>
      <p className="guide-answer">
        Tous les vivants sont solidaires, parce qu’une seule et même <span className="guide-term">impulsion</span>, indivisible
        et inverse du mouvement de la matière, les traverse. L’harmonie de la vie{' '}
        <Marked text="==« tient à une identité d’impulsion et non pas à une aspiration commune »== {{*L’Évolution créatrice*, 1907, p. 54, § 58}}." />
      </p>
      <p>Dans une vraie réponse, ce qui est surligné ou souligné s’ouvre d’un clic.</p>
      <dl className="guide-keys">
        <dt><span className="guide-quote">Surligné de jaune</span></dt>
        <dd>Les mots de Bergson. Un clic ouvre le passage entier et montre comment l’agent y est arrivé.</dd>
        <dt><span className="inq-cite">Référence</span></dt>
        <dd><Marked text="L’œuvre, l’année, la page et le numéro du paragraphe. Ce numéro recommence à chaque chapitre : il ne vaut qu’avec la page." /></dd>
        <dt><span className="guide-term">Souligné de rouge</span></dt>
        <dd>Un mot que l’agent a étudié. Un clic montre ce que les outils en ont dit et les questions où il a resservi.</dd>
        <dt>Le reste</dt>
        <dd><Marked text="L’interprétation de l’agent. Il connaissait Bergson avant de lire ces passages : une phrase sans référence peut venir de là. Demandez-lui sur quel texte il s’appuie." /></dd>
      </dl>

      <h2>Lire l’arbre des questions</h2>
      <p>
        <Marked text="Sous une réponse issue d’une enquête, « Voir l’arbre des questions » montre comment la question a été divisée. Pour l’image de l’armée au galop, l’arbre commence ainsi :" />
      </p>
      <ul className="guide-tree">
        <li>
          <p><strong><Marked text="Quelle thèse Bergson explique-t-il par cette image ?" /></strong> <span className="inq-status is-partly">hypothèse confirmée en partie</span></p>
          <ul>
            <li>
              <p><Marked text="Ce qui traverse les vivants peut-il l’emporter sur la mort ?" /></p>
              <div className="inq-from is-conclusion">
                <div className="inq-from-line"><b className="is-conclusion">Part d’une conclusion</b> compte rendu de lecture</div>
                <p><Marked text="La mort surgit au terme de l’image avec un « peut-être » que le passage n’explique pas." /></p>
              </div>
            </li>
            <li><p><Marked text="L’auteur décrit-il ailleurs l’unité de la vie comme incomplète, ou son image comme trompeuse ?" /> <span className="inq-mark">contre-épreuve</span></p></li>
          </ul>
        </li>
      </ul>
      <dl className="guide-keys">
        <dt>Hypothèse</dt>
        <dd>Ce que l’agent attendait avant de chercher, et ce qui l’aurait démenti. Elle finit confirmée, confirmée en partie, réfutée ou ouverte. Quand les textes permettent deux lectures, l’hypothèse les oppose. Confirmée veut dire que la première l’emporte ; réfutée, qu’elle est écartée.</dd>
        <dt><b className="inq-kind is-passage">Part d’un passage</b></dt>
        <dd>La question part de mots de Bergson que l’agent venait de lire.</dd>
        <dt><b className="inq-kind is-result">Part d’un résultat</b></dt>
        <dd>Elle part de ce qu’un outil a rendu sans donner de passage : un mot, un nombre d’emplois, un groupe d’emplois.</dd>
        <dt><b className="inq-kind is-conclusion">Part d’une conclusion</b></dt>
        <dd>Elle part de ce que l’agent venait d’écrire après ses lectures.</dd>
        <dt>Ce que cela garantit</dt>
        <dd>Le point de départ existe, et il précède la question : le serveur le vérifie. Rien ne prouve en revanche qu’il l’a fait naître. L’agent a pu avoir la question en tête et trouver ensuite de quoi l’appuyer. Les enquêtes anciennes ne notaient pas cette provenance.</dd>
        <dt>Mots d’un passage non lu</dt>
        <dd>Une recherche peut reprendre presque mot pour mot un passage que l’agent n’avait pas encore lu. L’arbre le signale : il connaît sans doute ce texte de mémoire, mais la ressemblance peut être fortuite.</dd>
        <dt>Contre-épreuve</dt>
        <dd>L’agent cherche exprès des textes contraires à ce qu’il avance.</dd>
      </dl>

      <h2>Les outils de l’agent</h2>
      <p>
        <Marked text="L’agent ne lit pas les huit livres d’un bout à l’autre. Il les interroge avec sept outils. Aucun ne comprend Bergson : ils retrouvent, comptent et rapprochent. Ce qu’il faut en penser revient à l’agent, puis à vous." />
      </p>
      <div className="guide-tools">
        {TOOL_TEXTS.map((text, i) => <ToolGuide key={text.question} text={text} open={i === 0} />)}
      </div>
    </article>
  )
}
