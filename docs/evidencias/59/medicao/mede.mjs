// Compara duas formas de detectar conteúdo que sai da própria caixa: pelo tamanho (scroll*) e a do
// check.js (posição do texto), nas telas do piloto da #39, nos casos de casos.mjs e, com --paginas, em
// páginas públicas. Uso: node mede.mjs <pasta tools/ux-check> <pasta do piloto gerado> [--paginas]
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';

const [uxCheck, piloto] = process.argv.slice(2, 4).map((p) => path.resolve(p));
// A função medida é a do check.js, lida do arquivo: ele roda ao ser importado.
const codigo = readFileSync(path.join(uxCheck, 'check.js'), 'utf-8');
const inicio = codigo.indexOf('function findTextOverflow()');
const porTexto = new Function(`return ${codigo.slice(inicio, codigo.indexOf('\n}\n', inicio) + 2)}`)();
const { chromium } = createRequire(path.join(uxCheck, 'package.json'))('playwright');
const { legitimos, defeitos } = await import('./casos.mjs');

const servidor = createServer((req, res) => {
  const [, grupo, ...resto] = new URL(req.url, 'http://x').pathname.split('/');
  const nome = resto.join('/');
  const casos = { legitimo: legitimos, defeito: defeitos }[grupo];
  if (casos) {
    res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
    return res.end(`<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><style>body{font:14px/1.5 system-ui,sans-serif;margin:16px}</style><body>${casos[nome]}</body></html>`);
  }
  const arquivo = [grupo, 'comum'].map((d) => path.join(piloto, d, nome)).find((f) => nome && existsSync(f));
  if (!arquivo) return res.writeHead(nome === 'favicon.ico' ? 204 : 404).end();
  const tipo = nome.endsWith('.css') ? 'text/css' : 'text/html';
  res.writeHead(200, { 'content-type': `${tipo}; charset=utf-8` }).end(readFileSync(arquivo));
});
await new Promise((r) => servidor.listen(0, '127.0.0.1', r));
const base = `http://127.0.0.1:${servidor.address().port}`;

/** Forma ingênua: o conteúdo medido (scroll*) é maior que a caixa, em quem não rola. */
function porMedidas() {
  const achados = [];
  for (const el of document.body.querySelectorAll('*')) {
    if (!(el instanceof HTMLElement) || !el.clientWidth || !el.clientHeight) continue;
    const s = getComputedStyle(el);
    if (/auto|scroll/.test(s.overflowX + s.overflowY)) continue;
    const x = el.scrollWidth - el.clientWidth;
    const y = el.scrollHeight - el.clientHeight;
    if (x > 2 || y > 2) achados.push(`${el.tagName.toLowerCase()}.${el.className} +${x}x +${y}y`);
  }
  return achados;
}

const alvos = [
  ...['desvios', 'limpa'].flatMap((v) => ['tela.html', 'vizinha.html'].map((t) => [v, t])),
  ...Object.keys(legitimos).map((n) => ['legitimo', n]),
  ...Object.keys(defeitos).map((n) => ['defeito', n]),
];
const browser = await chromium.launch();
const linhas = [];
for (const [grupo, nome] of alvos) {
  for (const [width, height] of [[1280, 720], [375, 812]]) {
    const page = await browser.newPage({ viewport: { width, height } });
    await page.goto(`${base}/${grupo}/${nome}`, { waitUntil: 'networkidle' });
    const a = await page.evaluate(porMedidas);
    const t0 = performance.now();
    const b = await page.evaluate(porTexto);
    linhas.push({ grupo, nome, width, medidas: a, texto: b, ms: +(performance.now() - t0).toFixed(1) });
    await page.close();
  }
}

// Tela grande, para o tempo: 2000 linhas de tabela.
const page = await browser.newPage();
await page.setContent(`<table>${'<tr><td>cliente de exemplo</td><td><span>pago</span></td><td>R$ 1,00</td><td>03/11</td></tr>'.repeat(2000)}</table>`);
const t0 = performance.now();
await page.evaluate(porTexto);
const msGrande = +(performance.now() - t0).toFixed(0);
const publicas = [
  'https://getbootstrap.com/docs/5.3/examples/dashboard/',
  'https://getbootstrap.com/docs/5.3/examples/checkout/',
  'https://getbootstrap.com/docs/5.3/examples/album/',
  'https://developer.mozilla.org/en-US/docs/Web/CSS/overflow',
  'https://docs.python.org/3/library/pathlib.html',
  'https://pt.wikipedia.org/wiki/Brasil',
];
for (const url of process.argv.includes('--paginas') ? publicas : []) {
  for (const [width, height] of [[1280, 720], [375, 812]]) {
    const aba = await browser.newPage({ viewport: { width, height } });
    await aba.goto(url, { waitUntil: 'load', timeout: 30000 });
    await aba.waitForTimeout(1500);
    const medidas = (await aba.evaluate(porMedidas)).length;
    const texto = (await aba.evaluate(porTexto)).length;
    console.log(`${url} ${width}: medidas=${medidas} texto=${texto}`);
    await aba.close();
  }
}
await browser.close();
servidor.close();

for (const l of linhas) {
  console.log(`${l.grupo}/${l.nome} ${l.width}: medidas=${l.medidas.length} texto=${l.texto.length} (${l.ms}ms)`);
  for (const m of l.texto) console.log(`    texto: ${m}`);
  if (['desvios', 'limpa'].includes(l.grupo)) for (const m of l.medidas) console.log(`    medidas: ${m}`);
}
console.log(`tela com 8000 células: ${msGrande}ms`);
