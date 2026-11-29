// Prova o check.js contra páginas locais. Uso: node teste-check.mjs
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const check = path.join(path.dirname(fileURLToPath(import.meta.url)), 'check.js');
const temp = mkdtempSync(path.join(tmpdir(), 'ux-check-'));

const pagina = (corpo) => `<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Teste</title></head>
<body><main><h1>Teste</h1>${corpo}</main></body></html>`;

// Cada botão muda a tela um pouco depois do clique, como uma resposta que ainda vem do servidor.
const depois = (nome, mudanca) =>
  `<button id="muda-${nome}" onclick="setTimeout(() => { ${mudanca} }, 800)">muda ${nome}</button>`;
const el = (id) => `document.getElementById('${id}')`;

const PAGINAS = {
  '/ok/': pagina('<p>ok</p>'),
  '/atrasado/': pagina(`<p id="aparece" hidden>chegou</p><p id="some">carregando</p><p id="fixo">antes</p>
<button id="trava">Salvar</button><button id="libera" disabled>Enviar</button>
${depois('aparece', `${el('aparece')}.hidden = false`)}
${depois('some', `${el('some')}.remove()`)}
${depois('texto', `document.querySelector('main').insertAdjacentHTML('beforeend', '<p id=novo>depois</p>')`)}
${depois('trava', `${el('trava')}.disabled = true`)}
${depois('libera', `${el('libera')}.disabled = false`)}
${depois('url', `history.pushState({}, '', '/atrasado/feito')`)}`),
  '/largo/': pagina('<div style="width:800px">largo</div>'),
  '/transbordo/': pagina(`<div id="alto" style="height:24px;width:200px">um resumo comprido que quebra em várias linhas e vaza para baixo</div>
<div id="corte" style="width:80px;overflow:hidden;white-space:nowrap">Exportar relatório completo</div>
<div id="sem-corte" style="width:80px;white-space:nowrap;text-overflow:ellipsis">reticências sem esconder o resto</div>
<div id="avo" style="width:100px;overflow:hidden"><div style="width:300px">um texto que o bloco de fora corta</div></div>
<table style="table-layout:fixed;width:240px">${'<tr><td style="white-space:nowrap">Maria Fernandes Albuquerque</td><td>Pago</td></tr>'.repeat(2)}</table>`),
  // cortes e saídas de propósito: nada aqui é transbordo
  '/justo/': pagina(`<div style="width:120px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis"><b style="display:inline-block">nome comprido que termina em reticências</b></div>
<p style="width:150px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden">um texto longo que ocupa bem mais do que duas linhas nesta caixa</p>
<div tabindex="0" style="overflow-x:auto;width:200px;white-space:nowrap">uma linha comprida que se alcança rolando para o lado</div>
<span style="position:absolute;width:1px;height:1px;overflow:hidden;white-space:nowrap">só para leitor de tela</span>
<a href="#x" style="position:absolute;left:-9999px">Pular para o conteúdo</a><span id="x" tabindex="-1">alvo</span>
<a href="#x" style="display:block;width:40px;height:40px;overflow:hidden;text-indent:-9999px;white-space:nowrap">Logotipo</a>
<div style="height:0;overflow:hidden"><p>seção fechada</p></div>
<div style="width:200px;overflow:hidden"><div style="display:flex;width:400px"><p style="width:200px">um</p><p style="width:200px">dois</p></div></div>
<h2 style="line-height:1;font-size:40px">Pedidos gjpqy</h2>
<button style="position:relative">Avisos<span style="position:absolute;top:-10px;right:-10px">3</span></button>
<div style="width:40px;visibility:hidden;white-space:nowrap">texto invisível bem comprido</div>`),
  '/erro/': pagina('<script>console.error("falha proposital")</script>'),
  '/excecao/': pagina('<script>throw new Error("excecao proposital")</script>'),
  '/celular/': pagina(
    '<style>#so-celular{display:none}@media(max-width:400px){#so-celular{display:block}}</style><p id="so-celular">celular</p>',
  ),
  '/login/': pagina(`<form action="/painel/">
<label>E-mail <input id="login-email" type="email"></label>
<label>Senha <input id="login-password" type="password"></label>
<button data-login-action="submit">Entrar</button></form>`),
  // volta para a própria tela, como um login recusado
  '/contas/entrar/': pagina(`<form action="/contas/entrar/">
<label>Usuário <input name="username"></label>
<label>Senha <input type="password"></label>
<button type="button">Mostrar senha</button><button type="submit">Entrar</button></form>`),
  '/painel/': pagina('<p>painel</p>'),
  '/grava/': pagina('<script>localStorage.setItem("visto", "1")</script>'),
  '/le/': pagina(
    '<p id="herdado" hidden>herdado</p><script>if (localStorage.getItem("visto")) document.getElementById("herdado").hidden = false</script>',
  ),
};

