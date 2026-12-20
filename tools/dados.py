"""Quem usava o nome antigo (gateflow) não perde nada: copia os dados e aceita as variáveis antigas.

Roda ao ser importado. A pasta antiga nunca é apagada nem escrita. Em ~/.yuni, copia o arquivo que falta ou que é
mais novo na antiga (quem ainda usa o plugin velho segue chegando aqui); o que o yuni escreveu depois fica.
"""

import os
import shutil
from pathlib import Path

ANTIGO = "gateflow"
NOVO = "yuni"
VARIAVEIS = {"ENVIO": "SEND", "PORTOES": "GATES"}


def variaveis(ambiente):
    prefixo = ANTIGO.upper() + "_"
    for chave in [c for c in ambiente if c.upper().startswith(prefixo)]:
        resto = chave[len(prefixo):].upper()
        ambiente.setdefault(f"{NOVO.upper()}_{VARIAVEIS.get(resto, resto)}", ambiente[chave])


def copia(velha, nova):
    """Falha de disco não derruba quem chamou: o que faltou é tentado na vez seguinte."""
    if not velha.is_dir():
        return
    for origem in velha.rglob("*"):
        if not origem.is_file() or origem.suffix in (".tmp", ".lock"):
            continue
        destino = nova / origem.relative_to(velha)
        try:
            if destino.exists() and destino.stat().st_mtime >= origem.stat().st_mtime:
                continue
            destino.parent.mkdir(parents=True, exist_ok=True)
            provisorio = destino.with_name(f"{destino.name}.{os.getpid()}.tmp")
            shutil.copy2(origem, provisorio)  # copy2 mantém a data, que decide a próxima cópia
            os.replace(provisorio, destino)
        except OSError:
            continue


def pasta_do_git(comum):
    """<pasta comum do git>/yuni. A fila antiga é copiada só uma vez: depois, o que o yuni apagar não volta."""
    nova = Path(comum) / NOVO
    if not nova.exists():
        copia(Path(comum) / ANTIGO, nova)
    return nova


variaveis(os.environ)
copia(Path.home() / f".{ANTIGO}", Path.home() / f".{NOVO}")
