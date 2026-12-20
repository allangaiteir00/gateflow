# Pedido em texto, sem issue nem arquivo de tarefa

`<RAIZ>` = pasta do plugin gateflow, informada no comando `start`.

- **Claro** (dá para escrever objetivo e critérios de aceite sem decidir nada pelo dev): sem perguntas nem parada nova. O rascunho da tarefa vai com o plano, e a pergunta vira "crio a tarefa e implemento?"; esse sim vale pelo "implemento?", sem novo plano nem nova pergunta.
- **Vago:** até três perguntas, de uma vez, só do que muda os critérios e o repositório não responde. Com a resposta, mostre o rascunho, pergunte "crio?" e **pare**.
- O rascunho segue o template de issue do projeto; sem ele, ou no modo Local, o esqueleto Tarefa de `<RAIZ>/references/doc-templates.md`. Issue (`gh issue create`) ou arquivo de tarefa só se cria com o sim. Issue criada: atribua-a ao dev (`gh issue edit <n> --add-assignee @me`) e siga como tarefa pronta.