const servidor = createServer((req, res) => {
  const { pathname } = new URL(req.url, 'http://127.0.0.1');
  if (pathname === '/favicon.ico') return res.writeHead(204).end();
  const html = PAGINAS[pathname];
  res.writeHead(html ? 200 : 404, { 'content-type': 'text/html; charset=utf-8' });
  res.end(html ?? pagina('nada'));
});
await new Promise((resolve) => servidor.listen(0, '127.0.0.1', resolve));

function rodar(args, env) {
  const base = Object.fromEntries(
    Object.entries(process.env).filter(([chave]) => !chave.startsWith('GATEFLOW_')),
  );
  return new Promise((resolve) => {
    const filho = spawn(process.execPath, [check, ...args], {
      timeout: 60000, // um caso preso falha em vez de travar o teste
      env: {
        ...base,
        GATEFLOW_UX_CHECK_BASE_URL: `http://127.0.0.1:${servidor.address().port}`,
        GATEFLOW_UX_CHECK_SCREENSHOT_DIR: temp,
        ...env,
      },
    });
    let saida = '';
    filho.stdout.on('data', (d) => (saida += d));
    filho.stderr.on('data', (d) => (saida += d));
    filho.on('close', (codigo) => resolve({ codigo, saida }));
  });
}

let numero = 0;
function fluxo(conteudo) {
  const arquivo = path.join(temp, `fluxo-${++numero}.json`);
  writeFileSync(arquivo, JSON.stringify(conteudo));
  return ['--flow', arquivo];
}

const semRolagem = { action: 'expectNoHorizontalScroll' };
const semErro = { action: 'expectNoConsoleErrors' };
const semLogin = { GATEFLOW_UX_CHECK_NO_LOGIN: 'true' };
const estreita = { width: 360, height: 800 };
const limiteCurto = { ...semLogin, GATEFLOW_UX_CHECK_STEP_TIMEOUT: '500' };
const clicar = (nome) => ({ action: 'click', selector: `#muda-${nome}` });

// Sem clique a tela não muda: a asserção tem de falhar quando o limite do passo acaba.
const nuncaMuda = [
  [{ action: 'expectVisible', selector: '#aparece' }, 'esperava "#aparece" visível'],
  [{ action: 'expectHidden', selector: '#some' }, 'esperava "#some" escondido'],
  [{ action: 'expectText', selector: '#fixo', text: 'depois' }, 'achou "antes"'],
  [{ action: 'expectText', selector: '#novo', text: 'depois' }, 'o elemento não apareceu'],
  [{ action: 'expectDisabled', selector: '#trava' }, 'esperava "#trava" desabilitado'],
  [{ action: 'expectDisabled', selector: '#nao-existe' }, 'desabilitado, o elemento não apareceu'],
  [{ action: 'expectEnabled', selector: '#libera' }, 'esperava "#libera" habilitado'],
  [{ action: 'expectEnabled', selector: '#nao-existe' }, 'habilitado, o elemento não apareceu'],
  [{ action: 'expectHidden', selector: 'p[' }, 'passo 0 (expectHidden p[)'],
  [{ action: 'expectURL', pattern: 'feito' }, 'esperava URL contendo "feito"'],
].map(([passo, trecho]) => [`${passo.action} em ${passo.selector ?? passo.pattern} falha`,
  fluxo({ path: '/atrasado/', steps: [passo] }), limiteCurto, 1, [trecho]]);

const jaVale = { action: 'expectText', selector: '#fixo', text: 'antes' };

