/**
 * Ferramenta do plugin yuni (tools/ux-check) — não faz parte do projeto testado.
 * Usuário, senha e URL vêm do "env" do .claude/settings.local.json do projeto.
 * Loga com o usuário fixo de teste (env YUNI_TEST_USER_EMAIL/YUNI_TEST_USER_PASSWORD)
 * no servidor de dev real e roda uma checagem visual + de UX (axe-core) em cada
 * tela passada como argumento, e opcionalmente um fluxo de interação declarativo
 * (preencher, clicar, esperar) antes da checagem. Site sem login (ex.: estático):
 * YUNI_UX_CHECK_NO_LOGIN=true dispensa usuário, senha e a tela de login, e cada fluxo
 * começa num contexto de navegador novo (sem cache nem armazenamento do anterior).
 *
 * Uso (páginas estáticas, sem interação):
 *   node check.js /rota-1/ /rota-2/
 *
 * Uso (fluxo de interação, sem escrever Playwright novo por issue — descreva os
 * passos em JSON e a ferramenta executa; ver PASSOS SUPORTADOS abaixo):
 *   node check.js --flow caminho/para/fluxo.json
 *
 *   fluxo.json aceita um objeto único ou uma lista de objetos:
 *   {
 *     "path": "/configuracoes/",
 *     "steps": [
 *       { "action": "fill", "selector": "#campo-horario", "value": "18:00" },
 *       { "action": "click", "selector": "[data-acao=\"salvar\"]" },
 *       { "action": "waitForText", "text": "Parâmetros salvos." },
 *       { "action": "expectDisabled", "selector": "[data-acao=\"salvar\"]" }
 *     ]
 *   }
 *
 *   Campos opcionais de cada fluxo:
 *     "viewport": { "width": 360, "height": 800 }  — tamanho da janela (default 1280x720)
 *     "name": "inicio-360"  — nome no relatório e no screenshot final; use quando dois
 *                            fluxos têm o mesmo "path"
 *
 * PASSOS SUPORTADOS (action):
 *   fill            { selector, value }        — preenche um campo de texto/número/hora
 *   upload          { selector, path }         — escolhe o arquivo de um <input type="file"> (path absoluto)
 *   selectOption    { selector, value }        — escolhe uma opção de <select>
 *   check / uncheck { selector }               — marca/desmarca checkbox
 *   click           { selector }               — clica (também serve pra abas, segmentados)
 *   press           { selector, key }          — uma tecla (ex.: "Enter", "Escape")
 *   waitForSelector { selector, state? }       — espera aparecer/sumir (state: visible|hidden|attached|detached, default visible)
 *   waitForText     { text }                   — espera um texto aparecer em qualquer lugar da página
 *   expectVisible   { selector }               — falha se não ficar visível
 *   expectHidden    { selector }               — falha se continuar visível
 *   expectText      { selector, text }         — falha se o texto do elemento não vier a conter `text`
 *   expectDisabled  { selector }                — falha se o elemento não ficar desabilitado
 *   expectEnabled   { selector }                — falha se o elemento não ficar habilitado
 *   expectURL       { pattern }                — falha se a URL não vier a conter `pattern`
 *   hover           { selector }               — move o mouse para o centro do elemento
 *   capture         { name }                   — print da janela nesse ponto do fluxo (<name>.png)
 *   scrollIntoTop   { selector }             — rola até o elemento ficar no topo da janela
 *   expectClearOfPointer { selector }          — falha se o elemento cruzar a área da seta do
 *                                                mouse (20x32px a partir do último `hover`)
 *   expectNoHorizontalScroll {}                 — falha se a página for mais larga que a janela
 *   expectNoConsoleErrors    {}                 — falha se houve erro no console ou exceção na
 *                                                página desde que ela foi aberta
 *
 * expectVisible, expectHidden, expectText, expectDisabled, expectEnabled e expectURL esperam
 * até o limite do passo e passam no primeiro instante em que o estado vale. expectNoConsoleErrors,
 * expectNoHorizontalScroll e capture olham a tela na hora. Antes deles, e para conferir que algo
 * não surge depois de uma ação, espere o sinal de que ela terminou (waitForText ou waitForSelector).
 *
 * Erros de console aparecem sempre no relatório; só derrubam o resultado pelo passo
 * `expectNoConsoleErrors`.
 *
 * `transbordo` no relatório: texto que, no estado final da tela, sai da própria caixa ou é cortado
 * por uma caixa acima. É aviso e não muda o resultado. Não pega sobreposição sem transbordo nem
 * imagem fora da caixa.
 *
 * Cada passo tem timeout próprio (5s); um passo que falha para o fluxo ali (os passos
 * seguintes não rodam), mas a checagem de acessibilidade e o screenshot ainda rodam em
 * cima do estado em que a página ficou — o objetivo é sempre devolver sinal, mesmo numa
 * falha no meio do fluxo.
 *
 * Env:
 *   YUNI_UX_CHECK_BASE_URL      default http://127.0.0.1:8000
 *   YUNI_TEST_USER_EMAIL        obrigatório, salvo com YUNI_UX_CHECK_NO_LOGIN=true
 *   YUNI_TEST_USER_PASSWORD     obrigatório, salvo com YUNI_UX_CHECK_NO_LOGIN=true
 *   YUNI_UX_CHECK_NO_LOGIN      default false — "true" abre as telas direto, sem login
 *   YUNI_UX_CHECK_SCREENSHOT_DIR  default screenshots/<pasta do projeto> (relativo a este
 *                              arquivo) — um diretório por projeto, fora do repositório
 *   YUNI_UX_CHECK_LOGIN_PATH    default /login/ — o login deu certo quando a URL sai dele
 *   YUNI_UX_CHECK_LOGIN_EMAIL   seletor do campo de e-mail ou usuário; default: o primeiro
 *                              input visível com type="email", name="email" ou name="username"
 *   YUNI_UX_CHECK_LOGIN_PASSWORD  seletor do campo de senha; default: input visível com
 *                              type="password"
 *   YUNI_UX_CHECK_LOGIN_SUBMIT  seletor do botão; default: o botão de envio do formulário
 *                              que tem o campo de senha
 *   YUNI_UX_CHECK_HEADLESS      default true — o navegador roda sem janela, sem ocupar a
 *                              tela, e os prints saem igual; "false" abre a janela, quando o
 *                              dev quiser acompanhar o teste ao vivo.
 *   YUNI_UX_CHECK_STEP_TIMEOUT  default 5000 (ms) — teto por passo do fluxo; suba numa
 *                              tela cuja consulta demora mais que isso. Zero ou valor
 *                              inválido vira o default.
 *   YUNI_UX_CHECK_SLOWMO        default 250 (ms) — pausa entre cada ação do Playwright,
 *                              só em modo visível, pra dar tempo de acompanhar o clique/
 *                              preenchimento; "0" desliga a pausa.
 *   YUNI_UX_CHECK_KEEP_OPEN     default false — "true" deixa a janela aberta no fim do
 *                              fluxo, na tela em que ele parou, pro dev navegar;
 *                              o relatório sai quando a janela é fechada. Abre a janela se
 *                              HEADLESS não estiver definido; ignorado com HEADLESS=true.
 */
