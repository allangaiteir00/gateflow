"""Portões no push e na abertura de PR: o hook roda o checks.py na tarefa da branch e nega ou pede confirmação."""

import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from apoio import REPOSITORIO, TOOLS, Caso, shells

BRANCH = "feat/15-x"
LINK = "https://github.com/dono/repo/blob/" + "a" * 40 + "/docs/evidencias/15/RESUMO.md"
CORPO = f"Closes #15\n\n## Pendências\nNenhuma\n\n## Evidência\n[RESUMO.md]({LINK})\n"
HOOKS = json.loads((REPOSITORIO / "hooks/hooks.json").read_text(encoding="utf-8"))
GRUPO, = HOOKS["hooks"]["PreToolUse"]
HOOK, = GRUPO["hooks"]
SHELLS = ("Bash", "PowerShell")
PR = "gh pr create --base develop --title t --body-file corpo.md"
# as duas formas que passam sem pergunta no turno liberado pela fila
ENVIO = "git push -u origin feat/15-x:feat/15-x"
PR_LIBERADA = "gh pr create --head feat/15-x --base develop --title t -F corpo.md"


class Base(Caso):
    def setUp(self):
        super().setUp()
        for herdada in ("GATEFLOW_PORTOES", "GATEFLOW_ENVIO"):  # o ambiente volta ao fim do teste (apoio.Caso)
            os.environ.pop(herdada, None)
        self.projeto = self.repo(origem=True)
        self.git("switch", "-q", "-c", BRANCH, cwd=self.projeto)
        self.plano()

    def plano(self, nome="15", branch=BRANCH, estado="🔵 Coding", raiz=None):
        return self.escreve(raiz or self.projeto, f"temp/plano-{nome}.md",
                            f"# Plano da issue #{nome}\n- Branch: {branch}\n- Estado: {estado}\n")

    def evidencia(self, nome="15", raiz=None):
        return self.escreve(raiz or self.projeto, f"temp/evidencia/evidencia-{nome}/RESUMO.md", "ok")

    def corpo(self, texto=CORPO):
        return self.escreve(self.projeto, "corpo.md", texto)

    def chama(self, comando="", ferramenta="Bash", cwd=None, entrada=None):
        """(decisão, motivo) do hook, ou None quando ele se cala."""
        if entrada is None:
            entrada = json.dumps({"hook_event_name": "PreToolUse", "tool_name": ferramenta,
                                  "tool_input": {"command": comando}, "cwd": str(cwd or self.projeto)}).encode()
        with mock.patch("sys.stdin", io.TextIOWrapper(io.BytesIO(entrada))):
            r = self.roda("portao.py", cwd=self.tmp)
        self.assertEqual(r.codigo, 0, r.saida)
        return self.resposta(r.saida)

    def resposta(self, saida):
        if not saida:
            return None
        self.assertTrue(saida.isascii(), saida)
        dados = json.loads(saida)["hookSpecificOutput"]
        self.assertEqual(dados["hookEventName"], "PreToolUse")
        return dados["permissionDecision"], dados["permissionDecisionReason"]

    def decide(self, esperada, comando, *trechos, **kw):
        resposta = self.chama(comando, **kw)
        self.assertIsNotNone(resposta, f"o portão se calou: {comando!r}")
        decisao, motivo = resposta
        self.assertEqual(decisao, esperada, f"{comando!r}\n{motivo}")
        for trecho in trechos:
            self.assertIn(trecho, motivo)
        return motivo

    def nega(self, comando, *trechos, **kw):
        return self.decide("deny", comando, *trechos, **kw)

    def pergunta(self, comando, *trechos, **kw):
        return self.decide("ask", comando, *trechos, **kw)

    def cala(self, comando, **kw):
        self.assertIsNone(self.chama(comando, **kw), comando)


