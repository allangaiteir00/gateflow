"""Quem usava o nome antigo (gateflow) não perde nada: copia os dados e aceita as variáveis antigas.

Roda ao ser importado. Cada pasta é copiada uma única vez, inteira, quando a nova ainda não existe: o que a Yuni
escrever ou apagar depois fica como ela deixou. A pasta antiga nunca é apagada nem escrita.
"""

import os
import shutil
import sys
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
    """Copia para uma pasta provisória e renomeia: nunca fica pela metade. Falha é avisada e tentada na vez seguinte."""
    provisoria = nova.with_name(f"{nova.name}.{os.getpid()}.tmp")
    try:
        if nova.exists() or not velha.is_dir():
            return
        shutil.copytree(velha, provisoria, ignore=shutil.ignore_patterns("*.tmp", "*.lock"))
        os.rename(provisoria, nova)  # outra sessão chegou antes: falha, e vale a dela
    except OSError as erro:
        if not nova.exists():
            print(f"yuni: não copiei os dados de {velha} ({erro})", file=sys.stderr)
    finally:
        shutil.rmtree(provisoria, ignore_errors=True)


def pasta_do_git(comum):
    """<pasta comum do git>/yuni, com a fila antiga copiada."""
    nova = Path(comum) / NOVO
    copia(Path(comum) / ANTIGO, nova)
    return nova


variaveis(os.environ)
copia(Path.home() / f".{ANTIGO}", Path.home() / f".{NOVO}")