import { chromium, errors } from 'playwright';
import AxeBuilder from '@axe-core/playwright';
import { mkdirSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// variáveis com o nome antigo do plugin continuam valendo
for (const chave of Object.keys(process.env)) {
  if (chave.startsWith('GATEFLOW_')) process.env[chave.replace('GATEFLOW_', 'YUNI_')] ??= process.env[chave];
}

const __dirname = path.dirname(fileURLToPath(import.meta.url));

const BASE_URL = process.env.YUNI_UX_CHECK_BASE_URL || 'http://127.0.0.1:8000';
const EMAIL = process.env.YUNI_TEST_USER_EMAIL;
const PASSWORD = process.env.YUNI_TEST_USER_PASSWORD;
const SCREENSHOT_DIR =
  process.env.YUNI_UX_CHECK_SCREENSHOT_DIR ||
  path.join(__dirname, 'screenshots', path.basename(process.cwd()));
const LOGIN_PATH = process.env.YUNI_UX_CHECK_LOGIN_PATH || '/login/';
const LOGIN_EMAIL =
  process.env.YUNI_UX_CHECK_LOGIN_EMAIL ||
  'input[type="email"]:visible, input[name="email"]:visible, input[name="username"]:visible';
const LOGIN_PASSWORD =
  process.env.YUNI_UX_CHECK_LOGIN_PASSWORD || 'input[type="password"]:visible';
const LOGIN_SUBMIT =
  process.env.YUNI_UX_CHECK_LOGIN_SUBMIT ||
  'form:has(input[type="password"]) :is(button:not([type]), [type="submit"]):visible';
const REQUESTED_TIMEOUT = Number(process.env.YUNI_UX_CHECK_STEP_TIMEOUT);
// Ausente, zero ou inválido vira o padrão: sem um limite finito, a espera não termina.
const STEP_TIMEOUT_MS =
  REQUESTED_TIMEOUT > 0 && Number.isFinite(REQUESTED_TIMEOUT) ? REQUESTED_TIMEOUT : 5000;
const WANTS_KEEP_OPEN = process.env.YUNI_UX_CHECK_KEEP_OPEN === 'true';
// A janela só aparece quando pedida: HEADLESS=false, ou KEEP_OPEN=true sem HEADLESS definido.
const HEADLESS = process.env.YUNI_UX_CHECK_HEADLESS
  ? process.env.YUNI_UX_CHECK_HEADLESS !== 'false'
  : !WANTS_KEEP_OPEN;
const SLOW_MO_MS = HEADLESS ? 0 : Number(process.env.YUNI_UX_CHECK_SLOWMO ?? 250);
const KEEP_OPEN = !HEADLESS && WANTS_KEEP_OPEN;
const NO_LOGIN = process.env.YUNI_UX_CHECK_NO_LOGIN === 'true';
const DEFAULT_VIEWPORT = { width: 1280, height: 720 };

const args = process.argv.slice(2);
const flowIndex = args.indexOf('--flow');
const flowFile = flowIndex >= 0 ? args[flowIndex + 1] : null;
const paths = flowIndex >= 0 ? [] : args;

if (!NO_LOGIN && (!EMAIL || !PASSWORD)) {
  console.error(
    'Faltam YUNI_TEST_USER_EMAIL / YUNI_TEST_USER_PASSWORD no ambiente ' +
      '(configure em .claude/settings.local.json → "env"). ' +
      'Site sem login: YUNI_UX_CHECK_NO_LOGIN=true.',
  );
  process.exit(2);
}

if (paths.length === 0 && !flowFile) {
  console.error(
    'Uso: node check.js <path1> [path2] ...  (ex.: /inicio/)\n' +
      '  ou: node check.js --flow caminho/para/fluxo.json',
  );
  process.exit(2);
}

const IMPACT_ORDER = { critical: 0, serious: 1, moderate: 2, minor: 3 };

async function login(page) {
  const t0 = Date.now();
  await page.goto(`${BASE_URL}${LOGIN_PATH}`, { waitUntil: 'domcontentloaded' });
  // Lido depois do goto: a própria tela de login pode redirecionar. O hash só conta em rota por hash.
  const loginUrl = new URL(page.url());
  const route = (url) => (loginUrl.hash ? url.pathname + url.hash : url.pathname);
  const loginRoute = route(loginUrl);
  const prefix = loginRoute.endsWith('/') ? loginRoute : `${loginRoute}/`;
  const leftLogin = (url) =>
    route(url) !== loginRoute && (prefix === '/' || !route(url).startsWith(prefix));

  await page.fill(LOGIN_EMAIL, EMAIL);
  await page.fill(LOGIN_PASSWORD, PASSWORD);
  await page.click(LOGIN_SUBMIT);

  try {
    await page.waitForURL(leftLogin, { timeout: 8000 });
  } catch {
    const alert = await page
      .locator('.toast, [role="alert"]')
      .first()
      .textContent({ timeout: 1000 })
      .catch(() => null);
    throw new Error(`Login falhou (continuou em ${loginRoute}). Aviso: ${alert || '(nenhum)'}`);
  }
  return Date.now() - t0;
}

// Área ocupada pela seta padrão do mouse a partir do ponto apontado (px).
const POINTER_W = 20;
const POINTER_H = 32;
let lastPointer = null;
// Erros de console e exceções da página aberta; zerado a cada navegação.
const consoleErrors = [];

/**
 * Repete a conferência até ela valer ou o limite do passo acabar. `check` recebe o tempo que
 * resta, para a leitura do elemento não esperar além dele; outro erro (seletor inválido) sobe na hora.
 * `failure` recebe `false` quando nenhuma leitura respondeu (o elemento não apareceu).
 */
async function waitUntil(page, check, failure) {
  const deadline = Date.now() + STEP_TIMEOUT_MS;
  let answered = false;
  for (;;) {
    try {
      const ok = await check({ timeout: Math.max(deadline - Date.now(), 1) });
      answered = true;
      if (ok) return;
    } catch (err) {
      if (!(err instanceof errors.TimeoutError)) throw err;
    }
    if (Date.now() >= deadline) throw new Error(failure(answered));
    await page.waitForTimeout(100);
  }
}

/** Executa um passo declarativo do fluxo; lança erro com o índice/ação em caso de falha. */
async function runStep(page, step, index) {
  const opts = { timeout: STEP_TIMEOUT_MS };
  switch (step.action) {
    case 'fill':
      await page.fill(step.selector, step.value, opts);
      return;
    case 'upload':
      await page.setInputFiles(step.selector, step.path, opts);
      return;
    case 'selectOption':
      await page.selectOption(step.selector, step.value, opts);
      return;
    case 'check':
      await page.check(step.selector, opts);
      return;
    case 'uncheck':
      await page.uncheck(step.selector, opts);
      return;
    case 'click':
      await page.click(step.selector, opts);
      return;
    case 'press':
      await page.press(step.selector, step.key, opts);
      return;
    case 'waitForSelector':
      await page.waitForSelector(step.selector, { state: step.state || 'visible', ...opts });
      return;
    case 'waitForText':
      await page.getByText(step.text).first().waitFor({ state: 'visible', ...opts });
      return;
    case 'expectVisible':
      await waitUntil(
        page,
        () => page.locator(step.selector).first().isVisible(),
        () => `esperava "${step.selector}" visível`,
      );
      return;
    case 'expectHidden':
      await waitUntil(
        page,
        async () => !(await page.locator(step.selector).first().isVisible()),
        () => `esperava "${step.selector}" escondido`,
      );
      return;
    case 'expectText': {
      let text = '';
      await waitUntil(
        page,
        async (left) => {
          text = (await page.locator(step.selector).first().textContent(left)) || '';
          return text.includes(step.text);
        },
        (found) =>
          `esperava "${step.text}" em "${step.selector}", ` +
          (found ? `achou "${text.trim()}"` : 'o elemento não apareceu'),
      );
      return;
    }
    case 'expectDisabled':
      await waitUntil(
        page,
        (left) => page.locator(step.selector).first().isDisabled(left),
        (found) =>
          `esperava "${step.selector}" desabilitado${found ? '' : ', o elemento não apareceu'}`,
      );
      return;
    case 'expectEnabled':
      await waitUntil(
        page,
        async (left) => !(await page.locator(step.selector).first().isDisabled(left)),
        (found) =>
          `esperava "${step.selector}" habilitado${found ? '' : ', o elemento não apareceu'}`,
      );
      return;
    case 'expectURL':
      await waitUntil(
        page,
        () => page.url().includes(step.pattern),
        () => `esperava URL contendo "${step.pattern}", achou "${page.url()}"`,
      );
      return;
    case 'hover': {
      const target = page.locator(step.selector).first();
      await target.hover(opts);
      const box = await target.boundingBox(opts);
      if (!box) throw new Error(`"${step.selector}" sem caixa (invisível?)`);
      lastPointer = { x: box.x + box.width / 2, y: box.y + box.height / 2 };
      return;
    }
    case 'capture': {
      mkdirSync(SCREENSHOT_DIR, { recursive: true });
      const file = path.join(SCREENSHOT_DIR, `${step.name}.png`);
      await page.screenshot({ path: file });
      console.log(`  capture: ${file}`);
      return;
    }
    case 'scrollIntoTop':
      await page.locator(step.selector).first().evaluate((el) => el.scrollIntoView({ block: 'start' }));
      return;
    case 'expectClearOfPointer': {
      if (!lastPointer) throw new Error('expectClearOfPointer sem hover anterior');
      const box = await page.locator(step.selector).first().boundingBox({ timeout: STEP_TIMEOUT_MS });
      if (!box) throw new Error(`"${step.selector}" sem caixa (invisível?)`);
      const p = { x1: lastPointer.x, y1: lastPointer.y, x2: lastPointer.x + POINTER_W, y2: lastPointer.y + POINTER_H };
      const hit = box.x < p.x2 && box.x + box.width > p.x1 && box.y < p.y2 && box.y + box.height > p.y1;
      const where = `balão ${Math.round(box.x)},${Math.round(box.y)} ${Math.round(box.width)}x${Math.round(box.height)}; ponteiro em ${Math.round(p.x1)},${Math.round(p.y1)}`;
      if (hit) throw new Error(`o ponteiro cobre o balão (${where})`);
      console.log(`  ok: ponteiro fora do balão (${where})`);
      return;
    }
    case 'expectNoHorizontalScroll': {
      const { content, viewport } = await page.evaluate(() => ({
        content: document.documentElement.scrollWidth,
        viewport: document.documentElement.clientWidth,
      }));
      if (content > viewport) {
        throw new Error(`rolagem horizontal: conteúdo com ${content}px numa área de ${viewport}px`);
      }
      return;
    }
    case 'expectNoConsoleErrors':
      if (consoleErrors.length > 0) {
        throw new Error(`${consoleErrors.length} erro(s) no console: ${consoleErrors.join(' | ')}`);
      }
      return;
    default:
      throw new Error(`ação de passo desconhecida: "${step.action}" (passo ${index})`);
  }
}

const OVERFLOW_LIMIT = 10;

/**
 * Roda dentro da página: compara a posição de cada trecho de texto visível com a própria caixa e
 * com as caixas acima que cortam. Rolagem, reticências, limite de linhas, texto só para leitor de
 * tela e seção fechada são de propósito e ficam de fora.
 */
function findTextOverflow() {
  const found = new Map();
  const label = (el) => {
    if (el.id) return `${el.localName}#${el.id}`;
    return el.localName + [...el.classList].slice(0, 3).map((c) => `.${c}`).join('');
  };
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const range = document.createRange();
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.textContent.trim();
    const parent = node.parentElement;
    if (!text || !parent || parent.closest('script,style,noscript,select,textarea,svg')) continue;
    if (!parent.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
    range.selectNodeContents(node);
    const rects = [...range.getClientRects()].filter((r) => r.width > 0 && r.height > 0);
    let own = true;
    for (let el = parent; el && el !== document.body; el = el.parentElement) {
      const style = getComputedStyle(el);
      if (style.display === 'inline' || style.display === 'contents') continue;
      if (el.clientWidth <= 1 || el.clientHeight <= 1) break;
      // Reticências só valem em caixa que corta; sem isso o texto vaza do mesmo jeito.
      const ellipsis = style.textOverflow === 'ellipsis' && style.overflowX !== 'visible';
      if (ellipsis || style.webkitLineClamp !== 'none') break;
      const scrollsX = /auto|scroll/.test(style.overflowX);
      const scrollsY = /auto|scroll/.test(style.overflowY);
      const clipsX = /hidden|clip/.test(style.overflowX);
      const clipsY = /hidden|clip/.test(style.overflowY);
      if (own || clipsX || clipsY) {
        const box = el.getBoundingClientRect();
        for (const r of rects) {
          const x = Math.max(box.left - r.left, r.right - box.right);
          const y = Math.max(box.top - r.top, r.bottom - box.bottom);
          // A área da fonte passa um pouco da altura de linha: na vertical, só vale acima de um terço.
          const outX = x > 2 && !scrollsX;
          const outY = y > Math.max(4, r.height / 3) && !scrollsY;
          if (!outX && !outY) continue;
          // Inteiro fora de uma caixa que corta é conteúdo guardado (carrossel, seção fechada).
          const inside =
            r.right > box.left && r.left < box.right && r.bottom > box.top && r.top < box.bottom;
          if ((clipsX || clipsY) && !inside) continue;
          // Antes do começo da página é texto escondido de propósito.
          if (r.right + window.scrollX < 0 || r.bottom + window.scrollY < 0) continue;
          const kind = (outX && clipsX) || (outY && clipsY) ? 'cortado' : 'fora da caixa';
          const key = `${kind} em ${label(el)}`;
          const entry = found.get(key) ?? {
            message: `${key}: "${text.slice(0, 40)}" (${Math.round(outX ? x : y)}px ${outX ? 'na largura' : 'na altura'})`,
            elements: new Set(),
          };
          entry.elements.add(el);
          found.set(key, entry);
        }
      }
      own = false;
      // Daqui para cima o elemento está fora do fluxo, ou o trecho se alcança rolando.
      if (style.position === 'absolute' || style.position === 'fixed' || scrollsX || scrollsY) break;
    }
  }
  return [...found.values()].map(
    ({ message, elements }) => (elements.size > 1 ? `${message} (${elements.size}x)` : message),
  );
}

/** Abre um contexto novo do navegador e passa a anotar os erros da página. */
async function openPage(browser) {
  const context = await browser.newContext();
  const page = await context.newPage();
  page.on('console', (msg) => {
    if (msg.type() !== 'error') return;
    const { url } = msg.location();
    consoleErrors.push(url ? `${msg.text()} (${url})` : msg.text());
  });
  page.on('pageerror', (err) => consoleErrors.push(err.message));
  return page;
}

async function checkPage(page, urlPath, steps = [], { name, viewport } = {}) {
  const target = `${BASE_URL}${urlPath}`;
  const size = viewport || DEFAULT_VIEWPORT;
  await page.setViewportSize(size);
  lastPointer = null;
  consoleErrors.length = 0;
  const t0 = Date.now();
  const response = await page.goto(target, { waitUntil: 'networkidle', timeout: 15000 });
  const loadMs = Date.now() - t0;
  const status = response ? response.status() : null;

  let stepError = null;
  for (let i = 0; i < steps.length; i++) {
    try {
      await runStep(page, steps[i], i);
    } catch (err) {
      stepError = `passo ${i} (${steps[i].action} ${steps[i].selector || ''}): ${err.message}`;
      break;
    }
  }

  // Só aviso: se a conferência falhar, o resto do relatório continua valendo.
  const overflow = await page
    .evaluate(findTextOverflow)
    .then((list) => ({ list }))
    .catch((err) => ({ error: err.message }));

  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'best-practice'])
    .analyze();

  const violations = results.violations
    .slice()
    .sort((a, b) => IMPACT_ORDER[a.impact ?? 'minor'] - IMPACT_ORDER[b.impact ?? 'minor'])
    .map((v) => ({
      id: v.id,
      impact: v.impact,
      help: v.help,
      helpUrl: v.helpUrl,
      nodes: v.nodes.slice(0, 5).map((n) => n.target.join(' ')),
      nodeCount: v.nodes.length,
    }));

  mkdirSync(SCREENSHOT_DIR, { recursive: true });
  const screenshotName =
    (name || urlPath).replace(/[^a-z0-9-]+/gi, '_').replace(/^_|_$/g, '') || 'root';
  const screenshotPath = path.join(SCREENSHOT_DIR, `${screenshotName}.png`);
  await page.screenshot({ path: screenshotPath, fullPage: true });

  const focusStillDefault = await page.evaluate(
    () => document.activeElement === document.body,
  );

  return {
    urlPath,
    name,
    viewport: size,
    status,
    loadMs,
    violations,
    screenshotPath,
    focusStillDefault,
    stepError,
    stepCount: steps.length,
    consoleErrors: [...consoleErrors],
    overflow,
  };
}

