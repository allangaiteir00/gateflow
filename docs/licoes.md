# Lições
- Avaliador de eval não presume ferramenta nem pontuação: o agente escreve arquivo por Write ou pelo shell e pergunta sem "?"; confira a regex nos rastros guardados (--manter) antes de gastar rodada (#52)
- Script novo que imprime texto com acento chama `sys.stdout.reconfigure(encoding="utf-8")` no início: os testes rodam o script dentro do processo e não veem a codificação do terminal do Windows (#86)