class Silencio(Base):
    """Repositório que não usa o fluxo, comando que não envia nada, portão desligado."""

    def test_repositorio_sem_plano(self):
        (self.projeto / "temp/plano-15.md").unlink()
        for ferramenta in SHELLS:
            for comando in ("git push", "gh pr create --fill"):
                with self.subTest(f"{ferramenta}: {comando}"):
                    self.cala(comando, ferramenta=ferramenta)

    def test_fora_de_um_repositorio(self):
        pasta = self.tmp / "solta"
        self.plano(raiz=pasta)
        self.cala("git push", cwd=pasta)

    def test_tarefa_concluida(self):
        self.plano(estado="✅ Merged")
        self.cala("git push")

    def test_branch_sem_plano(self):
        self.git("switch", "-q", "develop", cwd=self.projeto)
        for comando in ("git push", "gh pr create --fill", "git push origin develop"):
            with self.subTest(comando):
                self.cala(comando)

    def test_outra_branch_enviada_da_branch_da_tarefa(self):
        for comando in ("git push origin develop", "gh pr create --head develop --base main --fill",
                        "git push -fo ci.skip origin develop"):
            with self.subTest(comando):
                self.cala(comando)

    def test_tarefa_do_modo_local(self):
        (self.projeto / "temp/plano-15.md").unlink()
        self.plano("T001")
        self.cala("git push")

    def test_comando_que_nao_envia(self):
        casos = (
            "git status", "gh pr view 3", "gh pr list", "echo git push", 'echo "a; git push"',
            "git commit -m 'antes do push; git push'", 'grep -n "gh pr create" README.md',
            "# git push", "git status # && git push", "git stash push -m x",
            "cat > nota.md <<'EOF'\ngit push\ngh pr create --fill\nEOF",
            "git push --dry-run", "git push -n origin", "git push --delete origin feat/15-x",
            "git push origin :feat/15-x", "git push --tags", "git push origin tag v1",
            "git push origin refs/tags/v1", "git push --help", "gh pr create --help",
            "gh pr create --dry-run --fill", "cat <<'FIM-DOC'\ngit push\nFIM-DOC", "cat <<FIM.\ngit push\nFIM.",
            "echo '$(git push)'", 'echo "\\$(git push)"', r"echo $'it\'s; git push'",
            "git push -fno ci.skip origin", 'git commit -m "$(cat <<EOF\ngit push\nEOF)"',
        )
        for comando in casos:
            with self.subTest(comando):
                self.cala(comando)

    def test_texto_no_powershell_nao_e_comando(self):
        casos = (
            "$nota = @'\ngit push\n'@", '$nota = @"\ngh pr create --fill\n"@', "<# git push #>",
            "Write-Output 'git push; gh pr create'", 'Write-Output "diz ""git push"""',
            "Write-Output '$(git push)'", 'Write-Output "`$(git push)"',
        )
        for comando in casos:
            with self.subTest(comando):
                self.cala(comando, ferramenta="PowerShell")

    def test_outra_ferramenta(self):
        self.cala("git push", ferramenta="Write")

    def test_entrada_invalida(self):
        for entrada in (b"", b"{", b"[]", b"{}", b"\xff", b'{"tool_name": "Bash", "tool_input": {}}'):
            with self.subTest(entrada):
                self.assertIsNone(self.chama(entrada=entrada))

    def test_desligado_pela_variavel(self):
        with mock.patch.dict(os.environ, {"GATEFLOW_PORTOES": "0"}):
            self.cala("git push")
            self.cala("gh pr create --fill")
        with mock.patch.dict(os.environ, {"GATEFLOW_PORTOES": "1"}):
            self.nega("git push")