const casos = [
  ...nuncaMuda,
  ['as asserções esperam o conteúdo atrasado', fluxo({ path: '/atrasado/', steps: [
    clicar('aparece'), { action: 'expectVisible', selector: '#aparece' },
    clicar('some'), { action: 'expectHidden', selector: '#some' },
    clicar('texto'), { action: 'expectText', selector: '#novo', text: 'depois' },
    clicar('trava'), { action: 'expectDisabled', selector: '#trava' },
    clicar('libera'), { action: 'expectEnabled', selector: '#libera' },
    clicar('url'), { action: 'expectURL', pattern: '/atrasado/feito' },
  ] }), semLogin, 0, ['12 passo(s) concluído(s)']],
  ['limite zero vira o padrão, e o estado que já vale passa', fluxo({ path: '/atrasado/', steps: [jaVale] }),
    { ...semLogin, GATEFLOW_UX_CHECK_STEP_TIMEOUT: '0' }, 0, []],
  ['limite inválido vira o padrão, e a espera termina',
    fluxo({ path: '/atrasado/', steps: [{ action: 'expectVisible', selector: '#aparece' }] }),
    { ...semLogin, GATEFLOW_UX_CHECK_STEP_TIMEOUT: '5s' }, 1, ['esperava "#aparece" visível']],
  ['pedir a janela aberta sem janela não prende o teste', ['/ok/'],
    { ...semLogin, GATEFLOW_UX_CHECK_HEADLESS: 'true', GATEFLOW_UX_CHECK_KEEP_OPEN: 'true' }, 0,
    ['navegador: sem janela']],
  ['sem credenciais e sem a opção, continua exigindo', ['/ok/'], {}, 2, ['Faltam GATEFLOW_TEST_USER_EMAIL']],
  ['com credenciais, continua fazendo login', ['/painel/'],
    { GATEFLOW_TEST_USER_EMAIL: 'teste@exemplo.test', GATEFLOW_TEST_USER_PASSWORD: 'valor-de-teste' }, 0, ['Login OK']],
  ['login recusado em outro caminho é erro', ['/painel/'],
    { GATEFLOW_TEST_USER_EMAIL: 'teste@exemplo.test', GATEFLOW_TEST_USER_PASSWORD: 'valor-de-teste',
      GATEFLOW_UX_CHECK_LOGIN_PATH: '/contas/entrar/' }, 1, ['continuou em /contas/entrar/']],
  ['sem login, por caminhos e sem abrir janela', ['/ok/'], semLogin, 0,
    ['navegador: sem janela', 'Sem login', 'janela: 1280x720', 'console: 0 erro(s)']],
  ['sem login, duas larguras com nomes', fluxo([
    { path: '/ok/', name: 'ok-360', viewport: estreita, steps: [semRolagem, semErro] },
    { path: '/ok/', name: 'ok-1440', viewport: { width: 1440, height: 900 }, steps: [semRolagem, semErro] },
  ]), semLogin, 0, ['janela: 360x800', 'janela: 1440x900', '(ok-360)']],
  ['rolagem horizontal derruba em 360', fluxo({ path: '/largo/', viewport: estreita, steps: [semRolagem] }),
    semLogin, 1, ['rolagem horizontal: conteúdo com']],
  ['mesma página passa na largura padrão', fluxo({ path: '/largo/', steps: [semRolagem] }), semLogin, 0, []],
  ['texto fora da caixa ou cortado é avisado sem derrubar', ['/transbordo/'], semLogin, 0,
    ['transbordo: 5 ponto(s)', 'fora da caixa em div#alto', 'cortado em div#corte', 'cortado em div#avo',
      'fora da caixa em div#sem-corte', 'fora da caixa em td', '(2x)', 'Resultado: OK']],
  ['corte de propósito não é transbordo', ['/justo/'], semLogin, 0, ['transbordo: nenhum']],
  ['erro de console derruba com o passo', fluxo({ path: '/erro/', steps: [semErro] }),
    semLogin, 1, ['falha proposital']],
  ['erro de console sem o passo só é relatado', fluxo({ path: '/erro/', steps: [] }),
    semLogin, 0, ['console: 1 erro(s)', 'falha proposital']],
  ['exceção da página derruba com o passo', fluxo({ path: '/excecao/', steps: [semErro] }),
    semLogin, 1, ['excecao proposital']],
  ['erro de uma página não passa para a seguinte', fluxo([
    { path: '/erro/', steps: [] }, { path: '/ok/', steps: [semErro] },
  ]), semLogin, 0, []],
  ['janela volta ao padrão no fluxo seguinte', fluxo([
    { path: '/celular/', viewport: estreita, steps: [{ action: 'expectVisible', selector: '#so-celular' }] },
    { path: '/celular/', steps: [{ action: 'expectHidden', selector: '#so-celular' }] },
  ]), semLogin, 0, []],
  ['sem login, cada fluxo começa limpo', fluxo([
    { path: '/grava/', steps: [] }, { path: '/le/', steps: [{ action: 'expectHidden', selector: '#herdado' }] },
  ]), semLogin, 0, []],
  ['com login, o contexto segue o mesmo entre fluxos', fluxo([
    { path: '/grava/', steps: [] }, { path: '/le/', steps: [{ action: 'expectVisible', selector: '#herdado' }] },
  ]), { GATEFLOW_TEST_USER_EMAIL: 'teste@exemplo.test', GATEFLOW_TEST_USER_PASSWORD: 'valor-de-teste' }, 0, ['Login OK']],
  ['viewport inválido é erro de arquivo', fluxo({ path: '/ok/', viewport: { width: 360 }, steps: [] }),
    semLogin, 2, ['"viewport" precisa']],
];

let falhas = 0;
for (const [nome, args, env, esperado, trechos] of casos) {
  const { codigo, saida } = await rodar(args, env);
  const faltando = trechos.filter((t) => !saida.includes(t));
  const passou = codigo === esperado && faltando.length === 0;
  if (!passou) falhas++;
  console.log(`${passou ? 'ok   ' : 'FALHA'} ${nome} (exit ${codigo}, esperado ${esperado})`);
  if (!passou) console.log(`${saida}\nfaltando: ${faltando.join(' | ')}`);
}
const prints = ['ok-360.png', 'ok-1440.png'].every((f) => existsSync(path.join(temp, f)));
console.log(`${prints ? 'ok   ' : 'FALHA'} um screenshot por nome`);
if (!prints) falhas++;

servidor.close();
rmSync(temp, { recursive: true, force: true });
console.log(falhas ? `\n${falhas} falha(s)` : `\n${casos.length + 1} casos passaram`);
process.exit(falhas ? 1 : 0);
