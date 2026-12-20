# Situação das filas em JSON

`python tools/gerente.py situacao --json` imprime a situação de todas as filas com escopo do projeto. Com `--queue <nome>`, só a dela. É o que o painel lê. Para falar com uma tarefa e ler o que ela respondeu, veja [`conversa.md`](conversa.md).

O comando só lê arquivos do disco: não consulta o GitHub, não chama modelo e não grava nada. Pode ser chamado a cada 5 segundos.

## Versão
`versao` é `1`. Sobe quando um campo muda de nome, de tipo ou de sentido, ou quando a lista de estados muda. Campo novo não sobe a versão: quem lê ignora o que não conhece.

O exemplo sobre o qual o painel foi feito fica no repositório do painel (`docs/situacao.exemplo.json`). Mudar um campo aqui pede ajustar o exemplo lá.

## De onde vem cada dado
| Dado | Origem | Atualizado |
|---|---|---|
| limite, teto, estado, etapa, motivo da parada, gasto, minutos | `fila.json` e `gerente.json` da fila | a cada comando e a cada volta do `acompanha` |
| etapa, passos e última fala da tarefa rodando | plano da tarefa e saída do turno | na hora da chamada |
| título, entrega, PR, espera de outra tarefa, se a fila pode encerrar | `leitura.json` da fila, gravado por todo comando que lê o GitHub | ao fim de cada comando e a cada leitura do `acompanha` (2 minutos) |

`leitura` diz quando o GitHub foi lido pela última vez. Sem leitura gravada, `leitura`, `pode_encerrar`, `titulo` e `pr` saem `null`, e a lista de tarefas traz só as que a fila já abriu.

A fila única de antes das filas com nome, ainda não migrada, sai como a fila `1`, lida de onde está.

A tarefa aparece como `rodando` enquanto o turno dela não foi colhido. Quem colhe é o `acompanha`: com `acompanhando` falso, o estado pode estar atrasado.

## Formato
```json
{
  "versao": 1,
  "filas": [
    {
      "nome": "1",
      "limite": 2,
      "teto": 15.0,
      "acompanhando": true,
      "pode_encerrar": false,
      "leitura": "2026-12-03T14:05:09Z",
      "tarefas": [
        {
          "numero": 12,
          "titulo": "Etapas em lista fixa",
          "estado": "rodando",
          "etapa": "Testes",
          "etapas_puladas": [],
          "motivo": null,
          "gasto": 2.4,
          "teto": 15.0,
          "minutos": 6,
          "ultima_fala": "Estou testando o nome fora da lista.",
          "passos": {},
          "relato": null,
          "pr": null
        }
      ]
    }
  ],
  "ilegiveis": []
}
```

### Fila
| Campo | Tipo | O que é |
|---|---|---|
| `nome` | texto | o nome da fila (`--queue`) |
| `limite` | número | quantas tarefas a fila roda ao mesmo tempo |
| `teto` | número | US$ por tarefa |
| `acompanhando` | booleano | há um `acompanha` rodando para a fila |
| `pode_encerrar` | booleano ou `null` | tudo entregue, sem pendência e sem nada rodando; `null` sem leitura |
| `leitura` | texto ou `null` | data e hora (UTC, ISO 8601) da última leitura do GitHub |
| `tarefas` | lista | as tarefas do escopo, por número |

`ilegiveis`, no topo, lista as filas cujo arquivo não deu para ler. Elas ficam fora de `filas`.

### Tarefa
| Campo | Tipo | O que é |
|---|---|---|
| `numero` | número | a issue |
| `titulo` | texto ou `null` | o título da issue |
| `estado` | texto | um da lista abaixo |
| `etapa` | texto ou `null` | Plano, Código, Testes, Verificação, Revisão, Evidência ou Liberação (`tools/etapa.py`) |
| `etapas_puladas` | lista de texto | as etapas que a tarefa pulou |
| `motivo` | texto ou `null` | por que a tarefa está nesse estado; `null` em `rodando` e `entregue` |
| `gasto` | número | US$ gastos pela sessão da tarefa |
| `teto` | número | US$ que a tarefa pode gastar |
| `minutos` | número | soma da duração dos turnos |
| `ultima_fala` | texto ou `null` | o último texto que a sessão escreveu, até 300 caracteres; só em `rodando` |
| `passos` | objeto | `{etapa: [{"texto", "situacao"}]}`, com `situacao` `feito`, `fazendo` ou `falta`; vazio até a tarefa gravar os passos |
| `relato` | objeto ou `null` | `{"feito", "testado", "nao_testado", "prova"}`; `null` até a tarefa gravar o relato da parada e enquanto um turno novo roda |
| `pr` | objeto ou `null` | `{"numero", "url"}` da PR aberta da tarefa ou, na entregue, da que a entregou |

### Estados
| Estado | Quando |
|---|---|
| `rodando` | há um turno da tarefa em andamento |
| `esperando` | a fila ainda não abriu a tarefa; o `motivo` diz o que ela espera |
| `perguntou` | a sessão parou com uma pergunta; o `motivo` é a pergunta |
| `liberar` | a sessão parou em "pode abrir"; um programa a libera com `abrir-hello <n>`, que pede o Windows Hello ao dev ([decisão 0013](decisions/0013-liberar-pelo-painel-com-windows-hello.md)) |
| `parou` | o turno acabou com erro, sem plano ou sem parada, ou a issue foi fechada sem entrega |
| `pr_aberta` | a PR está aberta e falta o merge |
| `sua` | o dev assumiu a sessão (`sessao <n>`) |
| `entregue` | a PR da tarefa foi mergeada na base |