class Decisao(Base):
    def test_push_sem_evidencia_e_negado(self):
        for ferramenta in SHELLS:
            with self.subTest(ferramenta):
                self.nega("git push -u origin feat/15-x",
                          "gateflow: git push da tarefa 15 (branch feat/15-x) barrado",
                          "falta a evidência: temp/evidencia/evidencia-15/RESUMO.md", "Não contorne",
                          ferramenta=ferramenta)

    def test_push_com_evidencia_pede_confirmacao(self):
        self.evidencia()
        for ferramenta in SHELLS:
            with self.subTest(ferramenta):
                motivo = self.pergunta("git push -u origin feat/15-x", "sem bloqueios. Confirme",
                                       ferramenta=ferramenta)
                self.assertNotIn("aviso", motivo)

    def test_pr_sem_evidencia_e_negada(self):
        self.corpo()
        for ferramenta in SHELLS:
            with self.subTest(ferramenta):
                self.nega(PR, "gh pr create da tarefa 15", "falta a evidência", ferramenta=ferramenta)

    def test_pr_com_evidencia_pede_confirmacao(self):
        self.evidencia()
        self.corpo()
        for ferramenta in SHELLS:
            with self.subTest(ferramenta):
                self.pergunta(PR, "gh pr create da tarefa 15", ferramenta=ferramenta)

    def test_pr_com_corpo_sem_closes_e_negada(self):
        self.evidencia()
        self.corpo(f"[RESUMO.md]({LINK})\n")
        self.nega(PR, "não tem 'Closes #15'")

    def test_pr_sem_arquivo_de_corpo_para_conferir_e_negada(self):
        self.evidencia()
        self.corpo()
        for opcao in ("--body 'Closes #15'", "--fill", "--web", "--body-file -", '--body-file "$corpo"',
                      "--body-file nada.md", ""):
            with self.subTest(opcao):
                self.nega(f"gh pr create {opcao}", "use --body-file com o caminho literal")

    def test_as_formas_de_apontar_o_corpo(self):
        self.evidencia()
        arquivo = self.corpo()
        for opcao in ("-F corpo.md", "--body-file=corpo.md", "-Fcorpo.md", f'--body-file "{arquivo.as_posix()}"',
                      "-dF corpo.md", "-dFcorpo.md", "-F corpo.md -aFulano", "-F corpo.md -lHotfix"):
            with self.subTest(opcao):
                self.pergunta(f"gh pr create {opcao}")

    def test_base_do_comando_chega_a_conferencia(self):
        self.evidencia()
        self.corpo()
        for opcao in (f"--base {BRANCH}", f"-dB {BRANCH}"):
            with self.subTest(opcao):
                self.nega(f"gh pr create {opcao} -F corpo.md", f"própria base ({BRANCH})")

    def test_base_em_variavel_confere_a_base_padrao(self):
        self.evidencia()
        self.corpo()
        comandos = (("Bash", 'gh pr create --base "$BASE" -F corpo.md'),
                    ("PowerShell", "gh pr create -B $base -F corpo.md"))
        for ferramenta, comando in comandos:
            with self.subTest(comando):
                self.pergunta(comando, "não li o --base", ferramenta=ferramenta)
        self.escreve(self.projeto, "docs/licoes.md", "x" * 5000)
        self.commita(self.projeto)
        for ferramenta, comando in comandos:
            with self.subTest(comando):
                self.nega(comando, "docs/licoes.md passa de", "não li o --base", ferramenta=ferramenta)

    def test_head_em_variavel_pede_confirmacao(self):
        """Sem saber a branch não há o que conferir: pergunta em vez de calar, mesmo sem evidência."""
        casos = (("Bash", 'gh pr create --head "$BRANCH" --fill'),
                 ("Bash", 'gh pr create -H "dono:$BRANCH" --fill'),
                 ("Bash", 'gh pr create --head "$(git branch --show-current)" --fill'),
                 ("Bash", "gh pr create --head $(git branch --show-current) --fill"),
                 ("Bash", 'gh pr create --head "${BRANCH:-feat/15-x}" --fill'),
                 ("PowerShell", "gh pr create --head $branch --fill"))
        for ferramenta, comando in casos:
            with self.subTest(comando):
                self.pergunta(comando, "não li a branch do --head", ferramenta=ferramenta)

    def test_dono_em_variavel_nao_esconde_a_branch(self):
        self.nega('gh pr create --head "$DONO:feat/15-x" --fill', "(branch feat/15-x)")

    def test_head_em_variavel_sem_tarefa_com_pr_cala(self):
        (self.projeto / "temp/plano-15.md").unlink()
        self.cala('gh pr create --head "$BRANCH" --fill')
        self.plano("T001")
        self.cala('gh pr create --head "$BRANCH" --fill')

    def test_bloqueio_vence_a_pergunta_do_head(self):
        self.nega('gh pr create --head "$BRANCH" --fill; git push', "falta a evidência")

    def test_aviso_acompanha_a_confirmacao(self):
        self.evidencia()
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.commita(self.projeto, "avanco")
        self.git("push", "-q", cwd=self.projeto)
        self.git("switch", "-q", BRANCH, cwd=self.projeto)
        self.pergunta("git push", "- aviso: a branch está atrás de origin/develop")

    def test_tarefa_ainda_sem_numero(self):
        (self.projeto / "temp/plano-15.md").unlink()
        self.plano("tela")
        self.corpo(CORPO.replace("Closes #15\n", ""))
        self.nega(PR, "falta a evidência: temp/evidencia/evidencia-tela/RESUMO.md")
        self.evidencia("tela")
        self.pergunta(PR, "da tarefa tela")

    def test_um_bloqueio_na_linha_nega_tudo(self):
        self.evidencia()
        motivo = self.nega("git push && gh pr create --fill", "gh pr create da tarefa 15")
        self.assertNotIn("sem bloqueios", motivo)

    def test_corpo_fora_de_utf8_e_negado(self):
        """O Set-Content e o Out-File do PowerShell não gravam UTF-8 sem pedir."""
        (self.projeto / "corpo.md").write_bytes(CORPO.encode("utf-16"))
        self.nega(PR, "falta a evidência", "em UTF-8", ferramenta="PowerShell")
        self.evidencia()
        self.nega(PR, "em UTF-8", ferramenta="PowerShell")

    def test_falha_ao_conferir_pede_confirmacao(self):
        self.evidencia()
        self.corpo()
        # o checks.py recusa o valor e sai com erro sem dizer bloqueio
        self.pergunta("gh pr create --base=-x -F corpo.md", "não consegui conferir", "à mão")

    def test_projeto_com_outra_base(self):
        """O push não tem como informar a base: não saber qual é não barra, só avisa."""
        self.git("remote", "remove", "origin", cwd=self.projeto)
        self.git("branch", "-m", "develop", "trunk", cwd=self.projeto)
        self.corpo()
        self.nega("git push", "falta a evidência")
        self.evidencia()
        self.pergunta("git push", "- aviso: não achei a branch base")
        self.nega("gh pr create -F corpo.md", "não achei a branch base; informe --base")
        self.pergunta("gh pr create --base trunk -F corpo.md")


