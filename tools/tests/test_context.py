"""context.py pela entrada: o primeiro pedido das conversas do projeto."""

import json
import os
import re
import unittest

from apoio import Caso


class ContextoInicial(Caso):
    def setUp(self):
        super().setUp()
        # a conversa de quem roda o teste não entra no resultado
        os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
        self.projeto = self.repo()

    def test_mostra_o_primeiro_pedido_da_conversa(self):
        pedidos = [{"type": "assistant", "timestamp": f"2026-03-10T12:0{i}:00.000Z", "cwd": str(self.projeto),
                    "message": {"id": f"m{i}", "usage": {"input_tokens": 1_000, "cache_creation_input_tokens": tokens}}}
                   for i, tokens in enumerate((70_000, 90_000))]
        nome = re.sub(r"[^A-Za-z0-9]", "-", str(self.projeto))
        self.escreve(self.casa, f".claude/projects/{nome}/aaaa1111.jsonl",
                     "".join(json.dumps(p) + "\n" for p in pedidos))
        r = self.roda("context.py", cwd=self.projeto)
        self.assertEqual(r.codigo, 0, r.saida)
        self.assertIn("| 71.000 |", r.saida)
        self.assertNotIn("91.000", r.saida)

    def test_projeto_sem_conversa(self):
        r = self.roda("context.py", cwd=self.projeto)
        self.assertEqual(r.codigo, 0, r.saida)
        self.assertIn("Nenhuma conversa deste projeto", r.saida)


if __name__ == "__main__":
    unittest.main()
