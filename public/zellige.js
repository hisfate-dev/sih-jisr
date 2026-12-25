/* Le zellige d'identité : un motif calculé à partir de la personne.
   Centre : la CIN. Coins : la date de naissance. Huit pétales : le nom.
   Les pétales utilisent MinHash : deux noms proches partagent la plupart de leurs pétales. */
const EMAUX = ['#c4472b', '#0a7d5a', '#f3a81c', '#1b4aa3', '#10243e'];

export const hacher = t => { let h = 2166136261; for (const c of t) h = Math.imul(h ^ c.codePointAt(0), 16777619); h ^= h >>> 15; h = Math.imul(h, 2246822519); return (h ^ h >>> 13) >>> 0 };

export function pieces(p) {
  const nom = `${p.nom} ${p.prenom}`.toUpperCase().normalize('NFD').replace(/[^A-Z ]/g, '').split(' ').filter(m => !['EL', 'AL', 'BEN', ''].includes(m)).join('');
  const paires = [...nom].slice(1).map((c, i) => nom[i] + c);
  const petales = [...Array(8)].map((_, i) => Math.min(...paires.map(b => hacher(i + '/' + b))) % 5);
  const n = hacher(p.date_naissance);
  return { centre: p.cin ? hacher(p.cin) % 5 : -1, coins: [0, 1, 2, 3].map(i => (n >>> i * 5) % 5), petales };
}

const xy = (r, a) => `${(50 + r * Math.cos(a * Math.PI / 180)).toFixed(1)},${(50 + r * Math.sin(a * Math.PI / 180)).toFixed(1)}`;
const ETOILE = [...Array(16)].map((_, i) => xy(i % 2 ? 11 : 17, i * 22.5)).join(' ');
const PETALES = [...Array(8)].map((_, i) => [xy(19, i * 45), xy(31, i * 45 - 19), xy(47, i * 45), xy(31, i * 45 + 19)].join(' '));
const COINS = ['2,2 30,2 2,30', '98,2 98,30 70,2', '98,98 70,98 98,70', '2,98 2,70 30,98'];

export function dessin(couleur) {
  return `<polygon points="${ETOILE}" ${couleur('centre', 0)}/>` + PETALES.map((d, i) => `<polygon points="${d}" ${couleur('petales', i)}/>`).join('') + COINS.map((d, i) => `<polygon points="${d}" ${couleur('coins', i)}/>`).join('');
}

/* autre : pièces d'une seconde identité ; les pièces différentes sont évidées. */
export function zellige(p, taille = 44, autre = null) {
  const z = pieces(p), a = autre && pieces(autre);
  const plein = (g, i) => { const v = g == 'centre' ? z.centre : z[g][i], w = a && (g == 'centre' ? a.centre : a[g][i]);
    return v < 0 || a && v !== w ? 'fill="none" stroke="#8fa0b5" stroke-width="2" stroke-dasharray="4 3"' : `fill="${EMAUX[v]}"` };
  return `<svg class="zel" width="${taille}" height="${taille}" viewBox="0 0 100 100" aria-hidden="true"><rect width="100" height="100" rx="6" fill="#e6edf6"/>${dessin(plein)}</svg>`;
}