class Comandos(Base):
    """As formas de escrever o envio; sem evidência, todas têm de ser negadas."""

    def test_push_no_bash(self):
        casos = (
            "git push", "git push origin HEAD", "git push --force-with-lease", "git push -f -u origin",
            "git push origin HEAD:refs/heads/feat/15-x", "git push origin +feat/15-x", "git push --all",
            "git push origin develop feat/15-x", "git push -o ci.skip origin", "git push --repo=origin feat/15-x",
            "git add -A && git commit -m 'x' && git push", "git fetch; git push 2>&1 | tail -3",
            "git push >saida.txt", "FOO=1 git push", "timeout 60 git push", "if true; then git push; fi",
            "(git push)", "{ git push; }", "git \\\n  push", "git -c push.default=current push",
            "/usr/bin/git push", 'git push origin "$(git branch --show-current)"', "git push origin $ramo",
            "git commit -F - <<'EOF'\ntexto 'solto\nEOF\ngit push", "false || git push",
            "echo $((1<<n))\ngit push", "echo 'use <<EOF'\ngit push",
            'saida="$(git push 2>&1)"', 'echo "ok: $(git push)"', 'echo "$(echo "$(git push)")"',
            """echo "$(echo ')'; git push)" """, 'echo "$( (date); git push)"', 'echo "$((1+1))" && git push',
            r"echo $'it\'s' && git push", r"echo $'a\\' && git push", "git push -fo ci.skip origin",
            "git push -od origin", 'git commit -m "$(cat <<EOF\nit\'s\nEOF)" && git push',
            'echo "$(echo ${x//(/_})" && git push',  # parêntese sem par: o trecho segue como texto
        )
        for comando in casos:
            with self.subTest(comando):
                self.nega(comando, "falta a evidência")

    def test_push_no_powershell(self):
        casos = (
            "git push", "git.exe push", '& "C:\\Program Files\\Git\\cmd\\git.exe" push',
            "git add -A; if ($?) { git push }", "if ($true) {git push}", "$saida = git push 2>&1",
            "$saida=git push", "git `\n  push", "$m = @'\ntexto 'solto\n'@\ngit push",
            "git push origin ${ramo}", "git push *> saida.txt", 'Write-Host "$(git push)"',
            'Write-Host "$(Write-Output "$(git push)")"', "$x = @'\n'@\ngit push",
            "$x = @'\n'@\ngit push\n$y = @'\na\n'@", '$x = @"\n"@\ngit push\n$y = @"\na\n"@',
        )
        for comando in casos:
            with self.subTest(comando):
                self.nega(comando, "falta a evidência", ferramenta="PowerShell")

    def test_abertura_de_pr(self):
        casos = (
            "gh pr new --fill", "gh pr create -B develop -H feat/15-x --fill", "gh -R dono/repo pr create --fill",
            "gh pr create \\\n  --fill", "git push --dry-run && gh pr create -d --fill",
        )
        for comando in casos:
            with self.subTest(comando):
                self.nega(comando, "gh pr create da tarefa 15")

    def test_pasta_indicada_no_comando(self):
        fora = self.tmp
        raiz = self.projeto.as_posix()
        casos = (("Bash", "cd projeto && git push"), ("Bash", f'cd "{raiz}"; git push'),
                 ("Bash", f'git -C "{raiz}" push'), ("Bash", "pushd projeto && gh pr create --fill"),
                 ("PowerShell", f"Set-Location '{self.projeto}'; git push"),
                 ("PowerShell", "cd .\\projeto; git push"))
        for ferramenta, comando in casos:
            if os.name != "nt" and "\\" in comando:
                continue
            with self.subTest(comando):
                self.nega(comando, "falta a evidência", ferramenta=ferramenta, cwd=fora)

    def outro_repositorio(self):
        pasta = self.tmp / "alheio"
        pasta.mkdir()
        self.git("init", "-q", "-b", BRANCH, cwd=pasta)
        return pasta

    def test_a_volta_para_a_pasta_anterior(self):
        alheio = self.outro_repositorio().as_posix()
        casos = (
            ("Bash", f'pushd "{alheio}" && git status && popd && git push'),
            ("Bash", f'(cd "{alheio}" && git status) && git push'),
            ("Bash", f'cd "{alheio}" && git status; cd - && git push'),
            ("Bash", f'x=$(cd "{alheio}" && pwd); git push'),
            ("Bash", f"""x="$(cd '{alheio}' && pwd)"; git push"""),
            ("PowerShell", f"Push-Location '{alheio}'; git status; Pop-Location; git push"),
            ("Bash", "case x in a) git status;; esac; git push"),  # parêntese sem par
        )
        for ferramenta, comando in casos:
            with self.subTest(comando):
                self.nega(comando, "falta a evidência", ferramenta=ferramenta)
        for comando in (f'cd "{alheio}" && git push', f'(cd "{alheio}" && git push)',
                        f'pushd "{alheio}"; git push; popd'):
            with self.subTest(comando):
                self.cala(comando)

    def test_tmp_do_git_bash_no_windows(self):
        if os.name != "nt":
            self.skipTest("fora do Windows, /tmp é um caminho comum")
        resto = self.projeto.resolve().relative_to(Path(tempfile.gettempdir()).resolve()).as_posix()
        self.nega(f'cd "/tmp/{resto}" && git push', "falta a evidência", cwd=self.tmp)
        self.evidencia()
        self.corpo()
        self.pergunta(f'gh pr create -F "/tmp/{resto}/corpo.md"')

    def test_caminho_do_git_bash_no_windows(self):
        if os.name != "nt":
            self.skipTest("o caminho /c/... só existe no Git Bash")
        unidade, _, resto = self.projeto.as_posix().partition(":")
        self.nega(f'cd "/{unidade.lower()}{resto}" && git push', "falta a evidência", cwd=self.tmp)

    def test_branch_da_tarefa_enviada_de_outra_branch(self):
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.corpo()
        comandos = ("git push origin feat/15-x", "gh pr create --head dono:feat/15-x -F corpo.md",
                    "git push --all origin", "git push origin :", "git push origin +:",
                    "gh pr create -H feat/15-x -lHotfix -F corpo.md")
        for comando in comandos:
            with self.subTest(comando):
                self.nega(comando, "(branch feat/15-x)")
        self.evidencia()
        for comando in comandos:  # a conferência é da branch enviada, não da atual
            with self.subTest(comando):
                self.pergunta(comando, "(branch feat/15-x)")

    def test_plano_fora_do_worktree_da_branch(self):
        """A evidência vale onde a branch está em uso, mesmo com o plano em outra pasta."""
        pasta = self.tmp / "outra"
        self.git("worktree", "add", "-q", "-b", "feat/16-y", str(pasta), cwd=self.projeto)
        self.plano("16", branch="feat/16-y")
        self.evidencia("16", raiz=pasta)
        self.pergunta("git push origin feat/16-y", "(branch feat/16-y)")

    def test_evidencia_na_pasta_do_plano(self):
        """Correção feita num worktree novo: a evidência que ficou ao lado do plano vale."""
        pasta = self.tmp / "revisao"
        self.git("worktree", "add", "-q", "-b", "feat/16-y", str(pasta), cwd=self.projeto)
        self.plano("16", branch="feat/16-y")
        self.nega("git push", "falta a evidência", cwd=pasta)
        self.evidencia("16")
        self.pergunta("git push", "(branch feat/16-y)", cwd=pasta)

    def test_tarefa_em_outro_worktree(self):
        pasta = self.tmp / "árvore com espaço"
        self.git("worktree", "add", "-q", "-b", "feat/16-y", str(pasta), cwd=self.projeto)
        self.plano("16", branch="feat/16-y", raiz=pasta)
        comandos = (("git push", pasta), ("git push origin feat/16-y", self.projeto),
                    (f'cd "{pasta.as_posix()}" && git push', self.projeto))
        for comando, cwd in comandos:
            with self.subTest(comando):
                self.nega(comando, "falta a evidência: temp/evidencia/evidencia-16", cwd=cwd)
        self.evidencia("16", raiz=pasta)
        self.escreve(pasta, "corpo.md", CORPO.replace("#15", "#16"))
        for comando, cwd in (*comandos, ("gh pr create --head feat/16-y -F corpo.md", pasta)):
            with self.subTest(comando):
                self.pergunta(comando, "(branch feat/16-y)", cwd=cwd)


