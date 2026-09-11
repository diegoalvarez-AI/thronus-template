#!/usr/bin/env python3
"""Prova de idempotência do núcleo — §1.1, §1.2, §1.3 e §30.

Executa as três propriedades sobre as três arquiteturas sintéticas e grava o
resultado como evidência pequena, versionável.

Executar: python3 tca/tests/prova_idempotencia.py
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_loader(
    "n", importlib.machinery.SourceFileLoader("n", str(RAIZ / "tca/nucleo.py")))
nucleo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nucleo)

ARQS = RAIZ / "tca/tests/arquiteturas"


def entrada(nome):
    return json.loads((ARQS / f"{nome}.json").read_text(encoding="utf-8"))


def derivar(e):
    return nucleo.derivar_obrigacoes(e, catalogo=nucleo.catalogo(),
                                     politicas=nucleo.politicas(),
                                     perfil_cfg=nucleo.perfil(e["perfil"]))


def executores(e):
    return {b["capability"]: (lambda item: {"ok": True})
            for b in e["bindings"]}


def prova(nome):
    e = entrada(nome)
    obr = derivar(e)

    # 1.1 metodológica — N execuções, mesmo resultado semântico
    assinaturas = {json.dumps(derivar(e), sort_keys=True, ensure_ascii=False)
                   for _ in range(5)}

    # 1.2 arquitetura — mesma entrada, delta vazio
    delta = nucleo.delta_de_arquitetura(e, e)

    # 1.3 setup — converge e não recria
    ex = executores(e)
    p1 = nucleo.planejar_setup(obr, e, {}, ex)
    estado1 = nucleo.aplicar_setup(p1, ex)
    p2 = nucleo.planejar_setup(obr, e, estado1, ex)
    estado2 = nucleo.aplicar_setup(p2, ex)
    acoes2 = sorted({i["acao"] for i in p2["itens"]})

    por_origem = {}
    for o in obr:
        por_origem[o["origin"]] = por_origem.get(o["origin"], 0) + 1

    return {
        "projeto": e["projeto"],
        "perfil": e["perfil"],
        "versao_de_arquitetura": nucleo.versao_de_arquitetura(e),
        "capabilities": len(e.get("capabilities", [])),
        "constraints": len(e.get("constraints", [])),
        "obrigacoes": len(obr),
        "obrigacoes_por_origem": dict(sorted(por_origem.items())),
        "idempotencia_metodologica": len(assinaturas) == 1,
        "idempotencia_de_arquitetura": delta["vazio"],
        "acoes_na_segunda_execucao_do_setup": acoes2,
        "idempotencia_de_setup": not ({"CREATE", "UPDATE"} & set(acoes2)),
        "estado_convergido": estado1 == estado2,
        "sem_obrigacao_duplicada": len({o["id"] for o in obr}) == len(obr),
    }


def main() -> int:
    # Deriva do diretório: arquitetura nova entra na prova sem edição aqui.
    nomes = sorted(p.stem for p in ARQS.glob("*.json"))
    provas = [prova(n) for n in nomes]

    # payloads distintos por arquitetura — agnosticismo demonstrado, não afirmado
    conjuntos = [frozenset(o["id"] for o in derivar(entrada(n))) for n in nomes]
    distintos = len(set(conjuntos)) == len(nomes)

    # delta localizado: troca de um binding afeta só a capability trocada
    b = entrada("beta")
    alterado = json.loads(json.dumps(b))
    for binding in alterado["bindings"]:
        if binding["capability"] == "object_storage":
            binding["implementacao"] = "outra-implementacao"
    d = nucleo.delta_de_arquitetura(b, alterado)
    localizado = {i["capability"] for i in d["CHANGED"]} == {"object_storage"}

    resultado = {
        "provas": provas,
        "payloads_distintos_por_arquitetura": distintos,
        "delta_localizado": localizado,
        "aprovado": (distintos and localizado
                     and all(p["idempotencia_metodologica"] for p in provas)
                     and all(p["idempotencia_de_arquitetura"] for p in provas)
                     and all(p["idempotencia_de_setup"] for p in provas)
                     and all(p["estado_convergido"] for p in provas)
                     and all(p["sem_obrigacao_duplicada"] for p in provas)),
    }
    (RAIZ / "tca/tests/prova_idempotencia.json").write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    for p in provas:
        print(f"  {p['projeto']:15} perfil {p['perfil']:11} "
              f"{p['capabilities']:2} capabilities · {p['obrigacoes']:2} obrigações "
              f"· {p['obrigacoes_por_origem']}")
    print(f"\n  payloads distintos: {distintos} · delta localizado: {localizado}")
    print(f"  APROVADO: {resultado['aprovado']}")
    return 0 if resultado["aprovado"] else 1


if __name__ == "__main__":
    print("\nProva de idempotência\n")
    sys.exit(main())
