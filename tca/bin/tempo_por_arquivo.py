#!/usr/bin/env python3
"""Tempo de cada arquivo da suíte, em JSON — adaptador desta TCA.

O **contrato** é do canon e vale para qualquer stack: imprimir, na última
linha, um objeto `{"<arquivo>": <segundos>}`. A **implementação** é de cada
projeto, porque a TCA não sabe rodar teste de stack nenhuma — é a mesma divisão
de `comandos.testes` e `comandos.contar_testes`.

Este é o adaptador do próprio pacote `tca`, e serve de exemplo legível para
quem precisar escrever o seu: pytest resolve com `--durations`, go com
`go test -json` por pacote, vitest com o seu reporter.

**Por que tempo e não linha.** A medição comparou os dois nesta suíte e o proxy
por linha apontou 18,7% de concentração onde o tempo aponta 66,8% — erro de
3,5x, na direção de dizer que está tudo bem. Proxy que erra para o lado
confortável é pior que lacuna declarada.

**Guarda de reentrância, e ela não é teórica.** A suíte contém um teste do
próprio adaptador. Sem guarda, medir a concentração roda a suíte, que roda o
adaptador, que roda a suíte: a primeira versão deste arquivo estourou o tempo
limite exatamente assim. Qualquer projeto cujo adaptador execute a suíte e cuja
suíte teste o adaptador cai no mesmo buraco — por isso a guarda vive aqui, no
adaptador, e não no teste que a descobriu.
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import time

RAIZ = pathlib.Path(__file__).resolve().parents[2]
MARCA = "TCA_MEDINDO_CONCENTRACAO"


def medir(diretorio: pathlib.Path, raiz: pathlib.Path) -> dict[str, float]:
    ambiente = {**os.environ, MARCA: "1"}
    medidas: dict[str, float] = {}
    for arq in sorted(diretorio.glob("test_*.py")):
        inicio = time.monotonic()
        subprocess.run([sys.executable, str(arq)], capture_output=True,
                       cwd=str(raiz), env=ambiente, timeout=900)
        try:
            nome = arq.relative_to(raiz).as_posix()
        except ValueError:
            nome = arq.name
        medidas[nome] = round(time.monotonic() - inicio, 3)
    return medidas


def main(argv: list[str]) -> int:
    if os.environ.get(MARCA):
        # Reentrância: este processo já é filho de uma medição. Devolver o
        # contrato vazio é o que impede a recursão, e dizer por quê no stderr
        # é o que impede alguém de ler o vazio como "suíte sem arquivos".
        print(f"{MARCA} já definido — medição aninhada recusada", file=sys.stderr)
        print(json.dumps({}), flush=True)
        return 0

    diretorio = pathlib.Path(argv[1]).resolve() if len(argv) > 1 else RAIZ / "tca" / "tests"
    raiz = RAIZ if len(argv) <= 1 else diretorio
    if not diretorio.is_dir():
        print(f"diretório inexistente: {diretorio}", file=sys.stderr)
        print(json.dumps({}), flush=True)
        return 0
    print(json.dumps(medir(diretorio, raiz), ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