class Liberada(Base):
    """O turno que a fila retomou depois do `abrir`: `GATEFLOW_ENVIO` diz a tarefa e a branch liberadas."""

    def setUp(self):
        super().setUp()
        os.environ["GATEFLOW_ENVIO"] = f"15:{BRANCH}:develop"
        self.evidencia()
        self.corpo()

    def test_o_envio_da_branch_passa_calado(self):
        raiz = self.projeto.as_posix()
        casos = (
            ENVIO, "git push origin feat/15-x:feat/15-x", "git push origin feat/15-x:refs/heads/feat/15-x",
            "git push -q --set-upstream origin refs/heads/feat/15-x:feat/15-x", f"{ENVIO} 2>&1 | tail -3",
            f'git -C "{raiz}" push origin feat/15-x:feat/15-x', f'cd "{raiz}" && {ENVIO}', PR_LIBERADA,
            "gh pr create -H feat/15-x -B develop -F corpo.md", f"{ENVIO} && {PR_LIBERADA}",
        )
        for ferramenta in SHELLS:
            for comando in casos:
                if ferramenta == "PowerShell" and ("&&" in comando or "tail" in comando):
                    continue
                with self.subTest(f"{ferramenta}: {comando}"):
                    self.cala(comando, ferramenta=ferramenta)

    def test_outra_forma_de_enviar_continua_perguntando(self):
        par = "feat/15-x:feat/15-x"
        casos = (
            "git push", "git push -u origin", f"git push -f origin {par}", f"git push --force origin {par}",
            f"git push --force-with-lease origin {par}", f"git push origin +{par}", "git push --all origin",
            "git push origin feat/15-x:main", f"git push origin {par} develop", f"git push upstream {par}",
            f"git -c push.default=current push origin {par}", f"git push -o ci.skip origin {par}",
            f"git push --tags origin {par}", f"{PR_LIBERADA} -R dono/repo",
            "gh pr create --head dono:feat/15-x --base develop -F corpo.md",
            'gh pr create --head feat/15-x --base "$BASE" -F corpo.md',
        )
        for comando in casos:
            with self.subTest(comando):
                self.pergunta(comando, "passa sem pergunta só `git push -u origin feat/15-x:feat/15-x`")

    def test_sem_o_destino_ou_a_branch_pelo_nome_continua_perguntando(self):
        """Sem `:destino` o git pode enviar a outra branch; HEAD é lido antes de a linha rodar."""
        for comando in ("git push -u origin feat/15-x", "git push origin HEAD", "git push origin HEAD:feat/15-x",
                        "git switch develop && git push origin HEAD"):
            with self.subTest(comando):
                self.pergunta(comando)

    def test_a_pr_so_passa_com_a_branch_e_a_base_da_fila(self):
        for opcoes in ("", "--head feat/15-x", "--base develop", "--head feat/15-x --base main"):
            with self.subTest(opcoes):
                self.pergunta(f"gh pr create {opcoes} --title t -F corpo.md",
                              "`gh pr create --head feat/15-x --base develop`")

    def test_com_as_duas_grafias_vale_a_ultima_como_no_gh(self):
        for opcoes in ("--base develop -B main", "-B develop --base=main"):
            with self.subTest(opcoes):
                self.pergunta(f"gh pr create --head feat/15-x {opcoes} -F corpo.md",
                              "`gh pr create --head feat/15-x --base develop`")
        self.cala("gh pr create --head feat/15-x --base main -B develop -F corpo.md")
        self.nega("gh pr create --head feat/15-x --base develop -F corpo.md --body-file falta.md", "--body-file")
        self.git("branch", "feat/16-y", cwd=self.projeto)
        self.plano("16", branch="feat/16-y")
        self.evidencia("16")
        # a branch conferida é a que o gh vai usar, e o corpo é o da outra tarefa
        self.nega("gh pr create --head feat/15-x -H feat/16-y --base develop -F corpo.md", "(branch feat/16-y)")

    def test_um_envio_a_mais_na_linha_traz_a_pergunta(self):
        for resto in ("git push origin develop", "git push --delete origin feat/15-x", "git push origin :velha",
                      'gh pr create --head "$OUTRA" -F corpo.md'):
            with self.subTest(resto):
                self.pergunta(f"{ENVIO} && {resto}")

    def test_outra_tarefa_ou_branch_continua_perguntando(self):
        for valor in ("16:feat/15-x:develop", "15:feat/15-y:develop", "15:feat/15-x", "15:feat/15-x:",
                      "15:feat/15-x:develop:x", "feat/15-x", ""):
            with self.subTest(valor), mock.patch.dict(os.environ, {"GATEFLOW_ENVIO": valor}):
                self.pergunta(ENVIO)

    def test_a_liberacao_nao_cobre_a_tarefa_vizinha(self):
        pasta = self.tmp / "vizinha"
        self.git("worktree", "add", "-q", "-b", "feat/16-y", str(pasta), cwd=self.projeto)
        self.plano("16", branch="feat/16-y")
        self.evidencia("16", raiz=pasta)
        vizinho = "git push origin feat/16-y:feat/16-y"
        for comando in (vizinho, f"{ENVIO} && {vizinho}"):
            with self.subTest(comando):
                self.pergunta(comando, "(branch feat/16-y)")

    def test_bloqueio_nega_mesmo_liberada(self):
        (self.projeto / "temp/evidencia/evidencia-15/RESUMO.md").unlink()
        for comando in (ENVIO, PR_LIBERADA):
            with self.subTest(comando):
                self.nega(comando, "falta a evidência")

    def test_sem_conseguir_conferir_pergunta(self):
        self.pergunta("gh pr create --base=-x -F corpo.md", "não consegui conferir")


