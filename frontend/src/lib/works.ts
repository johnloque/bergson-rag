// The works of the corpus, for the Sources page. Copied by hand from src/works.py (titles, dates) and
// from the XML of the corpus (edition of the text, facsimile the page numbers follow);
// tests/test_works_ts.py checks the copy.

export interface Work {
  id: string
  title: string
  short: string
  year: number
  /** To the nearest thousand. */
  words: number
  /** Year of the edition the text was taken from. */
  edition: number
  /** Identifier on Gallica. */
  facsimile: string
}

export const WORKS: Work[] = [
  { id: '1888_EDIC', title: 'Essai sur les données immédiates de la conscience', short: 'Essai', year: 1888, words: 56000, edition: 1970, facsimile: 'bpt6k20529g' },
  { id: '1896_MM', title: 'Matière et mémoire', short: 'Matière et mémoire', year: 1896, words: 77000, edition: 1965, facsimile: 'bpt6k20535d' },
  { id: '1900_R', title: 'Le rire', short: 'Le rire', year: 1900, words: 38000, edition: 1924, facsimile: 'bpt6k205311' },
  { id: '1907_EC', title: "L'Évolution créatrice", short: "L'Évolution créatrice", year: 1907, words: 117000, edition: 1959, facsimile: 'bpt6k991406s' },
  { id: '1919_ES', title: "L'Énergie spirituelle", short: "L'Énergie spirituelle", year: 1919, words: 59000, edition: 1959, facsimile: 'bpt6k3045298n' },
  { id: '1922_DS', title: 'Durée et simultanéité', short: 'Durée et simultanéité', year: 1922, words: 62000, edition: 1968, facsimile: 'bpt6k9678p' },
  { id: '1932_2S', title: 'Les deux sources de la morale et de la religion', short: 'Les deux sources', year: 1932, words: 101000, edition: 1948, facsimile: 'bpt6k1520943s' },
  { id: '1934_PM', title: 'La Pensée et le Mouvant', short: 'La Pensée et le Mouvant', year: 1934, words: 83000, edition: 1969, facsimile: 'bpt6k3045287v' },
]

/** The texts of the two collections, in the order of the volume, each at its own date. */
export const TEXTS: Record<string, { title: string; year: number }[]> = {
  '1919_ES': [
    { title: 'La conscience et la vie', year: 1911 },
    { title: 'L’âme et le corps', year: 1912 },
    { title: '« Fantômes de vivants » et « recherche psychique »', year: 1913 },
    { title: 'Le rêve', year: 1901 },
    { title: 'Le souvenir du présent et la fausse reconnaissance', year: 1908 },
    { title: 'L’effort intellectuel', year: 1902 },
    { title: 'Le cerveau et la pensée : une illusion philosophique', year: 1904 },
  ],
  '1934_PM': [
    { title: 'Introduction (première partie)', year: 1922 },
    { title: 'Introduction (deuxième partie)', year: 1922 },
    { title: 'Le possible et le réel', year: 1930 },
    { title: 'L’intuition philosophique', year: 1911 },
    { title: 'La perception du changement, première conférence', year: 1911 },
    { title: 'La perception du changement, deuxième conférence', year: 1911 },
    { title: 'Introduction à la métaphysique', year: 1903 },
    { title: 'La philosophie de Claude Bernard', year: 1913 },
    { title: 'Sur le pragmatisme de William James. Vérité et réalité', year: 1911 },
    { title: 'La vie et l’œuvre de Ravaisson', year: 1904 },
  ],
}
