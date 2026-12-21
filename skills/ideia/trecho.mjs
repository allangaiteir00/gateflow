// node trecho.mjs <fatos.json>: grava em cada fato o estado conferido | derrubado | nao_conferido
import { readFileSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const ENTIDADES = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', rsquo: "'", lsquo: "'", ldquo: '"', rdquo: '"', mdash: '-', ndash: '-', hellip: '...' };

export function limpa(texto) {
  return texto
    .replace(/<(script|style)\b[\s\S]*?<\/\1>/gi, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&#(x?)([0-9a-f]+);/gi, (_, x, n) => String.fromCodePoint(parseInt(n, x ? 16 : 10)))
    .replace(/&([a-z]+);/gi, (m, n) => ENTIDADES[n.toLowerCase()] ?? m)
    .normalize('NFKD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/[‘’]/g, "'")
    .replace(/[“”]/g, '"')
    .replace(/[–—]/g, '-')
    .toLowerCase()
    // só letras e números: marcação no meio da frase não derruba trecho verdadeiro
    .replace(/[^a-z0-9]+/g, '');
}

export function estado(pagina, trecho) {
  const t = limpa(trecho ?? '');
  if (t.length < 20) return 'derrubado';
  return limpa(pagina).includes(t) ? 'conferido' : 'derrubado';
}

async function confere(f) {
  if (!/^https?:\/\//i.test(f.url ?? '')) return 'derrubado';
  try {
    const r = await fetch(f.url, { signal: AbortSignal.timeout(20000), headers: { 'user-agent': 'Mozilla/5.0 (compatible; ideia-check)' } });
    if (!r.ok || !/text|json|xml/.test(r.headers.get('content-type') ?? '')) return 'nao_conferido';
    return estado((await r.text()).slice(0, 3_000_000), f.trecho);
  } catch {
    return 'nao_conferido';
  }
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const arq = process.argv[2];
  const fatos = JSON.parse(readFileSync(arq, 'utf8'));
  await Promise.all(fatos.map(async (f) => (f.estado = await confere(f))));
  writeFileSync(arq, JSON.stringify(fatos, null, 2));
  for (const f of fatos) console.log(`${f.id} ${f.estado} ${f.url}`);
}