class Abrir(Base):
    """O `gerente.py abrir <n>` da fila: a confirmação dele é o "pode abrir"."""

    COMANDO = 'python "C:/plugin/tools/gerente.py" abrir 15'

    def setUp(self):
        super().setUp()
        self.marca = self.projeto / ".git/gateflow/abrir-15.json"
        self.estado(self.projeto)

    def estado(self, pasta, n="15", fila="filas/1"):
        tarefa = {"pasta": str(pasta), "sessao": "s-1", "turnos": [{"k": 1}, {"k": 2}]}
        return self.escreve(self.projeto, f".git/gateflow/{fila}/gerente.json", json.dumps({"tarefas": {n: tarefa}}))

    def anotado(self):
        return json.loads(self.marca.read_text(encoding="utf-8"))

    def test_pede_a_confirmacao_e_anota_o_que_perguntou(self):
        prova = self.evidencia().as_posix()
        casos = (
            ("Bash", self.COMANDO), ("Bash", "python -X utf8 tools/gerente.py abrir 15 --teto 3"),
            ("Bash", 'py -3 tools/gerente.py --base develop abrir "#15"'),
            ("Bash", "python3 tools/gerente.py --teto=3 abrir 15"), ("Bash", "./tools/gerente.py abrir 15"),
            ("PowerShell", '& "C:\\Python\\python.exe" "C:\\plugin\\tools\\gerente.py" abrir 15'),
        )
        for ferramenta, comando in casos:
            with self.subTest(comando):
                self.marca.unlink(missing_ok=True)
                self.pergunta(comando, "gateflow: abrir da tarefa 15 (branch feat/15-x): sem bloqueios.",
                              'Confirmar vale como o seu "pode abrir"', f"Evidência: {prova}", ferramenta=ferramenta)
                self.assertEqual(self.anotado(), {"sessao": "s-1", "turno": 2, "ramo": BRANCH})

    def test_a_tarefa_vem_do_estado_da_fila(self):
        """Chamado da pasta principal, confere o worktree, o plano e a evidência da tarefa."""
        pasta = self.tmp / "fila-16"
        self.git("worktree", "add", "-q", "-b", "feat/16-y", str(pasta), cwd=self.projeto)
        self.plano("16", branch="feat/16-y", raiz=pasta)
        self.evidencia("16", raiz=pasta)
        self.estado(pasta, "16")
        self.pergunta("python gerente.py abrir 16", "abrir da tarefa 16 (branch feat/16-y): sem bloqueios.")
        self.assertTrue(self.marca.with_name("abrir-16.json").is_file())

    def test_com_bloqueio_nega_e_apaga_a_anotacao_antiga(self):
        self.escreve(self.projeto, ".git/gateflow/abrir-15.json", "{}")
        self.nega(self.COMANDO, "abrir da tarefa 15 (branch feat/15-x) barrado", "falta a evidência",
                  "Não contorne")
        self.assertFalse(self.marca.exists())

    def test_sem_conseguir_conferir_pergunta_com_aviso(self):
        self.evidencia()
        self.plano(branch="-x")  # o checks.py recusa o valor e sai com erro sem dizer bloqueio
        self.pergunta(self.COMANDO, "não consegui conferir (RuntimeError)", 'vale como o seu "pode abrir"')
        self.assertEqual(self.anotado()["ramo"], "-x")

    def test_sem_achar_a_tarefa_pergunta_sem_anotar(self):
        self.evidencia()
        self.pergunta("python gerente.py abrir 99", "abrir da tarefa 99: não consegui conferir a tarefa",
                      "à mão")
        (self.projeto / "temp/plano-15.md").unlink()
        self.pergunta(self.COMANDO, "não consegui conferir a tarefa")
        self.assertEqual(list(self.marca.parent.glob("abrir-*.json")), [])

    def test_a_liberacao_nao_cala_o_abrir(self):
        self.evidencia()
        os.environ["GATEFLOW_ENVIO"] = f"15:{BRANCH}:develop"
        self.pergunta(self.COMANDO, "sem bloqueios")
        self.pergunta(f"{self.COMANDO} && {ENVIO}", "abrir da tarefa 15")

    def test_linha_barrada_nao_anota(self):
        self.evidencia()
        self.git("branch", "feat/16-y", cwd=self.projeto)
        self.plano("16", branch="feat/16-y")
        self.nega(f"{self.COMANDO} && git push origin feat/16-y", "falta a evidência")
        self.assertFalse(self.marca.exists())

    def test_confere_contra_a_base_da_fila(self):
        self.evidencia()
        self.escreve(self.projeto, ".git/gateflow/filas/1/fila.json", json.dumps({"base": BRANCH}))
        self.nega(self.COMANDO, f"você está na própria base ({BRANCH})")

    def test_acha_a_tarefa_na_fila_que_a_abriu(self):
        self.evidencia()
        self.estado(self.projeto, n="99")
        self.estado(self.projeto, fila="filas/b")
        # a base é a da fila que abriu a tarefa, não a de outra
        self.escreve(self.projeto, ".git/gateflow/filas/1/fila.json", json.dumps({"base": "outra", "escopo": [99]}))
        self.escreve(self.projeto, ".git/gateflow/filas/b/fila.json", json.dumps({"base": BRANCH, "escopo": [15]}))
        self.nega(self.COMANDO, f"você está na própria base ({BRANCH})")

    def test_fila_da_versao_anterior_ainda_vale(self):
        self.evidencia()
        (self.projeto / ".git/gateflow/filas/1/gerente.json").unlink()
        self.estado(self.projeto, fila=".")
        self.escreve(self.projeto, ".git/gateflow/fila.json", json.dumps({"base": BRANCH}))
        self.nega(self.COMANDO, f"você está na própria base ({BRANCH})")

    def test_sem_fila_no_repositorio_nao_opina(self):
        (self.projeto / ".git/gateflow/filas/1/gerente.json").unlink()
        self.cala(self.COMANDO)
        self.assertFalse(self.marca.exists())

    def test_o_que_nao_e_abrir_passa_calado(self):
        casos = (
            "python tools/gerente.py responde 15 'pode abrir'", "python tools/gerente.py sessao 15",
            "python tools/gerente.py abrir", "python outro.py abrir 15", "echo gerente.py abrir 15",
            'grep -n "gerente.py abrir 15" README.md', "git commit -m 'gerente.py abrir 15'",
        )
        for comando in casos:
            with self.subTest(comando):
                self.cala(comando)
        self.assertFalse(self.marca.exists())

    def test_desligado_nao_anota(self):
        with mock.patch.dict(os.environ, {"GATEFLOW_PORTOES": "0"}):
            self.cala(self.COMANDO)
        self.assertFalse(self.marca.exists())

    def test_o_abrir_do_painel_e_negado_dentro_do_claude(self):
        """A janela do Windows Hello não é aberta por uma sessão: o `abrir-hello` é de quem está fora dela."""
        self.evidencia()
        casos = (
            ("Bash", 'python "C:/plugin/tools/gerente.py" abrir-hello 15'),
            ("Bash", "python3 tools/gerente.py --teto=3 abrir-hello 15"),
            ("Bash", "python tools/gerente.py --fila 1 abrir-hello 15"), ("Bash", "./tools/gerente.py abrir-hello"),
            ("Bash", f"{self.COMANDO} && python tools/gerente.py abrir-hello 15"),
            ("Bash", "python tools/gerente.py --fila a --fila b abrir-hello 15"),
            ("Bash", "python tools/gerente.py --fila responde abrir-hello 15"),
            ("Bash", "python tools/gerente.py responde 15 abrir-hello"),  # o texto solto igual ao comando também
            ("PowerShell", '& "C:\\Python\\python.exe" "C:\\plugin\\tools\\gerente.py" abrir-hello 15'),
        )
        for ferramenta, comando in casos:
            with self.subTest(comando):
                self.nega(comando, "o `abrir-hello` é do painel", "`abrir <n>`", ferramenta=ferramenta)
                self.assertFalse(self.marca.exists())
        for comando in ('python tools/gerente.py responde 15 "rode o abrir-hello"', "echo gerente.py abrir-hello 15",
                        "python outro.py abrir-hello 15"):
            with self.subTest(comando):
                self.cala(comando)


