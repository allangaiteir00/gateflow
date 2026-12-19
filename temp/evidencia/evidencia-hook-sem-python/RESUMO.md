# Hooks sem Python quebrado

## O que foi feito
Os hooks tentam `python`, `python3` e `py -3`. Sem nenhum, a retomada avisa uma vez; o portão fica quieto.

## Prova
- Medido no Windows 11: `python` resolve para o atalho da Store e sai com 49.
- `tools/tests/test_interprete.py`: python quebrado cai para `py`; Python normal roda uma vez; sem nenhum, aviso único.
- `py -3 -X utf8 tools/verifica.py` e `claude plugin validate .` passaram.

## Não testado
PowerShell 7 (sem `pwsh` na máquina). Windows PowerShell 5.1 não entende `||`.
