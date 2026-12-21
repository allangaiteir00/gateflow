// node nota.mjs ler | fecha | regua | <nota.json> | lista
// Os juízes só dão graus de 0 a 10; a conta é daqui.
import { readFileSync, writeFileSync, readdirSync, existsSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

// critério: [peso, o que é, grau 0, grau 5, grau 10]. Ficaram os 4 que separaram sucesso de fracasso:
// escolhidos em 85 produtos, provados em 80 nunca vistos (76% contra 70% com os 11), pesos finais com os 165.
export const REGUA = {
  chegar: [0.596, 'Chegar ao cliente', 'só com anúncio caro, venda porta a porta ou dois lados cidade a cidade', 'comunidade ou busca disputada', 'quem usa mostra para outros, ou há busca/loja com intenção de compra'],
  venda: [0.435, 'Como se decide a compra', 'comitê, piloto, licitação', 'um gestor decide em semanas', 'a própria pessoa compra sozinha no cartão'],
  margem: [0.414, 'Lucro por venda', 'entregar custa quase o preço (gente, estoque, transporte), ou o preço é irrisório', 'sobra pouco, ou o preço é baixo e pago uma vez', 'quase tudo sobra e o preço é alto para o público'],
  plataforma: [0.195, 'Independência de plataforma', 'é um recurso que o dono da plataforma pode embutir', 'depende de uma API ou loja', 'independente'],
};
// base refeita em 20/12: a pergunta de hoje é mais cética que a da calibragem e afundava os graus (-2.027 reprovou
// os 44 que deram certo nos casos novos). Ajustada só nos 80 antigos julgados com esta pergunta; pesos iguais.
const BASE = -0.18;
// venda a empresas (B2B): a régua de cima reprovou todos os que deram certo. Esta foi ajustada em 22 empresas e provada
// em 19 novas, com os pesos travados antes de vê-las: 16 de 19 (a de cima, 9). Verba e entrada no setor não separaram.
export const REGUA_B2B = {
  retorno: [0.57, 'Retorno que o cliente vê', 'ganho difuso ou de longo prazo, difícil de pôr em dinheiro', 'ganho mensurável, mas leva mais de um ano ou depende de mudar o processo', 'em poucos meses o cliente vê quanto ganhou ou economizou, num número que já acompanha'],
  operacao: [0.97, 'Margem com a operação', 'cada cliente novo exige gente, frota, estoque ou capital na mesma proporção, com margem fina', 'há operação ou serviço junto, mas o software ou o dado leva a maior parte do valor', 'cresce sem custo proporcional: software ou dado que se reaproveita entre clientes'],
};
const MODELOS = {
  direta: { regua: REGUA, base: BASE, ref: 'referencia.json', quem: 'Você é um analista cético.' },
  b2b: { regua: REGUA_B2B, base: -0.49, ref: 'referencia-b2b.json', quem: 'Você é um analista cético de produtos vendidos a empresas.' },
};
for (const m of Object.values(MODELOS)) { m.K = Object.keys(m.regua); m.REF = JSON.parse(readFileSync(new URL(`./${m.ref}`, import.meta.url), 'utf8')); }
const modelo = (frente = 'direta') => { if (!MODELOS[frente]) throw new Error(`frente ${frente}`); return MODELOS[frente]; };
const SELOS = { vender: ['nenhuma', 'interesse', 'compromisso', 'dinheiro'], mim: ['nenhuma', 'a_mao', 'testou', 'habito'] };

// leitura antes da nota: entender pelo lado do cliente, tirar dúvidas com o responsável e fechar o texto dos juízes.
// Em 80 produtos, levou o acerto de 61 a 67 e o motivo certo de 6 a 11; chute de 15 a 8.
export const LER = `Você vai entender uma ideia de produto antes que juízes deem nota a ela. Leia como o cliente leria: quem compra, o que ganha (em dinheiro, tempo ou risco evitado), o que usa hoje no lugar, o que este produto faz que o atual não faz, e por que pagaria por isso. Não julgue nem dê nota.
Depois, liste as dúvidas que você teria de tirar com o responsável pela ideia para entender o produto de verdade: o que não ficou claro, o que pode ter sido lido raso, o que muda muito o valor para o cliente. Não use uma lista pronta: as dúvidas saem desta ideia. De 3 a 6, as que mais mudam o entendimento primeiro. Se o produto é vendido a empresas, uma delas é sempre: quem já pagou ou se comprometeu a pagar por ele.
Responda só com JSON: {"entendi":"um parágrafo","duvidas":["pergunta 1",...]}.`;
export const FECHA = `Você escreve a leitura final de uma ideia de produto para juízes darem nota. Junte a ideia, o que você entendeu e as respostas do responsável. O que o responsável afirma (números, clientes, planos) entra como fato, marcado "o dono diz", sem desconfiar. O que ninguém sabe ainda entra como "em aberto".
Escreva pelo lado do cliente, em até 10 frases: quem compra, o que ganha, o que usa hoje, o que este faz que o atual não faz, como vai chegar aos clientes, como a compra se decide, como entra o dinheiro e, se vende a empresas, quem já pagou ou se comprometeu a pagar. Não dê opinião nem nota.
Responda só com JSON: {"leitura":"o texto"}.`;

export const pergunta = (frente) => { const { quem, regua, K } = modelo(frente); return `${quem} Não use ferramentas: julgue só o texto recebido. O que vem marcado "o dono diz" vale como fato.
Dê um grau de 0 a 10 em cada critério, seguindo a régua à risca. Julgue esta ideia e este comprador, não o mercado em geral: o fato de o público pagar por coisas parecidas não prova que pagará por esta.
${K.map((k) => { const [, nome, z, c, d] = regua[k]; return `- ${k} (${nome}): 0 = ${z}; 5 = ${c}; 10 = ${d}.`; }).join('\n')}

Responda só com JSON: {${K.map((k) => `"${k}":0`).join(',')},"motivos":{${K.map((k) => `"${k}":"uma frase"`).join(',')}}}.`; };

function conta(graus, m = modelo()) {
  for (const k of m.K) if (!(typeof graus[k] === 'number' && graus[k] >= 0 && graus[k] <= 10)) throw new Error(`grau de ${k}: ${graus[k]}`);
  return Math.round(100 / (1 + Math.exp(-m.K.reduce((s, k) => s + m.regua[k][0] * (graus[k] - 5), m.base))));
}

export function avalia(d) {
  const m = modelo(d.frente), { K, regua: REGUA } = m;
  const selos = SELOS[d.modo];
  if (!selos) throw new Error(`modo ${d.modo}`);
  const nivel = selos.indexOf(d.selo);
  if (nivel < 0) throw new Error(`selo ${d.selo} não vale no modo ${d.modo}`);
  if (!d.juizes?.length) throw new Error('sem juízes');
  const notas = d.juizes.map((j) => conta(j, m));
  const graus = Object.fromEntries(K.map((k) => [k, q(d.juizes.map((j) => j[k]), 0.5)]));
  const nota = conta(graus, m);
  const faixa = [Math.min(...notas), Math.max(...notas)], caixa = [q(notas, 0.25), q(notas, 0.75)].map(Math.round);
  const provado = d.modo === 'mim' ? nivel >= 1 : nivel >= 2;
  let destino = provado ? 'seguir' : 'testar primeiro';
  // no modo mim a nota (chance de vender) não decide
  if (!provado && d.modo === 'vender' && nota < 50) destino = 'guardar';
  const pesa = [...K].sort((a, b) => REGUA[b][0] * (5 - graus[b]) - REGUA[a][0] * (5 - graus[a]));
  // fraco: abaixo da mediana dos produtos reais que NÃO deram certo, ou até 4
  const melhorar = pesa.filter((k) => graus[k] <= 4 || graus[k] < medRef(k, false, m));
  const fracos = melhorar.map((k) => REGUA[k][1]);
  const zona = nota > 60 ? 'confiável' : nota >= 40 ? 'risco' : 'baixa';
  return { nota, zona, chance: parecidos(nota, m), duvidosa: (nota >= 40 && nota <= 60) || (caixa[0] < 50 && caixa[1] >= 50), faixa, caixa, fracos, melhorar, graus, selo: d.selo, destino, frente: d.frente ?? 'direta' };
}

// produtos reais com nota parecida: quantos deram certo
export function parecidos(nota, m = modelo()) {
  let r = 5, v;
  do { v = m.REF.filter((p) => Math.abs(p.nota - nota) <= r); r++; } while (v.length < 15 && r < 30);
  return { de: nota - r + 1, ate: nota + r - 1, total: v.length, certos: v.filter((p) => p.certo).length };
}

const q = (v, f) => { const s = [...v].sort((a, b) => a - b), i = f * (s.length - 1), b = Math.floor(i); return s[b] + (s[Math.min(b + 1, s.length - 1)] - s[b]) * (i - b); };

// box plot DO PRODUTO: a nota e cada critério com as notas dos juízes; os produtos reais entram como padrão (medianas)
const medRef = (k, c, m = modelo()) => q(m.REF.filter((p) => p.certo === c).map((p) => p.graus[k]), 0.5);
export function svg(juizes, frente) {
  const m = modelo(frente), { K, regua: REGUA } = m;
  const W = 720, L = 48, x10 = (g) => 200 + g * 46, x100 = (n) => 200 + n * 4.6, H = 150 + K.length * L;
  const caixa = (v, X, y, rot, fmt) => { const [a, b, m, c, d] = [0, 0.25, 0.5, 0.75, 1].map((f) => q(v, f)); return `<g><title>${rot}: mediana ${fmt(m)}, metade dos juízes entre ${fmt(b)} e ${fmt(c)}, de ${fmt(a)} a ${fmt(d)}</title><line x1="${X(a)}" x2="${X(d)}" y1="${y}" y2="${y}" class="k" stroke-width="2"/><rect x="${X(b)}" y="${y - 8}" width="${Math.max(3, X(c) - X(b))}" height="16" rx="4" class="c" stroke-width="2"/><line x1="${X(m)}" x2="${X(m)}" y1="${y - 8}" y2="${y + 8}" class="k" stroke-width="4"/>${v.map((n) => `<circle cx="${X(n)}" cy="${y}" r="3" class="p"/>`).join('')}<rect x="${X(a) - 10}" y="${y - 12}" width="${X(d) - X(a) + 20}" height="24" fill="transparent"/></g>`; };
  const marca = (X, v, y, cl, rot) => `<g><title>${rot}</title><path d="M${X(v)} ${y - 13}l-6 -8h12z" class="${cl}"/></g>`;
  const notas = juizes.map((j) => conta(j, m)), f0 = (n) => n.toFixed(0), f1 = (n) => n.toFixed(1);
  const lg = `<rect x="0" y="4" width="12" height="12" rx="3" class="c"/><text x="18" y="15" class="s">notas desta ideia (cada ponto, um juiz)</text><path d="M276 6h12l-6 9z" class="s1"/><text x="294" y="15" class="s">mediana dos reais que deram certo</text><path d="M500 6h12l-6 9z" class="s2"/><text x="518" y="15" class="s">dos que não deram</text>`;
  const topo = `<text x="0" y="74" class="t" font-weight="600">Nota</text><line x1="${x100(50)}" x2="${x100(50)}" y1="52" y2="92" class="g2" stroke-dasharray="3 3"/>${[0, 25, 50, 75, 100].map((n) => `<text x="${x100(n)}" y="46" class="s" text-anchor="middle">${n}</text>`).join('')}${caixa(notas, x100, 70, `Nota dos ${notas.length} juízes`, f0)}`;
  const linhas = K.map((k, i) => { const y = 150 + i * L; return `<text x="0" y="${y + 4}" class="t">${REGUA[k][1]}</text>${marca(x10, medRef(k, true, m), y, 's1', `Mediana dos reais que deram certo: ${f1(medRef(k, true, m))}`)}${marca(x10, medRef(k, false, m), y, 's2', `Mediana dos que não deram: ${f1(medRef(k, false, m))}`)}${caixa(juizes.map((j) => j[k]), x10, y, REGUA[k][1], f1)}`; }).join('');
  const eixo = [0, 2, 4, 6, 8, 10].map((g) => `<line x1="${x10(g)}" x2="${x10(g)}" y1="118" y2="${130 + K.length * L}" class="g"/><text x="${x10(g)}" y="114" class="s" text-anchor="middle">${g}</text>`).join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="Box plot da nota e dos critérios"><style>
.t{fill:#191919;font:13px system-ui,sans-serif}.s{fill:#666;font:11px system-ui,sans-serif}.k{stroke:#191919}.c{fill:#19191930;stroke:#191919}.p{fill:#191919}.g{stroke:#eee}.g2{stroke:#666}.s1{fill:#257de0}.s2{fill:#f47230}
@media (prefers-color-scheme:dark){.t{fill:#efefef}.s{fill:#9c9c9c}.k{stroke:#efefef}.c{fill:#efefef30;stroke:#efefef}.p{fill:#efefef}.g{stroke:#2a2a2a}.g2{stroke:#9c9c9c}.s1{fill:#338ced}.s2{fill:#e76624}}</style>${lg}${topo}${eixo}${linhas}</svg>`;
}
export const grafico = (nome, juizes, frente) => `<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><title>${nome}: box plot</title><style>body{font:14px system-ui,sans-serif;margin:24px}@media (prefers-color-scheme:dark){body{background:#191919;color:#efefef}}</style><h2>${nome}: o que ${juizes.length} juízes deram</h2>${svg(juizes, frente)}</html>`;

// o MD da entrega: conclusão, box plot, critérios com o porquê e, se houver, as melhorias simuladas
export function relatorio(d, r) {
  const m = modelo(d.frente), { K, regua: REGUA } = m, b2b = d.frente === 'b2b';
  const f1 = (n) => n.toFixed(1).replace('.', ',');
  const perto = (k) => [...d.juizes].sort((a, b) => Math.abs(a[k] - r.graus[k]) - Math.abs(b[k] - r.graus[k]))[0];
  const c = r.chance;
  const linhas = [
    `# ${d.nome}`, '',
    ...(d.entendi ? ['## O que entendi do produto', '', d.entendi, ''] : []),
    '## Em poucas palavras', '',
    `${{ 'confiável': 'A ideia tem cara de produto que vende.', risco: 'A ideia está no meio do caminho: pode dar certo ou não.', baixa: 'Do jeito que está descrita, a ideia tem pouca chance de vender.' }[r.zona]} De ${r.chance.total} produtos reais que tiveram nota parecida, ${r.chance.certos} deram certo.${{ testar: ' Vale um teste barato antes de construir.', 'testar primeiro': ' Vale um teste barato antes de construir.', guardar: ' Melhor guardar até aparecer um sinal de que alguém pagaria.', seguir: ' Dá para seguir.' }[r.destino] ?? ''}`, '',
    '## Os números', '',
    `**Nota ${r.nota}** (zona ${r.zona}) · juízes de ${r.faixa[0]} a ${r.faixa[1]} · **${c.certos} de ${c.total}** produtos reais com nota de ${c.de} a ${c.ate} deram certo · destino: **${r.destino}**${r.duvidosa ? ' · duvidosa: não separa boa de ruim, o caminho é testar' : ''}`, '',
    b2b
      ? 'Régua de venda a empresas. A nota mede a chance de **dar certo** como negócio. Em 41 empresas reais acertou 35: acima de 60, 19 de 22; abaixo de 40, 15 de 16; de 40 a 60, 1 de 3. Ponto cego: software barato de operar que ninguém compra; por isso a leitura pergunta quem já pagou.'
      : 'A nota mede a chance de **vender** no começo, não se a empresa vai durar. Acima de 60 acertou 88% em produtos reais; de 40 a 60, 60%; abaixo de 40, 77%.', '',
    '![Box plot da nota e dos critérios](boxplot.svg)', '',
    '## Por que essa nota', '', `${b2b ? 'Dois pontos pesam na chance de um produto vendido a empresas dar certo' : 'Quatro pontos pesam na chance de um produto vender no começo'}. Cada um vai de 0 a 10; ao lado, o que tiveram os produtos reais.`, '',
    '| Critério | Esta ideia | Juízes | Reais que deram certo | Não deram | Por quê |', '|---|---|---|---|---|---|',
    ...K.map((k) => { const v = d.juizes.map((j) => j[k]); return `| ${REGUA[k][1]} | **${f1(r.graus[k])}** | ${Math.min(...v)} a ${Math.max(...v)} | ${f1(medRef(k, true, m))} | ${f1(medRef(k, false, m))} | ${(perto(k).motivos?.[k] ?? '').replace(/\|/g, '/')} |`; }),
  ];
  if (d.melhorias?.length) {
    linhas.push('', '## O que melhorar', '', 'Simulação: a mesma ideia com a mudança, julgada de novo por 5 juízes. Mostra qual mudança mais pesa; não é prova.', '', '| Critério | Mudança | Nota | Chance real |', '|---|---|---|---|');
    for (const x of d.melhorias) { const n = conta(Object.fromEntries(K.map((k) => [k, q(x.juizes.map((j) => j[k]), 0.5)])), m), p = parecidos(n, m); linhas.push(`| ${REGUA[x.criterio]?.[1] ?? x.criterio} | ${x.mudanca.replace(/\|/g, '/')} | ${r.nota} → **${n}** | ${p.certos} de ${p.total} |`); }
  }
  return `${linhas.join('\n')}\n`;
}

function lista(raiz) {
  if (!existsSync(raiz)) return 'nenhuma ideia ainda';
  const linhas = readdirSync(raiz)
    .map((n) => join(raiz, n, 'resultado.json'))
    .filter(existsSync)
    .map((p) => JSON.parse(readFileSync(p, 'utf8')))
    .sort((a, b) => b.nota - a.nota)
    .map((r) => `${r.nome}: ${r.nota} de 100 · prova: ${r.selo} · ${r.destino}`);
  return linhas.join('\n') || 'nenhuma ideia ainda';
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const arg = process.argv[2];
  if (arg === 'lista') console.log(lista(join(homedir(), 'ideias')));
  else if (arg === 'regua') console.log(pergunta(process.argv[3]));
  else if (arg === 'ler') console.log(LER);
  else if (arg === 'fecha') console.log(FECHA);
  else {
    const d = JSON.parse(readFileSync(arg, 'utf8'));
    const r = { nome: d.nome, ...avalia(d) };
    writeFileSync(join(arg, '..', 'resultado.json'), JSON.stringify(r, null, 2));
    writeFileSync(join(arg, '..', 'boxplot.svg'), svg(d.juizes, d.frente));
    writeFileSync(join(arg, '..', 'nota.md'), relatorio({ nome: 'Ideia', ...d }, r));
    console.log(JSON.stringify(r, null, 2));
  }
}
