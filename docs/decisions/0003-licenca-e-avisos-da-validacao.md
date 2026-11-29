# 0003. Licença fechada e avisos aceitos na validação
Status: aceita · 2026-11-29

## Contexto
O `claude plugin validate` apontava a falta de licença e de ícone e um aviso sobre o `CLAUDE.md` da raiz. Publicar o plugin ainda não foi decidido e o repositório é privado.

## Decisão
- Todos os direitos reservados: o texto está em `LICENSE`, e o `plugin.json` declara `LicenseRef-Proprietary`.
- O CI valida com `--strict` uma cópia do repositório sem o `CLAUDE.md`. O aviso sobre ele é aceito: o arquivo orienta quem desenvolve o plugin, não quem o usa.
- A falta de ícone é aceita até a decisão de publicar. Ela só aparece na checagem do diretório de plugins, que não muda o resultado do `--strict`.

## Alternativas descartadas
- MIT ou Apache 2.0: uma versão distribuída com licença aberta continua aberta para quem a recebeu. Daqui dá para abrir depois; o caminho de volta, não.
- Mover o `CLAUDE.md` para `.claude/`: o `preflight.py` deixaria de achá-lo, e mudar a ferramenta só por causa deste repositório não compensa.
- Validar sem `--strict`: um campo desconhecido no manifesto passaria.

## Consequências
- Ninguém usa nem copia o plugin sem autorização escrita do titular.
- `claude plugin validate . --strict` rodado direto na pasta continua falhando só pelo `CLAUDE.md`.
- Publicar pede rever a licença e criar o ícone. Não foi verificado se o diretório de plugins aceita licença fechada; ele fixa o ícone no primeiro envio.
