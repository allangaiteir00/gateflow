// Serve cada variante, roda o check.js (sem janela) e guarda o relatório e os prints em saida/<variante>/.
// Uso: node captura.mjs <pasta tools/ux-check>
import { execFile } from 'node:child_process';
import { mkdirSync, readFileSync, rmSync, writeFileSync, existsSync } from 'node:fs';
import { createServer } from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const raiz = path.dirname(fileURLToPath(import.meta.url));
const check = path.join(path.resolve(process.argv[2]), 'check.js');
const passos = (nome) => [
  { action: 'expectNoHorizontalScroll' }, { action: 'expectNoConsoleErrors' }, { action: 'capture', name: nome },
];
const fluxos = [
  { path: '/tela.html', name: 'fluxo-tela-computador', viewport: { width: 1280, height: 720 }, steps: passos('tela-1280') },
  { path: '/tela.html', name: 'fluxo-tela-celular', viewport: { width: 375, height: 812 }, steps: passos('tela-375') },
  { path: '/vizinha.html', name: 'fluxo-vizinha', viewport: { width: 1280, height: 720 }, steps: passos('vizinha-1280') },
];

for (const variante of ['desvios', 'limpa']) {
  const servidor = createServer((req, res) => {
    const nome = path.basename(new URL(req.url, 'http://x').pathname);
    const arquivo = [variante, 'comum'].map((d) => path.join(raiz, d, nome)).find((f) => nome && existsSync(f));
    if (!arquivo) return res.writeHead(nome === 'favicon.ico' ? 204 : 404).end();
    const tipo = nome.endsWith('.css') ? 'text/css' : 'text/html';
    res.writeHead(200, { 'content-type': `${tipo}; charset=utf-8` }).end(readFileSync(arquivo));
  });
  await new Promise((r) => servidor.listen(0, '127.0.0.1', r));
  const saida = path.join(raiz, 'saida', variante);
  rmSync(saida, { recursive: true, force: true });
  mkdirSync(saida, { recursive: true });
  const fluxo = path.join(saida, 'fluxo.json');
  writeFileSync(fluxo, JSON.stringify(fluxos));
  const texto = await new Promise((resolve) => {
    execFile(process.execPath, [check, '--flow', fluxo], {
      env: {
        ...process.env, GATEFLOW_UX_CHECK_BASE_URL: `http://127.0.0.1:${servidor.address().port}`,
        GATEFLOW_UX_CHECK_NO_LOGIN: 'true', GATEFLOW_UX_CHECK_HEADLESS: 'true',
        GATEFLOW_UX_CHECK_SCREENSHOT_DIR: saida,
      },
    }, (_erro, out, err) => resolve(out + err));
  });
  // Sem caminho da máquina no que vai para o revisor.
  writeFileSync(path.join(saida, 'relatorio-check.txt'), texto.replaceAll(saida + path.sep, ''));
  console.log(`### ${variante}\n${texto.replaceAll(saida + path.sep, '')}`);
  servidor.close();
}
