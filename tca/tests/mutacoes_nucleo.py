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
EXECUTORES = "tca/executores.py"
SUITE = "tca/tests/test_nucleo.py"
SUITE_BOOT = "tca/tests/test_bootstrap.py"
SUITE_ENT = "tca/tests/test_entrega.py"
SUITE_ID = "tca/tests/test_identidade.py"
SUITE_SUP = "tca/tests/test_superficie_assinada.py"
SUITE_JOR = "tca/tests/test_jornada.py"
LIFECYCLE = "tca/lifecycle.json"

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

    ("J01", "release sem target passa a ser tratado como pronto",
     NUCLEO, '        return {"estado": "NOT_DECLARED", "release": None,',
     '        return {"estado": "HOMOLOGATION_READY", "release": None,'),

    ("J02", "release humano sem transicao deixa de ser UNPROVEN",
     NUCLEO, '    if humano and not transicoes:', '    if False:'),

    ("J03", "detector devolve jornada sempre completa",
     NUCLEO, '    origem = superficies.get(t["uc"])',
     '    return {"estado": "COMPLETE", "porque": "sempre"}\n    origem = superficies.get(t["uc"])'),

    ("J04", "terminal inalcancavel deixa de bloquear",
     NUCLEO, '        if not j["terminal_alcancavel"]:', '        if False:'),

    ("J05", "transicao orfa deixa de ser detectada",
     NUCLEO, '        if j["orfas"]:', '        if False:'),

    ("J06", "superficie ausente deixa de bloquear a transicao",
     NUCLEO, '            return {"estado": "MISSING_SURFACE" if humano',
     '            return {"estado": "COMPLETE" if humano'),

    ("J07", "fronteira externa nao declarada passa por legitima",
     NUCLEO, '        legitima = t["fronteira_externa"] in fronteiras',
     '        legitima = True'),

    ("J08", "capacidade externa e promovida junto com o release",
     NUCLEO, '"capacidade": "PARTIAL",', '"capacidade": "COMPLETE",'),

    ("J09", "fixture que fabrica resultado deixa de ser intervencao",
     NUCLEO, '    if t.get("intervencao") or t["para"] in fabricados:',
     '    if t.get("intervencao"):'),

    ("J10", "escopo volta a ser todos os casos de uso",
     NUCLEO, '        if s["uc"] not in escopo:\n            continue',
     '        if False:\n            continue'),

    ("J11", "alcance deixa de ser exigido para homologacao",
     NUCLEO, '    alcance_ok = all(v == "VERIFIED" for v in alcance.values())',
     '    alcance_ok = True'),

    ("J12", "jornada passa a exigir UI em canal nao interativo",
     NUCLEO, '_DIMENSAO_DO_CANAL = {"web": "UI", "api": "API"}',
     '_DIMENSAO_DO_CANAL = {"web": "UI", "api": "UI"}'),