class Contrato(Base):
    def test_o_hook_cobre_os_dois_shells_e_espera_a_conferencia(self):
        self.assertEqual(set(GRUPO["matcher"].split("|")), set(SHELLS))
        prazo = int(re.search(r"^PRAZO = (\d+)", (TOOLS / "portao.py").read_text(encoding="utf-8"), re.M)[1])
        self.assertGreater(HOOK["timeout"], prazo)

    def test_o_comando_do_hook_roda_no_shell_da_maquina(self):
        """Como o Claude Code o roda: Git Bash ou PowerShell no Windows, sh nos demais; caminho com espaço."""
        plugin = self.tmp / "pasta do plugin ção"
        (plugin / "tools").mkdir(parents=True)
        for ferramenta in ("portao.py", "retomada.py", "checks.py"):
            shutil.copy(TOOLS / ferramenta, plugin / "tools")
        # módulo do repositório com nome da biblioteca padrão, ao alcance de um PYTHONPATH relativo
        self.escreve(self.projeto, "json.py", "open('rodou', 'w').close()\n")
        entrada = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git push"},
                              "cwd": str(self.projeto)}, ensure_ascii=False).encode()
        for nome, comando in shells(HOOK["command"], plugin).items():
            with self.subTest(nome):
                r = subprocess.run(comando, input=entrada, capture_output=True, cwd=self.projeto, timeout=60,
                                   env={**os.environ, "PYTHONPATH": "."})
                self.assertFalse((self.projeto / "rodou").exists(), "o hook importou código do repositório")
                self.assertEqual(r.returncode, 0)  # o atalho quebrado da Store pode escrever no stderr
                decisao, motivo = self.resposta(r.stdout.decode())
                self.assertEqual(decisao, "deny", motivo)
                self.assertIn("falta a evidência", motivo)

    def test_sem_o_comando_python_o_portao_fica_aberto(self):
        for nome, comando in shells(HOOK["command"], REPOSITORIO).items():
            with self.subTest(nome):
                r = subprocess.run(comando, input=b"{}", capture_output=True, cwd=self.tmp, timeout=60,
                                   env={**os.environ, "PATH": str(self.casa)})
                self.assertIn(b"python", r.stderr, "o shell achou o python: o caso não foi exercitado")
                self.assertEqual((r.returncode, r.stdout), (0, b""))


if __name__ == "__main__":
    unittest.main()
