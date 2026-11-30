# 0006. Publicação para terceiros fica para depois do comparativo
Status: aceita · 2026-11-29

## Contexto
A tarefa de preparar o plugin para terceiros (#23) pede a decisão de publicar e a de traduzir para o inglês. O repositório é privado, a licença é fechada ([0003](0003-licenca-e-avisos-da-validacao.md)) e o comparativo medido (#22), que informa a decisão, ainda não foi feito.

## Decisão
- **Publicar:** pendente até o comparativo da #22.
- **Inglês:** não traduzir agora.
- **Licença:** continua fechada.
- **Histórico:** se publicar, usar um repositório novo, sem o histórico atual. Este não é reescrito.
- **Ícone:** criado em `.claude-plugin/icon.png`. Substitui o ponto da 0003 que aceitava a falta dele; o resto dela continua valendo.

## Alternativas descartadas
- Publicar já: decidiria sem o comparativo.
- Traduzir já: é trabalho grande para um público que ainda não foi definido.
- Abrir a licença já: o que for distribuído com licença aberta continua aberto para quem recebeu.
- Reescrever o histórico deste repositório: ação destrutiva, que mexe em branches e PRs existentes.

## Consequências
Quem é de fora instala com convite para o repositório e autorização escrita para usar. O convite entrega também o histórico e as PRs, com o que o item do repositório novo descreve abaixo, e acesso de escrita: repositório privado de conta pessoal [não tem colaborador só de leitura](https://docs.github.com/en/account-and-profile/reference/permission-levels-for-a-personal-account-repository).

Antes de publicar falta:
- o comparativo da #22 e a resposta sobre publicar;
- rever a licença; não foi verificado se o diretório de plugins aceita licença fechada;
- criar o repositório novo: commits anteriores à versão 0.8.0 guardam trechos específicos de um projeto de terceiros, e os commits levam o e-mail de quem os fez;
- declarar em `network.hosts` os endereços que o plugin acessa, que a validação pede;
- provar a instalação e uma tarefa com outra pessoa, em máquina limpa;
- decidir de novo sobre o inglês.
