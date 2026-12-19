# Lições
- Avaliador de eval não presume ferramenta nem pontuação: o agente escreve arquivo por Write ou pelo shell e pergunta sem "?"; confira a regex nos rastros guardados (--manter) antes de gastar rodada (#52)
- Script novo que imprime texto com acento chama `sys.stdout.reconfigure(encoding="utf-8")` no início: os testes rodam o script dentro do processo e não veem a codificação do terminal do Windows (#86)
- Suíte inteira (`python -m unittest discover -s tools/tests`) passa de 40 minutos nesta máquina: rode em segundo plano com `-v` e a saída em arquivo; com `| tail` ela estoura o limite sem mostrar nada (#88)
- `--plugin-dir` não troca o plugin instalado de mesmo nome: o hook que roda é o instalado. Para ensaiar hook desta pasta, declare o comando no `.claude/settings.json` do repositório de ensaio (#87). Para ensaiar o plugin desta pasta por inteiro, copie-o com outro `name` no `plugin.json` e desligue o instalado; desligar sem renomear desliga os dois (#169)
- Chave nova na conversa que o `evaluate` entrega ao `sinais.py`: o `test_registro.py` monta essa conversa à mão e quebra com `KeyError`; rode-o junto com o `test_evaluate.py` (#107)
- Teste do programa da fila com turno falso: se o turno muda o Estado no fim, o acompanhamento encerra antes da conferência; dê ao roteiro do turno o mesmo Estado e uma parada (#131)
- Janela do Windows Hello não fecha por programa: o caminho "cancelado" só se prova com o dev na frente; nos testes, troque a resposta dentro do teste (#149)
- Ao resumir os passos numa lista curta, leve junto a condição de cada um (o `git fetch` antes da branch): o resumo sem ela fez a branch sair atrasada no eval (#173)
