"""Base dos testes: roda uma ferramenta com `gh` falso, HOME próprio e git em pasta temporária.

A ferramenta roda no mesmo processo, via runpy. Só `gh` é simulado; o git é o de verdade.
"""

import contextlib
import io
import json
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import namedtuple
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parents[1]
REPOSITORIO = TOOLS.parent
RUN_REAL = subprocess.run
Resultado = namedtuple("Resultado", "codigo saida")


def shells(comando, plugin):
    """Os shells em que o Claude Code roda um comando de hook, cada um com o caminho do plugin já no comando."""
    if os.name != "nt":
        achados = {"sh": ([shutil.which("sh"), "-c"], str(plugin))}
    else:
        git = Path(shutil.which("git")).resolve()
        bash = next((p / "bin/bash.exe" for p in git.parents if (p / "bin/bash.exe").is_file()), None)
        achados = {}
        # o comando dos hooks usa `||`, que o Windows PowerShell 5.1 não entende: só o PowerShell 7 (`pwsh`)
        if shutil.which("pwsh"):
            achados["powershell"] = ([shutil.which("pwsh"), "-NoProfile", "-Command"], str(plugin))
        if bash:
            achados["git bash"] = ([str(bash), "-c"], plugin.as_posix())
    return {nome: [*shell, comando.replace("${CLAUDE_PLUGIN_ROOT}", raiz)] for nome, (shell, raiz) in achados.items()}


class Caso(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.tmp = Path(pasta.name).resolve()
        casa = self.tmp / "casa"
        casa.mkdir()
        (casa / ".gitconfig").touch()
        ambiente = mock.patch.dict(os.environ, {
            "HOME": str(casa),
            "USERPROFILE": str(casa),
            "GIT_CONFIG_GLOBAL": str(casa / ".gitconfig"),
            "GIT_CONFIG_NOSYSTEM": "1",
            # o git lê ignore e attributes daqui mesmo com GIT_CONFIG_GLOBAL
            "XDG_CONFIG_HOME": str(casa / ".config"),
            "GIT_CEILING_DIRECTORIES": str(self.tmp.parent),
            "GIT_AUTHOR_NAME": "Teste",
            "GIT_AUTHOR_EMAIL": "teste@exemplo.invalid",
            "GIT_COMMITTER_NAME": "Teste",
            "GIT_COMMITTER_EMAIL": "teste@exemplo.invalid",
        })
        ambiente.start()
        self.addCleanup(ambiente.stop)
        for nome in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
            os.environ.pop(nome, None)
        self.casa = casa
        # "issue view" -> resposta; sem resposta (ou None), o gh falso falha
        self.gh = {}
        self.chamadas_gh = []

    def _run(self, cmd, *args, **kwargs):
        if cmd[0] != "gh":
            return RUN_REAL(cmd, *args, **kwargs)
        pedido = list(cmd[1:])
        self.chamadas_gh.append(pedido)
        resposta = self.gh.get(" ".join(pedido[:2]))
        if callable(resposta):
            resposta = resposta(pedido)
        if resposta is None:
            return subprocess.CompletedProcess(cmd, 1, "", "gh falso: sem resposta")
        texto = resposta if isinstance(resposta, str) else json.dumps(resposta)
        return subprocess.CompletedProcess(cmd, 0, texto, "")

    def roda(self, ferramenta, *args, cwd=None):
        """`ferramenta`: nome em tools/ ou caminho de uma cópia."""
        caminho = ferramenta if isinstance(ferramenta, Path) else TOOLS / ferramenta
        saida = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", newline="\n")
        codigo = 0
        with contextlib.chdir(cwd or self.tmp), \
                mock.patch.object(sys, "argv", [str(caminho), *map(str, args)]), \
                mock.patch("subprocess.run", self._run), \
                contextlib.redirect_stdout(saida), contextlib.redirect_stderr(saida):
            try:
                runpy.run_path(str(caminho), run_name="__main__")
            except SystemExit as e:
                if isinstance(e.code, str):
                    print(e.code)
                    codigo = 1
                else:
                    codigo = e.code or 0
            saida.flush()
        return Resultado(codigo, saida.buffer.getvalue().decode("utf-8"))

    def git(self, *args, cwd):
        r = RUN_REAL(["git", *args], cwd=cwd, check=True, capture_output=True, text=True, encoding="utf-8")
        return r.stdout.strip()

    def escreve(self, raiz, caminho, texto=""):
        arquivo = raiz / caminho
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_text(texto, encoding="utf-8", newline="\n")
        return arquivo

    def commita(self, raiz, mensagem="commit"):
        self.git("add", "-A", cwd=raiz)
        self.git("commit", "-q", "--allow-empty", "-m", mensagem, cwd=raiz)
        return self.git("rev-parse", "HEAD", cwd=raiz)

    def repo(self, branch="develop", origem=False):
        """Repositório com um commit; com `origem`, a branch já enviada a um remoto local."""
        raiz = self.tmp / "projeto"
        raiz.mkdir()
        self.git("init", "-q", "-b", branch, cwd=raiz)
        self.escreve(raiz, ".gitignore", "temp/\n")
        self.commita(raiz, "inicio")
        if origem:
            remoto = self.tmp / "origem.git"
            self.git("init", "-q", "--bare", str(remoto), cwd=self.tmp)
            self.git("remote", "add", "origin", str(remoto), cwd=raiz)
            self.git("push", "-q", "-u", "origin", branch, cwd=raiz)
        return raiz
