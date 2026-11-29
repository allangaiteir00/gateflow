"""`checks.py task` só liga branch e PR à issue quando o número é parte separada do nome.

  python -m unittest discover -s tools/tests -v
"""

import contextlib
import io
import json
import runpy
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

CHECKS = Path(__file__).resolve().parents[1] / "checks.py"
DA_ISSUE_3 = ("feat/3-nome", "issue-3", "3-nome", "fix_3", "origin/feat/3", "feat/nome-3")
DE_OUTRA_COISA = ("claude/elegant-leakey-d3fcc1", "feat/13-nome", "feat/30", "fix/oauth3", "feat/3d",
                  "chore/versao-0.3.0", "chore/versao-3.1.0")


def tarefa_3(ramo="main", pr_na_branch=None):
    """Roda `checks.py task 3` com uma branch local e, se pedida, uma PR aberta de outra pessoa."""
    prs = [] if pr_na_branch is None else [
        {"number": 9, "state": "OPEN", "headRefName": pr_na_branch, "body": "", "author": {"login": "outra"}}]
    respostas = {("git", "branch"): ramo, ("gh", "api"): "eu", ("gh", "pr"): json.dumps(prs),
                 ("gh", "issue"): json.dumps({"state": "OPEN", "title": "Tela", "assignees": []})}

    def falso(cmd, **_):
        return subprocess.CompletedProcess(cmd, 0, respostas[cmd[0], cmd[1]], "")

    saida = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    with mock.patch("subprocess.run", falso), mock.patch.object(sys, "argv", [str(CHECKS), "task", "3"]), \
            contextlib.redirect_stdout(saida):
        try:
            runpy.run_path(str(CHECKS), run_name="__main__")
        except SystemExit as fim:
            codigo = fim.code
    saida.flush()
    return codigo, saida.buffer.getvalue().decode("utf-8")


class NumeroNoNome(unittest.TestCase):
    def test_branch_com_o_numero_separado_avisa(self):
        for ramo in DA_ISSUE_3:
            with self.subTest(ramo=ramo):
                self.assertIn(f"aviso: branch existente: {ramo}", tarefa_3(ramo=ramo)[1])

    def test_numero_dentro_de_palavra_hash_ou_versao_nao_avisa(self):
        for ramo in DE_OUTRA_COISA:
            with self.subTest(ramo=ramo):
                self.assertNotIn("aviso", tarefa_3(ramo=ramo)[1])

    def test_pr_de_outra_pessoa_com_o_numero_separado_bloqueia(self):
        for ramo in DA_ISSUE_3:
            with self.subTest(ramo=ramo):
                codigo, saida = tarefa_3(pr_na_branch=ramo)
                self.assertEqual(codigo, 1, saida)
                self.assertIn("BLOQUEIO: PR #9", saida)

    def test_pr_de_outra_coisa_nao_bloqueia(self):
        for ramo in DE_OUTRA_COISA:
            with self.subTest(ramo=ramo):
                codigo, saida = tarefa_3(pr_na_branch=ramo)
                self.assertEqual(codigo, 0, saida)


if __name__ == "__main__":
    unittest.main()
