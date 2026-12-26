import { Marked } from '../inquiry/ToolGuide'
import { TEXTS, WORKS, type Work } from '../lib/works'
import './guide.css'

const years = (work: Work) => (TEXTS[work.id] ?? []).map((t) => t.year)
const LINE = 30
const x = (year: number) => 16 + ((year - 1888) / 46) * 688

/** Books at their date; the texts of a collection, each at its own. */
function Timeline() {
  const foot = 20 + WORKS.length * LINE
  return (
    <div className="guide-time">
      <svg viewBox={`0 0 720 ${foot + 8}`} role="img" aria-label="Les huit livres et les textes des deux recueils, à leur date">
        {[1890, 1900, 1910, 1920, 1930].map((year) => (
          <g key={year}>
            <line x1={x(year)} x2={x(year)} y1={6} y2={foot - 16} stroke="var(--hairline)" />
            <text className="is-year" x={x(year)} y={foot + 2} textAnchor="middle">{year}</text>
          </g>
        ))}
        {WORKS.map((work, i) => {
          const y = 20 + i * LINE
          const texts = years(work)
          const first = Math.min(work.year, ...texts)
          const before = texts.length > 0 || work.year > 1915
          return (
            <g key={work.id}>
              {texts.length > 0 && <line x1={x(first)} x2={x(work.year)} y1={y} y2={y} stroke="#b58a1c" strokeWidth={2} />}
              {[...new Set(texts)].map((year) => (
                <circle key={year} cx={x(year)} cy={y} r={4 + texts.filter((t) => t === year).length} fill="var(--paper)" stroke="#b58a1c" strokeWidth={2} />
              ))}
              <circle cx={x(work.year)} cy={y} r={8} fill="var(--corpus)" />
              <text x={before ? x(first) - 13 : x(work.year) + 14} y={y + 4} textAnchor={before ? 'end' : 'start'}>{work.short}</text>
            </g>
          )
        })}
      </svg>
    </div>
  )
}

function WorkRow({ work }: { work: Work }) {
  const texts = TEXTS[work.id]
  return (
    <div className="guide-work">
      <span>{work.year}</span>
      <div>
        <h3>{work.title}</h3>
        <p className="guide-small">
          Environ {work.words.toLocaleString('fr-FR')} mots. Texte de l’édition de {work.edition}.{' '}
          <a href={`https://gallica.bnf.fr/ark:/12148/${work.facsimile}`} target="_blank" rel="noopener" aria-label={`Fac-similé de ${work.title} sur Gallica`}>
            Fac-similé sur Gallica
          </a>
        </p>
        {texts && (
          <details>
            <summary>Les {texts.length} textes du recueil</summary>
            <ul>
              {texts.map((t) => (
                <li key={t.title}>
                  <span className="inq-num">{t.year}</span>
                  <span><Marked text={t.title} /></span>
                </li>
              ))}
            </ul>
          </details>
        )}
      </div>
    </div>
  )
}

const List = ({ items }: { items: string[] }) => <ul>{items.map((item) => <li key={item}><Marked text={item} /></li>)}</ul>

/** The works the agent can quote, and what is not among them. */
export function Sources() {
  return (
    <article className="inq guide">
      <h1>Huit livres, de 1888 à 1934</h1>
      <p className="guide-lead">
        <Marked text="L’agent ne cite que ces livres. Deux sont des recueils : leurs textes ont parfois paru trente ans avant le volume." />
      </p>
      <Timeline />
      <p className="guide-small">
        <Marked text="En jaune plein, les livres. En cercles, les textes des deux recueils, à leur propre date : une page de *La Pensée et le Mouvant* peut être antérieure à *L’Évolution créatrice*." />
      </p>

      <h2>Les œuvres</h2>
      {WORKS.map((work) => <WorkRow key={work.id} work={work} />)}

      <section className="guide-lack">
        <h2>Ce qui manque</h2>
        <h3>Dans ces huit livres</h3>
        <List items={[
          '**Les notes de bas de page.** Les renvois de Bergson à d’autres auteurs sont donc perdus.',
          '**Les figures.** *Matière et mémoire* parle du cône SAB, *Durée et simultanéité* renvoie à ses figures : les dessins n’y sont pas.',
          '**La marque des citations.** Rien ne signale, dans le texte, qu’une phrase est d’un autre auteur ou d’un adversaire que Bergson fait parler. L’agent en juge d’après le contexte.',
          '**Les variantes.** Une seule édition par livre, souvent tardive : on ne peut pas voir ce que Bergson a changé d’une édition à l’autre.',
        ]} />
        <h3>Du reste de Bergson</h3>
        <List items={[
          'La thèse latine sur le lieu chez Aristote, *Quid Aristoteles de loco senserit*.',
          'Les articles, discours et comptes rendus réunis dans les *Mélanges* (1972) et les *Écrits philosophiques* (2011).',
          'Les *Correspondances* (2002).',
          'Les cours de lycée (quatre volumes, de 1990 à 2000) et ceux du Collège de France, dont *Histoire de l’idée de temps* (2016) et *L’idée de temps* (2019).',
        ]} />
        <h3>Sur Bergson</h3>
        <List items={[
          'Aucun commentaire, et aucun des auteurs qu’il discute : ni Kant, ni Spencer, ni Einstein. Quand l’agent les évoque, il parle de mémoire ou d’après ce que Bergson en dit.',
        ]} />
      </section>

      <h2>Dates et pages</h2>
      <p>
        <Marked text="**Les pages peuvent être décalées.** Le texte vient d’éditions du XXᵉ siècle mises en ligne par l’Université du Québec à Chicoutimi ; les numéros de page suivent des fac-similés de Gallica. La concordance n’a pas été contrôlée. Avant de citer, vérifiez la page dans votre édition." />
      </p>
      <p>
        <strong>L’<em>Essai</em> est daté ici de 1888.</strong> Les bibliographies donnent 1889 pour l’édition Alcan. La date reste à trancher.
      </p>
      <p>
        L’encodage des textes a été fait par Michel Capot, dans le cadre du master Humanités numériques de l’Université PSL.{' '}
        <a href="https://zenodo.org/records/5075704" target="_blank" rel="noopener">Voir le dépôt sur Zenodo</a>
      </p>
    </article>
  )
}
