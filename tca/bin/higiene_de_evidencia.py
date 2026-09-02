#!/usr/bin/env python3
"""EVIDENCE_REPOSITORY_HYGIENE — barra evidência bruta volumosa no Git.

Serve a pre-commit e a CI com a mesma regra. Sem `--staged`, examina tudo que já
está rastreado; com `--staged`, só o que está indo para o commit.

A política é configurável por `.evidencia.json` na raiz. Nada aqui conhece o
projeto que a usa.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import pathlib
import subprocess
import sys

PADRAO = {
    "aviso_bytes": 10 * 1024 * 1024,
    "bloqueio_bytes": 50 * 1024 * 1024,
    "extensoes_bloqueadas": [
        "*.log", "*.dump", "*.pcap", "*.har", "*.sql.gz", "*.tar.gz", "*.zip"],
    "diretorios_bloqueados": [
        "runtime/", "raw-evidence/", "load-test-output/", "soak-output/"],
    "excecoes": [],
}


def politica(raiz: pathlib.Path) -> dict:
    arquivo = raiz / ".evidencia.json"
    if not arquivo.exists():
        return PADRAO
    return {**PADRAO, **json.loads(arquivo.read_text(encoding="utf-8"))}


def arquivos(raiz: pathlib.Path, apenas_staged: bool) -> list[str]:
    comando = (["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"]
               if apenas_staged else ["git", "ls-files"])
    saida = subprocess.run(comando, cwd=raiz, capture_output=True, text=True,
                           check=True).stdout
    return [linha for linha in saida.splitlines() if linha.strip()]


def casa(caminho: str, padroes: list[str]) -> bool:
    nome = pathlib.PurePosixPath(caminho).name
    return any(fnmatch.fnmatch(nome, p) or fnmatch.fnmatch(caminho, p)
               for p in padroes)


def analisar(raiz: pathlib.Path, apenas_staged: bool):
    regras = politica(raiz)
    bloqueios: list[str] = []
    avisos: list[str] = []

    for caminho in arquivos(raiz, apenas_staged):
        if casa(caminho, regras["excecoes"]):
            continue
        alvo = raiz / caminho
        tamanho = alvo.stat().st_size if alvo.is_file() else 0

        if any(d.rstrip("/") + "/" in caminho + "/" for d in regras["diretorios_bloqueados"]):
            bloqueios.append(f"{caminho} — diretório de evidência de runtime")
        elif casa(caminho, regras["extensoes_bloqueadas"]):
            bloqueios.append(f"{caminho} — log/dump não entra no Git")
        elif tamanho > regras["bloqueio_bytes"]:
            bloqueios.append(
                f"{caminho} — {tamanho / 1048576:.1f} MB acima do limite de "
                f"{regras['bloqueio_bytes'] / 1048576:.0f} MB")
        elif tamanho > regras["aviso_bytes"]:
            avisos.append(f"{caminho} — {tamanho / 1048576:.1f} MB, avalie antes de versionar")

    return bloqueios, avisos


def main() -> int:
    analisador = argparse.ArgumentParser()
    analisador.add_argument("--staged", action="store_true")
    opcoes = analisador.parse_args()

    raiz = pathlib.Path(subprocess.run(
        ["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True,
        check=True).stdout.strip())
    bloqueios, avisos = analisar(raiz, opcoes.staged)

    for aviso in avisos:
        print(f"  aviso     {aviso}")
    for bloqueio in bloqueios:
        print(f"  BLOQUEADO {bloqueio}")

    if bloqueios:
        print("\nEVIDENCE_REPOSITORY_HYGIENE: evidência bruta volumosa não é\n"
              "versionada. Guarde o bruto em artifact storage e versione só o\n"
              "manifesto com hash, tamanho e localização.\n"
              "Exceção deliberada: registre em `.evidencia.json`.")
        return 1
    print("higiene de evidência: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
