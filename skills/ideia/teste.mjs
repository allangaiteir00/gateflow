// node teste.mjs
import assert from 'node:assert/strict';
import { avalia, pergunta, REGUA, grafico, svg, relatorio, LER, FECHA } from './nota.mjs';
import { estado } from './trecho.mjs';

const juiz = (v) => Object.fromEntries(Object.keys(REGUA).map((k) => [k, v]));
const d = (v, extra = {}) => ({ nome: 't', modo: 'vender', selo: 'nenhuma', juizes: [juiz(v), juiz(v)], ...extra });

assert.equal(avalia(d(10)).nota, 100);
assert.equal(avalia(d(0)).nota, 0);
assert.equal(avalia(d(5)).nota, 12);
assert.equal(avalia(d(3)).destino, 'guardar');
assert.equal(avalia(d(8)).destino, 'testar primeiro');
assert.equal(avalia(d(8, { selo: 'compromisso' })).destino, 'seguir');
assert.equal(avalia(d(3, { modo: 'mim' })).destino, 'testar primeiro');
assert.equal(avalia(d(3, { modo: 'mim', selo: 'a_mao' })).destino, 'seguir');
assert.ok(avalia(d(6.3)).duvidosa);
assert.ok(!avalia(d(9)).duvidosa);
assert.ok(avalia(d(8, { juizes: [juiz(9), juiz(6), juiz(6), juiz(5), juiz(9)] })).duvidosa);
assert.equal(avalia(d(8, { juizes: [juiz(9), juiz(6), juiz(7), juiz(8), juiz(9)] })).graus.chegar, 8);
assert.ok(grafico('t', [juiz(9), juiz(6), juiz(7), juiz(8), juiz(9)]).includes('<svg'));
assert.ok(avalia(d(3)).fracos.includes('Chegar ao cliente'));
assert.throws(() => avalia(d(8, { selo: 'a_mao' })));
assert.throws(() => avalia(d(8, { juizes: [{}] })));
assert.ok(pergunta().includes('chegar'));
assert.ok(pergunta().includes('motivos'));
assert.ok(pergunta().includes('o dono diz') && FECHA.includes('o dono diz'));
assert.ok(LER.includes('"duvidas"') && FECHA.includes('"leitura"'));
assert.equal(avalia(d(9)).zona, 'confiável');
assert.equal(avalia(d(3)).zona, 'baixa');
assert.ok(avalia(d(6.3)).chance.total >= 15);
assert.ok(svg([juiz(9), juiz(6)]).startsWith('<svg'));
{
  const dd = d(4, { nome: 'x', melhorias: [{ criterio: 'venda', mudanca: 'compra no cartão', juizes: [juiz(7), juiz(7)] }] });
  const md = relatorio(dd, avalia(dd));
  assert.ok(md.includes('boxplot.svg') && md.includes('O que melhorar') && md.includes('→ **'));
}

{
  const jb = (v) => ({ retorno: v, operacao: v, motivos: { retorno: 'r', operacao: 'o' } });
  const db = (v, extra = {}) => ({ nome: 'b', modo: 'vender', selo: 'nenhuma', frente: 'b2b', juizes: [jb(v), jb(v)], ...extra });
  assert.equal(avalia(db(5)).nota, 38);
  assert.equal(avalia(db(9)).zona, 'confiável');
  assert.equal(avalia(db(9)).frente, 'b2b');
  assert.ok(avalia(db(6)).chance.total >= 15);
  assert.ok(pergunta('b2b').includes('operacao') && !pergunta('b2b').includes('chegar'));
  assert.ok(svg([jb(9), jb(6)], 'b2b').includes('Margem com a operação'));
  assert.ok(relatorio(db(7), avalia(db(7))).includes('venda a empresas'));
  assert.throws(() => avalia(db(5, { frente: 'x' })));
  assert.ok(LER.includes('já pagou'));
}

const pagina ='<p>The tool was <b>shut down</b> in 2024, the founder said&#46;</p><script>x="fake quote inside script here"</script>';
assert.equal(estado(pagina, 'was shut down in 2024, the founder said.'), 'conferido');
assert.equal(estado(pagina, 'the tool is still growing fast today'), 'derrubado');
assert.equal(estado(pagina, 'fake quote inside script here'), 'derrubado');
assert.equal(estado(pagina, 'shut down'), 'derrubado');
console.log('ok');
