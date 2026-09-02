#!/usr/bin/env python3
"""Verificação de mutação do núcleo de derivação — §32.

Cada mutação reintroduz um defeito que o modelo corrige. A suíte tem de
reprovar. Mutação sobrevivente é teste que não protege nada.

Executar: python3 tca/tests/mutacoes_nucleo.py
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[2]
NUCLEO = "tca/nucleo.py"
CATALOGO = "tca/capabilities.json"
PERFIL = "profiles/enterprise.json"
SUITE = "tca/tests/test_nucleo.py"

MUTACOES = [
    ("M1", "template passa a nomear tecnologia concreta no catálogo",
     CATALOGO, '"descricao": "Estado transacional com esquema e integridade referencial."',
     '"descricao": "Estado transacional em PostgreSQL."'),

    ("M2", "perfil volta a presumir capability",
     PERFIL, '"obrigacoes_transversais": {',
     '"obrigacoes_transversais": {"escalabilidade.trabalho_pesado_em_fila": {"capability": "queue_or_broker", "transversal_porque": "x"},'),

    ("M3", "obrigação de perfil sem justificativa de transversalidade",
     PERFIL, '"transversal_porque": "vale para qualquer superficie autenticada',
     '"transversal_porque": "", "_": "vale para qualquer superficie autenticada'),

    ("M4", "requisito passa a exigir binding",
     NUCLEO, '"exige_binding": bool(capabilities),',
     '"exige_binding": True,'),

    ("M5", "COMPOSITE agrega as fontes e perde a separação",
     NUCLEO, '        fontes = sorted(registro["fontes"], key=lambda f: (f["tipo"], f["ref"]))',
     '        fontes = [sorted(registro["fontes"], key=lambda f: (f["tipo"], f["ref"]))[0]]'),

    ("M6", "setup duplica recurso lógico já convergido",
     NUCLEO, '        if atual == assinatura:\n            acao, satisfeito = "NO_CHANGE", True',
     '        if False:\n            acao, satisfeito = "NO_CHANGE", True'),

    ("M7", "delta de arquitetura invalida toda a evidência",
     NUCLEO, '        if depende & afetadas:',
     '        if True:'),

    ("M8", "mudança relevante deixa de invalidar dependente",
     NUCLEO, '    afetadas = {i["capability"] for i in\n                delta["ADDED"] + delta["CHANGED"] + delta["REMOVED"]}',
     '    afetadas = set()'),

    ("M9", "teste longo passa a começar sozinho",
     NUCLEO, '    if duracao <= LIMITE_DE_EXECUCAO_AUTOMATICA_S or control_id in autorizados:',
     '    if True:'),

    ("M10", "probe volta a inferir sucesso por status genérico",
     NUCLEO, '    if _STATUS_NU.match(str(probe["success_predicate"])):',
     '    if False:'),

    ("M11", "constraint deixa de bloquear capability declarada",
     NUCLEO, '        if nome in proibidas:\n            raise ArquiteturaInconsistente(',
     '        if False:\n            raise ArquiteturaInconsistente('),

    ("M12", "gate passa a cobrar obrigação de lifecycle futuro",
     NUCLEO, '    return [o for o in obrigacoes if _indice_de_gate(o["lifecycle"]) <= limite]',
     '    return list(obrigacoes)'),

    ("M13", "constraint sem proveniência é aceita",
     NUCLEO, '        if not c.get("source_ref"):\n            raise ArquiteturaInconsistente(\n                f"constraint sobre',
     '        if False:\n            raise ArquiteturaInconsistente(\n                f"constraint sobre'),

    ("M14", "ausência de executor vira capability satisfeita",
     NUCLEO, '            acao, satisfeito = "MANUAL_ACTION_REQUIRED", False',
     '            acao, satisfeito = "MANUAL_ACTION_REQUIRED", True'),
]


def rodar() -> int:
    return subprocess.run([sys.executable, SUITE], cwd=RAIZ,
                          capture_output=True, text=True).returncode


def main() -> int:
    resultados = []
    for codigo, descricao, arquivo, alvo, substituto in MUTACOES:
        caminho = RAIZ / arquivo
        original = caminho.read_text(encoding="utf-8")
        if alvo not in original:
            resultados.append({"mutacao": codigo, "descricao": descricao,
                               "veredito": "ALVO_NAO_ENCONTRADO"})
            print(f"  {codigo:4} ✗ ALVO NÃO ENCONTRADO  {descricao}")
            continue
        caminho.write_text(original.replace(alvo, substituto, 1),
                           encoding="utf-8")
        try:
            saida = rodar()
        finally:
            caminho.write_text(original, encoding="utf-8")
        veredito = "REPROVOU" if saida != 0 else "SOBREVIVEU"
        resultados.append({"mutacao": codigo, "descricao": descricao,
                           "arquivo": arquivo, "veredito": veredito})
        print(f"  {codigo:4} {'✓ reprovou' if saida else '✗ SOBREVIVEU':14} {descricao}")

    final = rodar()
    resultados.append({"mutacao": "—", "descricao": "suíte restaurada",
                       "veredito": "VERDE" if final == 0 else "VERMELHA"})
    (RAIZ / "tca/tests/mutacoes_nucleo.json").write_text(
        json.dumps(resultados, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    sobreviventes = [r for r in resultados if r["veredito"] != "REPROVOU"
                     and r["mutacao"] != "—"]
    print(f"\nsobreviventes: {len(sobreviventes)} · suíte restaurada: "
          f"{resultados[-1]['veredito']}")
    return 1 if sobreviventes or final else 0


if __name__ == "__main__":
    print("\nMutações do núcleo de derivação\n")
    sys.exit(main())