function loadFlows(file) {
  const raw = JSON.parse(readFileSync(file, 'utf-8'));
  const list = Array.isArray(raw) ? raw : [raw];
  for (const flow of list) {
    if (!flow.path || !Array.isArray(flow.steps)) {
      throw new Error('cada fluxo precisa de "path" (string) e "steps" (lista)');
    }
    const { viewport } = flow;
    if (viewport !== undefined && !(viewport?.width > 0 && viewport?.height > 0)) {
      throw new Error('"viewport" precisa de "width" e "height" maiores que zero');
    }
  }
  return list;
}

async function main() {
  let flows = [];
  if (flowFile) {
    try {
      flows = loadFlows(flowFile);
    } catch (err) {
      console.error(`ERRO NO ARQUIVO DE FLUXO: ${err.message}`);
      process.exit(2);
    }
  }

  console.log(`navegador: ${HEADLESS ? 'sem janela' : 'visível'}`);
  const browser = await chromium.launch({ headless: HEADLESS, slowMo: SLOW_MO_MS });
  let page = await openPage(browser);

  if (NO_LOGIN) {
    console.log('Sem login (YUNI_UX_CHECK_NO_LOGIN=true)\n');
  } else {
    let loginMs;
    try {
      loginMs = await login(page);
    } catch (err) {
      console.error(`ERRO NO LOGIN: ${err.message}`);
      await browser.close();
      process.exit(1);
    }
    console.log(`Login OK em ${loginMs}ms como ${EMAIL}\n`);
  }

  const targets = flowFile
    ? flows.map((f) => ({ urlPath: f.path, steps: f.steps, name: f.name, viewport: f.viewport }))
    : paths.map((p) => ({ urlPath: p, steps: [] }));

  const reports = [];
  for (const [index, { urlPath, steps, name, viewport }] of targets.entries()) {
    // Sem login não há sessão a preservar entre um fluxo e outro.
    if (NO_LOGIN && index > 0) {
      await page.context().close();
      page = await openPage(browser);
    }
    try {
      reports.push(await checkPage(page, urlPath, steps, { name, viewport }));
    } catch (err) {
      reports.push({ urlPath, name, error: err.message });
    }
  }

  if (KEEP_OPEN) {
    console.log('Janela aberta para navegação manual — feche-a para encerrar.');
    await new Promise((resolve) => browser.on('disconnected', resolve));
  } else {
    await browser.close();
  }

  let hasBlocking = false;
  for (const r of reports) {
    console.log(`\n=== ${r.urlPath}${r.name ? ` (${r.name})` : ''} ===`);
    if (r.error) {
      console.log(`  ERRO: ${r.error}`);
      hasBlocking = true;
      continue;
    }
    console.log(`  status: ${r.status}  |  carregou em ${r.loadMs}ms  |  screenshot: ${r.screenshotPath}`);
    if (r.status && r.status >= 400) hasBlocking = true;
    console.log(`  janela: ${r.viewport.width}x${r.viewport.height}`);
    console.log(`  console: ${r.consoleErrors.length} erro(s)`);
    for (const message of r.consoleErrors) console.log(`    ${message}`);
    if (r.stepCount > 0) {
      console.log(
        r.stepError
          ? `  FLUXO: falhou — ${r.stepError}`
          : `  FLUXO: ${r.stepCount} passo(s) concluído(s) sem erro.`,
      );
      if (r.stepError) hasBlocking = true;
    }
    const { list, error } = r.overflow;
    if (error) {
      console.log(`  transbordo: não conferido (${error})`);
    } else if (list.length === 0) {
      console.log('  transbordo: nenhum texto fora da caixa ou cortado.');
    } else {
      console.log(`  transbordo: ${list.length} ponto(s) a conferir (aviso, não muda o resultado)`);
      for (const message of list.slice(0, OVERFLOW_LIMIT)) console.log(`    ${message}`);
      if (list.length > OVERFLOW_LIMIT) console.log(`    e mais ${list.length - OVERFLOW_LIMIT}`);
    }
    if (r.violations.length === 0) {
      console.log('  Nenhuma violação de acessibilidade/UX (axe-core) encontrada.');
    } else {
      console.log(`  ${r.violations.length} violação(ões) encontrada(s):`);
      for (const v of r.violations) {
        console.log(`    [${v.impact}] ${v.id} — ${v.help} (${v.nodeCount}x)`);
        console.log(`      ${v.helpUrl}`);
        for (const sel of v.nodes) console.log(`      seletor: ${sel}`);
        if (v.impact === 'critical' || v.impact === 'serious') hasBlocking = true;
      }
    }
  }

  console.log(hasBlocking ? '\nResultado: ATENÇÃO — há pontos a revisar acima.' : '\nResultado: OK.');
  process.exit(hasBlocking ? 1 : 0);
}

main();