("J14", "aresta de fronteira externa volta a contar como interna",
     NUCLEO, '        if t.get("fronteira_externa"):\n            continue\n        saindo.setdefault',
     '        saindo.setdefault'),

    ("J13", "delta de jornada passa a marcar toda jornada como afetada",
     NUCLEO, '    tocadas = {j for j, ucs in b.items()\n               if set(ucs) & set(delta_uc["ADDED"] + delta_uc["CHANGED"]\n                                 + delta_uc["REMOVED"])}',
     '    tocadas = set(b)'),

    ("S1", "retira UI de ator humano em canal interativo",
     NUCLEO, '        "UI": (interativo, "gente opera por canal interativo" if interativo',
     '        "UI": (False, "gente opera por canal interativo" if interativo'),

    ("S2", "worker passa a exigir interface humana",
     NUCLEO, '    interativo = bool(canais & set(_CANAIS_INTERATIVOS)) and humano',
     '    interativo = True'),

    ("S3", "integracao M2M passa a contar como ator humano",
     NUCLEO, '_ATORES_HUMANOS = ("humano_interno", "humano_externo")',
     '_ATORES_HUMANOS = ("humano_interno", "humano_externo", "sistema_externo")'),

    ("S4", "detector de cobertura de superficie devolve vazio",
     NUCLEO, '        "dimensoes_sem_cenario": sorted(set(DIMENSOES) - exigidas),',
     '        "dimensoes_sem_cenario": [],'),

    ("S5", "comparacao de superficies sempre diz iguais",
     NUCLEO, '            a = set((antes.get(nome) or {}).get(eixo, []))',
     '            a = set((depois.get(nome) or {}).get(eixo, []))'),

    ("S6", "superficie sai da assinatura e volta a ser invisivel",
     NUCLEO, '            "digest": _digest([itens, superficies])}',
     '            "digest": _digest([itens])}'),

    ("S7", "gate da dimensao sai da assinatura de superficie",
     NUCLEO, '    return [f"{uc}:{dim}@{ciclo}" for uc, dim, ciclo in sorted(itens)]',
     '    return [f"{uc}:{dim}" for uc, dim, ciclo in sorted(itens)]'),

    ("S8", "dimensao NOT_REQUIRED passa a entrar na assinatura",
     NUCLEO, '            if d["necessidade"] == "REQUIRED":\n                itens.append((s["uc"], nome, d["lifecycle"]))',
     '            if True:\n                itens.append((s["uc"], nome, d["lifecycle"]))'),

    ("S9", "detector de ator sem cenario devolve vazio",
     NUCLEO, '        "atores_sem_cenario": sorted(set(ATORES) - atores),',
     '        "atores_sem_cenario": [],'),

    ("S10", "detector de canal sem cenario devolve vazio",
     NUCLEO, '        "canais_sem_cenario": sorted(set(CANAIS) - canais),',
     '        "canais_sem_cenario": [],'),

    ("M12", "gate passa a cobrar obrigação de lifecycle futuro",
     NUCLEO, '    return [o for o in obrigacoes if _indice_de_gate(o["lifecycle"]) <= limite]',
     '    return list(obrigacoes)'),

    ("M13", "constraint sem proveniência é aceita",
     NUCLEO, '        if not c.get("source_ref"):\n            raise ArquiteturaInconsistente(\n                f"constraint sobre',
     '        if False:\n            raise ArquiteturaInconsistente(\n                f"constraint sobre'),

    ("M14", "ausência de executor vira capability satisfeita",
     NUCLEO, '            acao, satisfeito = "MANUAL_ACTION_REQUIRED", False',
     '            acao, satisfeito = "MANUAL_ACTION_REQUIRED", True'),

    ("M15", "init duplica metadata em vez de preservar",
     NUCLEO, '        acao = "NO_CHANGE" if alvo.exists() else "CREATE"',
     '        acao = "CREATE"'),

    ("M16", "init passa a inferir stack",
     NUCLEO, '            "capabilities": [], "bindings": [], "constraints": [],',
     '            "capabilities": [{"capability": "relational_database", "source_ref": "presumido"}], "bindings": [], "constraints": [],'),

    ("M17", "registro hardcoda tecnologia",
     EXECUTORES, 'TIPOS = ("SetupExecutor", "VerificationExecutor", "EvidenceCollector",\n         "ArtifactStoreAdapter")',
     'TIPOS = ("SetupExecutor", "VerificationExecutor", "EvidenceCollector",\n         "ArtifactStoreAdapter", "PostgresExecutor")'),

    ("M18", "resolve executor incompatível",
     EXECUTORES, '        if capability is not None and not _atende(\n                manifesto["supported_capabilities"], capability):\n            continue',
     '        if False:\n            continue'),

    ("M19", "ausência de executor vira sucesso",
     NUCLEO, '            acao, satisfeito = "MANUAL_ACTION_REQUIRED", False\n        elif atual is None:',
     '            acao, satisfeito = "NO_CHANGE", True\n        elif atual is None:'),

    ("M20", "ação manual passa a satisfazer o gate",
     NUCLEO, '    pendentes = {i["capability"] for i in plano["itens"]\n                 if i.get("capability") and not i.get("satisfeito")',
     '    pendentes = {i["capability"] for i in plano["itens"]\n                 if False and i.get("capability") and not i.get("satisfeito")'),

    ("M21", "artifact store nasce apontando para o versionamento",
     NUCLEO, '            "artifact_store": None,',
     '            "artifact_store": {"tipo": "git", "raiz": "."},'),

    ("M22", "resolução de executor deixa de ser determinística",
     EXECUTORES, '    return sorted(achados,\n                  key=lambda m: (tuple(-x for x in _especificidade(m)),\n                                 m["executor_id"]))[0]',
     '    return achados[0]'),

    ("M23", "manifesto incompleto é aceito",
     EXECUTORES, '        if campo not in manifesto:\n            raise ManifestoInvalido(f"{origem.name}: falta {campo}")',
     '        if False:\n            raise ManifestoInvalido(f"{origem.name}: falta {campo}")'),

    ("E1", "UC web humano deixa de exigir UI",
     NUCLEO, '        "UI": (interativo, "gente opera por canal interativo"',
     '        "UI": (False, "gente opera por canal interativo"'),

    ("E2", "UC com estado deixa de exigir persistência",
     NUCLEO, '        "PERSISTENCE": (persiste,', '        "PERSISTENCE": (False,'),

    ("E3", "UC remoto deixa de exigir API",
     NUCLEO, '        "API": (remoto, f"alcançado por canal remoto',
     '        "API": (False, f"alcançado por canal remoto'),

    ("E4", "UC protegido deixa de exigir autorização",
     NUCLEO, '        "AUTHZ": (protegido and "identity" in capabilities,',
     '        "AUTHZ": (False,'),

    ("E5", "job interno passa a exigir UI",
     NUCLEO, '    interativo = bool(canais & set(_CANAIS_INTERATIVOS)) and humano',
     '    interativo = True'),

    ("E6", "perfil volta a poder impor frontend",
     NUCLEO, '        "UAT": (humano, "há ator humano para aceitar"',
     '        "UAT": (True, "há ator humano para aceitar"'),

    ("E7", "cobertura de produto ignora dimensão faltando",
     NUCLEO, '        "PRODUCT_COVERAGE": produto,',
     '        "PRODUCT_COVERAGE": 100.0,'),

    ("E8", "derivação deixa de ser determinística",
     NUCLEO, '    for caso in sorted(entrada.get("casos_de_uso", []), key=lambda c: c.get("id", "")):',
     '    for caso in reversed(entrada.get("casos_de_uso", [])):'),

    ("E9", "delta de superfície contamina UC não afetado",
     NUCLEO, '        "CHANGED": sorted(u for u in set(a) & set(b) if a[u] != b[u]),\n        "UNCHANGED": sorted(u for u in set(a) & set(b) if a[u] == b[u]),',
     '        "CHANGED": sorted(set(a) & set(b)),\n        "UNCHANGED": [],'),

    ("E10", "gate de homologação deixa de bloquear com P0",
     NUCLEO, '        "estado": "BLOCKED" if gaps else "OK",\n        "gaps": gaps,',
     '        "estado": "OK",\n        "gaps": [],'),

    ("E11", "dimensão declarada sem evidência conta como entregue",
     NUCLEO, '            if atual != "VERIFIED":\n                faltando.append(nome)',
     '            if atual not in ("VERIFIED", "DECLARED"):\n                faltando.append(nome)'),

    ("E12", "caso de uso sem proveniência é aceito",
     NUCLEO, '    if not caso.get("source_ref"):\n        raise ArquiteturaInconsistente(',
     '    if False:\n        raise ArquiteturaInconsistente('),

    ("E13", "gate de homologação cobra dimensão de lifecycle posterior",
     NUCLEO, '            if _indice_de_gate(d["lifecycle"]) > limite:\n                continue',
     '            if False:\n                continue'),

    ("E14", "HOMOLOGATION_READY sai do lifecycle",
     LIFECYCLE, '"HOMOLOGATION_READY"', '"HOMOLOGATION_READY_REMOVIDO"'),

    ("E15", "adiamento de dimensão é aceito sem validar o gate",
     NUCLEO, '        if gate not in GATES:\n            raise ArquiteturaInconsistente(',
     '        if False:\n            raise ArquiteturaInconsistente('),

    ("I01", "gate da obrigacao sai da assinatura: adiar deixa de ser mudanca",
     NUCLEO, '    itens = sorted((o["id"], o["lifecycle"]) for o in obrigacoes)',
     '    itens = sorted((o["id"], "") for o in obrigacoes)'),

    ("I02", "remocao de obrigacao passa a ser classificada como acrescimo",
     NUCLEO, '    efeito = ("QUEBRA" if houve_remocao else',
     '    efeito = ("ADITIVA" if houve_remocao else'),

    ("I03", "acrescimo de obrigacao passa por neutro",
     NUCLEO, '              "ADITIVA" if houve_adicao else "NEUTRA")',
     '              "NEUTRA" if houve_adicao else "NEUTRA")'),

    ("I04", "bump de patch passa a bastar para mudanca aditiva",
     NUCLEO, '_BUMP_MINIMO = {"NEUTRA": "patch", "ADITIVA": "minor", "QUEBRA": "minor"}',
     '_BUMP_MINIMO = {"NEUTRA": "patch", "ADITIVA": "patch", "QUEBRA": "patch"}'),

    ("I05", "versao parada passa a contar como bump",
     NUCLEO, '    if b <= a:\n        return False',
     '    if b < a:\n        return False'),

    ("I06", "canon divergente do atestado deixa de reprovar",
     NUCLEO, '    if not canon_bate:\n        falhas.append("CANON_SEM_ATESTADO")',
     '    if not True:\n        falhas.append("CANON_SEM_ATESTADO")'),

    ("I07", "obrigacao mudada sem atestado deixa de reprovar",
     NUCLEO, '    if mudanca["efeito"] != "NEUTRA":\n        falhas.append("OBRIGACOES_MUDARAM_SEM_ATESTADO")',
     '    if False:\n        falhas.append("OBRIGACOES_MUDARAM_SEM_ATESTADO")'),

    ("I08", "lock sem assinatura passa a ser reportado como OK",
     NUCLEO, '        return {"estado": "INDETERMINADO",',
     '        return {"estado": "OK",'),

    ("I09", "obrigacao declarada e inalcancavel deixa de ser detectada",
     NUCLEO, '        "inalcancaveis": sorted(declaradas - derivadas),',
     '        "inalcancaveis": [],'),

    ("I10", "capability sem arquitetura de referencia deixa de ser detectada",
     NUCLEO, '        "capabilities_sem_arquitetura_de_referencia": sorted(todas - exercidas),',
     '        "capabilities_sem_arquitetura_de_referencia": [],'),
]


def rodar() -> int:
    """As duas suítes: mutação no núcleo pode aparecer só no bootstrap."""
    for suite in (SUITE, SUITE_BOOT, SUITE_ENT, SUITE_ID, SUITE_SUP,
                  SUITE_JOR):
        codigo = subprocess.run([sys.executable, suite], cwd=RAIZ,
                                capture_output=True, text=True).returncode
        if codigo != 0:
            return codigo
    return 0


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
