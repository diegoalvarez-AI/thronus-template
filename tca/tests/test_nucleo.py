#!/usr/bin/env python3
"""Testes do núcleo de derivação — TCA architecture-driven.

Biblioteca padrão apenas. Executar: python3 tca/tests/test_nucleo.py

O que estes testes protegem é uma única tese: **a metodologia não conhece a
stack de projeto nenhum**. Toda obrigação nasce de uma fonte normativa
declarada pelo projeto — requisito, arquitetura, política ou perfil — e a
origem fica registrada para que ninguém precise adivinhar depois de onde a
obrigação veio.
"""
from __future__ import annotations

import copy
import importlib.machinery
import importlib.util
import json
import unittest
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_loader(
    "tca_nucleo",
    importlib.machinery.SourceFileLoader("tca_nucleo", str(PKG / "nucleo.py")))
nucleo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nucleo)

ARQS = Path(__file__).resolve().parent / "arquiteturas"


def arquitetura(nome: str) -> dict:
    return json.loads((ARQS / f"{nome}.json").read_text(encoding="utf-8"))


def derivar(nome_ou_dict, perfil: str | None = None):
    entrada = arquitetura(nome_ou_dict) if isinstance(nome_ou_dict, str) \
        else nome_ou_dict
    if perfil:
        entrada = {**entrada, "perfil": perfil}
    return nucleo.derivar_obrigacoes(entrada, catalogo=nucleo.catalogo(),
                                     politicas=nucleo.politicas(),
                                     perfil_cfg=nucleo.perfil(entrada["perfil"]))


def ids(obrigacoes) -> set[str]:
    return {o["id"] for o in obrigacoes}


# ── Agnosticismo de stack ────────────────────────────────────────────────────
class TestAgnosticismo(unittest.TestCase):
    def test_catalogo_nao_nomeia_tecnologia_concreta(self):
        """O catálogo fala de capability. Tecnologia é binding do projeto."""
        texto = json.dumps(nucleo.catalogo(), ensure_ascii=False).lower()
        proibidos = ("postgres", "postgresql", "mysql", "redis", "celery",
                     "django", "flask", "rails", "kafka", "rabbitmq", "mongo",
                     "s3", "minio", "kubernetes", "docker", "nginx", "next.js",
                     "react", "sentry", "opentelemetry", "gunicorn")
        vazados = sorted(t for t in proibidos if t in texto)
        self.assertEqual(vazados, [], f"catálogo nomeia tecnologia: {vazados}")

    def test_politicas_nao_nomeiam_tecnologia_concreta(self):
        texto = json.dumps(nucleo.politicas(), ensure_ascii=False).lower()
        proibidos = ("postgres", "redis", "celery", "django", "kafka", "s3",
                     "kubernetes", "docker", "sentry")
        self.assertEqual(sorted(t for t in proibidos if t in texto), [])

    def test_perfis_nao_declaram_capability(self):
        """Perfil declara rigor. Presumir capability foi o defeito original."""
        for nome in ("nano", "micro", "agentes", "standard", "enterprise"):
            cfg = nucleo.perfil(nome)
            self.assertNotIn("requisitos_do_produto", cfg,
                             f"perfil {nome} ainda lista obrigações de stack")


# ── §9 A — requisito sem capability ──────────────────────────────────────────
class TestRequisitoSemCapability(unittest.TestCase):
    def test_rnf_de_acessibilidade_sobrevive_sem_capability_accessibility(self):
        obrigacoes = derivar("alpha")
        alvo = [o for o in obrigacoes if o["id"] == "interface.acessibilidade"]
        self.assertEqual(len(alvo), 1, "obrigação de acessibilidade sumiu")
        self.assertEqual(alvo[0]["origin"], "REQUIREMENT_DERIVED")
        self.assertFalse(alvo[0]["exige_binding"],
                         "requisito não precisa de binding para valer")

    def test_capability_accessibility_nao_existe_no_catalogo(self):
        self.assertNotIn("accessibility", nucleo.catalogo(),
                         "o teste acima perde sentido se a capability existir")


# ── §9 B — perfil não inventa capability ─────────────────────────────────────
class TestPerfilNaoPresumeCapability(unittest.TestCase):
    def test_enterprise_sem_fila_nao_gera_obrigacao_de_fila(self):
        obrigacoes = derivar("alpha", perfil="enterprise")
        de_fila = {o["id"] for o in obrigacoes
                   if "queue_or_broker" in o.get("capabilities", [])}
        self.assertEqual(de_fila, set(),
                         f"perfil enterprise inventou obrigação de fila: {de_fila}")

    def test_projeto_com_fila_recebe_as_obrigacoes_de_fila(self):
        """O contraponto: sem ele o teste acima passa por catálogo vazio."""
        obrigacoes = derivar("beta")
        de_fila = {o["id"] for o in obrigacoes
                   if "queue_or_broker" in o.get("capabilities", [])}
        self.assertTrue(de_fila, "projeto com fila ficou sem obrigação de fila")


# ── §9 C — ADR sem binding homônimo ──────────────────────────────────────────
class TestObrigacaoPorArquitetura(unittest.TestCase):
    def test_capability_declarada_gera_obrigacao_mesmo_sem_binding(self):
        entrada = arquitetura("beta")
        sem_binding = copy.deepcopy(entrada)
        sem_binding["bindings"] = [b for b in sem_binding["bindings"]
                                   if b["capability"] != "ai_gateway"]
        obrigacoes = derivar(sem_binding)
        de_ia = {o["id"] for o in obrigacoes
                 if "ai_gateway" in o.get("capabilities", [])}
        self.assertTrue(de_ia, "obrigação de IA sumiu por falta de binding")
        for o in obrigacoes:
            if "ai_gateway" in o.get("capabilities", []):
                self.assertTrue(o["exige_binding"])
                self.assertIn("ai_gateway", o["bindings_ausentes"])


# ── §9 D — constraint bloqueia introdução silenciosa ─────────────────────────
class TestConstraint(unittest.TestCase):
    def test_capability_proibida_nao_entra_por_perfil(self):
        obrigacoes = derivar("gamma", perfil="enterprise")
        proibidas = {c["capability"] for c in arquitetura("gamma")["constraints"]}
        vazadas = {o["id"] for o in obrigacoes
                   if proibidas & set(o.get("capabilities", []))}
        self.assertEqual(vazadas, set(),
                         f"constraint furada por perfil: {vazadas}")

    def test_declarar_capability_proibida_e_erro(self):
        entrada = copy.deepcopy(arquitetura("gamma"))
        proibida = entrada["constraints"][0]["capability"]
        entrada["capabilities"].append({"capability": proibida,
                                        "source_ref": "teste"})
        with self.assertRaises(nucleo.ArquiteturaInconsistente):
            derivar(entrada)

    def test_constraint_exige_proveniencia(self):
        entrada = copy.deepcopy(arquitetura("gamma"))
        entrada["constraints"][0].pop("source_ref")
        with self.assertRaises(nucleo.ArquiteturaInconsistente):
            derivar(entrada)


# ── §9 E, F, G — artifact storage e execução manual ──────────────────────────
class TestArtifactStorage(unittest.TestCase):
    def test_sem_binding_a_capability_nao_esta_satisfeita(self):
        entrada = copy.deepcopy(arquitetura("beta"))
        entrada["bindings"] = [b for b in entrada["bindings"]
                               if b["capability"] != "artifact_storage"]
        obrigacoes = derivar(entrada)
        alvo = [o for o in obrigacoes
                if "artifact_storage" in o.get("capabilities", [])]
        self.assertTrue(alvo)
        for o in alvo:
            self.assertIn("artifact_storage", o["bindings_ausentes"])

    def test_filesystem_controlado_satisfaz_quando_declarado(self):
        obrigacoes = derivar("beta")
        alvo = [o for o in obrigacoes
                if "artifact_storage" in o.get("capabilities", [])]
        self.assertTrue(alvo)
        for o in alvo:
            self.assertEqual(o["bindings_ausentes"], [])

    def test_binding_ausente_bloqueia_o_gate_e_nao_vira_manual(self):
        entrada = copy.deepcopy(arquitetura("beta"))
        entrada["bindings"] = [b for b in entrada["bindings"]
                               if b["capability"] != "artifact_storage"]
        obrigacoes = derivar(entrada)
        avaliacao = nucleo.avaliar_gate(obrigacoes, gate="PRE_DEPLOY_READY",
                                        controles={}, evidencias={})
        self.assertEqual(avaliacao["estado"], "BLOCKED")
        self.assertNotIn("MANUAL_ACTION_REQUIRED",
                         [i["estado"] for i in avaliacao["itens"]
                          if i["motivo"] == "binding ausente"])

    def test_falta_de_executor_produz_acao_manual_sem_satisfazer(self):
        plano = nucleo.planejar_setup(
            derivar("beta"), arquitetura("beta"), estado_atual={},
            executores={})
        manuais = [i for i in plano["itens"]
                   if i["acao"] == "MANUAL_ACTION_REQUIRED"]
        self.assertTrue(manuais, "sem executor deveria exigir ação manual")
        for i in manuais:
            self.assertFalse(i.get("satisfeito"),
                             "ação manual não é capability satisfeita")


# ── Origem e proveniência ────────────────────────────────────────────────────
class TestOrigem(unittest.TestCase):
    def test_toda_obrigacao_declara_origem_valida(self):
        for nome in ("alpha", "beta", "gamma"):
            for o in derivar(nome):
                self.assertIn(o["origin"], nucleo.ORIGENS, f"{nome}/{o['id']}")

    def test_composite_guarda_as_fontes_separadamente(self):
        """Agregar `source_ref` esconde qual metade depende de capability."""
        achou = False
        for nome in ("alpha", "beta", "gamma"):
            for o in derivar(nome):
                if o["origin"] != "COMPOSITE":
                    continue
                achou = True
                tipos = {f["tipo"] for f in o["fontes"]}
                self.assertGreater(len(tipos), 1,
                                   f"{o['id']} é COMPOSITE com um tipo só")
                for f in o["fontes"]:
                    self.assertIn("tipo", f)
                    self.assertIn("ref", f)
                    self.assertIn("source_ref", f)
        self.assertTrue(achou, "nenhuma arquitetura sintética exercita COMPOSITE")

    def test_origem_e_derivada_das_fontes_e_nao_declarada(self):
        for o in derivar("beta"):
            tipos = {f["tipo"] for f in o["fontes"]}
            esperado = "COMPOSITE" if len(tipos) > 1 else f"{tipos.pop()}_DERIVED"
            self.assertEqual(o["origin"], esperado, o["id"])

    def test_profile_derived_exige_justificativa_de_transversalidade(self):
        for nome in ("nano", "micro", "agentes", "standard", "enterprise"):
            for chave, decl in nucleo.perfil(nome).get(
                    "obrigacoes_transversais", {}).items():
                self.assertTrue(decl.get("transversal_porque", "").strip(),
                                f"{nome}/{chave} sem justificativa")

    def test_obrigacao_de_perfil_nao_pode_depender_de_capability(self):
        for nome in ("nano", "micro", "agentes", "standard", "enterprise"):
            for chave, decl in nucleo.perfil(nome).get(
                    "obrigacoes_transversais", {}).items():
                self.assertNotIn("capability", decl,
                                 f"{nome}/{chave} não é transversal")

    def test_exige_binding_apenas_quando_ha_fonte_de_capability(self):
        for nome in ("alpha", "beta", "gamma"):
            for o in derivar(nome):
                tem = any(f["tipo"] == "CAPABILITY" for f in o["fontes"])
                self.assertEqual(o["exige_binding"], tem, o["id"])


# ── §1.1 idempotência metodológica ───────────────────────────────────────────
class TestIdempotenciaMetodologica(unittest.TestCase):
    def test_derivar_n_vezes_produz_o_mesmo_resultado(self):
        for nome in ("alpha", "beta", "gamma"):
            saidas = [json.dumps(derivar(nome), sort_keys=True,
                                 ensure_ascii=False) for _ in range(3)]
            self.assertEqual(len(set(saidas)), 1, nome)

    def test_sem_obrigacao_duplicada(self):
        for nome in ("alpha", "beta", "gamma"):
            todos = [o["id"] for o in derivar(nome)]
            self.assertEqual(len(todos), len(set(todos)), nome)

    def test_arquiteturas_distintas_produzem_payloads_distintos(self):
        a, b, g = (derivar(n) for n in ("alpha", "beta", "gamma"))
        self.assertNotEqual(ids(a), ids(b))
        self.assertNotEqual(ids(b), ids(g))
        self.assertNotEqual(ids(a), ids(g))


# ── §1.2 e §12 idempotência de arquitetura ───────────────────────────────────
class TestDeltaDeArquitetura(unittest.TestCase):
    def test_arquitetura_igual_produz_delta_vazio(self):
        a = arquitetura("beta")
        delta = nucleo.delta_de_arquitetura(a, a)
        self.assertTrue(delta["vazio"], delta)
        self.assertEqual(delta["ADDED"] + delta["CHANGED"] + delta["REMOVED"], [])

    def test_mudanca_cosmetica_nao_gera_delta(self):
        a = arquitetura("beta")
        b = copy.deepcopy(a)
        b["descricao"] = "texto reescrito sem efeito arquitetural"
        b["capabilities"] = list(reversed(b["capabilities"]))
        self.assertEqual(nucleo.versao_de_arquitetura(a),
                         nucleo.versao_de_arquitetura(b))
        self.assertTrue(nucleo.delta_de_arquitetura(a, b)["vazio"])

    def test_mudanca_localizada_gera_delta_localizado(self):
        a = arquitetura("beta")
        b = copy.deepcopy(a)
        for binding in b["bindings"]:
            if binding["capability"] == "object_storage":
                binding["implementacao"] = "outra-implementacao"
        delta = nucleo.delta_de_arquitetura(a, b)
        self.assertFalse(delta["vazio"])
        afetadas = {i["capability"] for i in delta["CHANGED"]}
        self.assertEqual(afetadas, {"object_storage"},
                         "delta vazou para capability não relacionada")

    def test_troca_de_binding_invalida_apenas_evidencia_dependente(self):
        a = arquitetura("beta")
        b = copy.deepcopy(a)
        for binding in b["bindings"]:
            if binding["capability"] == "queue_or_broker":
                binding["implementacao"] = "outro-broker"
        controles = {
            "CTL-WORKER-RECOVERY": {"depends_on": ["queue_or_broker",
                                                   "background_worker"]},
            "CTL-FRONT-BUILD": {"depends_on": ["frontend_runtime"]},
        }
        estado = nucleo.reavaliar_evidencia(
            nucleo.delta_de_arquitetura(a, b), controles,
            {"CTL-WORKER-RECOVERY": "VALID", "CTL-FRONT-BUILD": "VALID"})
        self.assertEqual(estado["CTL-WORKER-RECOVERY"], "REQUIRES_RECHECK")
        self.assertEqual(estado["CTL-FRONT-BUILD"], "VALID")

    def test_capability_removida_aposenta_binding_e_preserva_historico(self):
        a = arquitetura("beta")
        b = copy.deepcopy(a)
        b["capabilities"] = [c for c in b["capabilities"]
                             if c["capability"] != "cache"]
        b["bindings"] = [x for x in b["bindings"]
                         if x["capability"] != "cache"]
        delta = nucleo.delta_de_arquitetura(a, b)
        removidas = {i["capability"] for i in delta["REMOVED"]}
        self.assertEqual(removidas, {"cache"})
        self.assertEqual(delta["REMOVED"][0]["estado"], "RETIRED")
        self.assertIn("source_ref", delta["REMOVED"][0])


# ── §1.3 idempotência de setup ───────────────────────────────────────────────
class TestIdempotenciaDeSetup(unittest.TestCase):
    def _executores(self, entrada):
        return {b["capability"]: (lambda item: {"ok": True})
                for b in entrada["bindings"]}

    def test_primeira_execucao_planeja_criacao(self):
        entrada = arquitetura("beta")
        plano = nucleo.planejar_setup(derivar("beta"), entrada, estado_atual={},
                                      executores=self._executores(entrada))
        self.assertTrue([i for i in plano["itens"] if i["acao"] == "CREATE"])

    def test_segunda_execucao_converge_sem_recriar(self):
        entrada = arquitetura("beta")
        exec_ = self._executores(entrada)
        obrigacoes = derivar("beta")
        plano = nucleo.planejar_setup(obrigacoes, entrada, estado_atual={},
                                      executores=exec_)
        estado = nucleo.aplicar_setup(plano, executores=exec_)
        segundo = nucleo.planejar_setup(obrigacoes, entrada,
                                        estado_atual=estado, executores=exec_)
        acoes = {i["acao"] for i in segundo["itens"]}
        self.assertFalse(acoes & {"CREATE", "UPDATE"},
                         f"segunda execução recriou: {acoes}")
        self.assertTrue(acoes <= {"NO_CHANGE", "VERIFY",
                                  "MANUAL_ACTION_REQUIRED", "BLOCKED"})

    def test_aplicar_duas_vezes_nao_duplica_recurso_logico(self):
        entrada = arquitetura("beta")
        exec_ = self._executores(entrada)
        obrigacoes = derivar("beta")
        estado = nucleo.aplicar_setup(
            nucleo.planejar_setup(obrigacoes, entrada, {}, exec_), exec_)
        estado2 = nucleo.aplicar_setup(
            nucleo.planejar_setup(obrigacoes, entrada, estado, exec_), exec_)
        self.assertEqual(sorted(estado), sorted(estado2))
        self.assertEqual(len(estado2), len(set(estado2)))


# ── §11 gates progressivos ───────────────────────────────────────────────────
class TestGates(unittest.TestCase):
    def test_gate_avalia_apenas_o_seu_lifecycle_e_anteriores(self):
        obrigacoes = derivar("beta")
        av = nucleo.avaliar_gate(obrigacoes, gate="DEVELOPMENT_READY",
                                 controles={}, evidencias={})
        posteriores = {"PRE_DEPLOY_READY", "PRODUCTION_READY"}
        vazadas = [i["id"] for i in av["itens"]
                   if i.get("lifecycle") in posteriores]
        self.assertEqual(vazadas, [],
                         f"gate de desenvolvimento cobrou produção: {vazadas}")

    def test_ordem_dos_gates_e_canonica(self):
        self.assertEqual(nucleo.GATES, (
            "ARCHITECTURE_READY", "ENVIRONMENT_BASELINE_READY",
            "DEVELOPMENT_READY", "HOMOLOGATION_READY", "PRE_DEPLOY_READY",
            "PRODUCTION_READY"))


# ── §18 semântica de SEV ─────────────────────────────────────────────────────
class TestSemanticaDeSev(unittest.TestCase):
    def test_controle_de_gate_futuro_nao_gera_sev(self):
        obrigacoes = derivar("beta")
        sevs = nucleo.sevs_do_gate(obrigacoes, gate="DEVELOPMENT_READY",
                                   controles={}, evidencias={})
        so_de_producao = [s for s in sevs
                          if s.get("lifecycle") == "PRODUCTION_READY"]
        self.assertEqual(so_de_producao, [],
                         "SEV aberta por controle que ainda não é exigido")

    def test_obrigacao_do_gate_corrente_sem_controle_gera_sev(self):
        obrigacoes = derivar("beta")
        sevs = nucleo.sevs_do_gate(obrigacoes, gate="PRODUCTION_READY",
                                   controles={}, evidencias={})
        self.assertTrue(sevs, "gate de produção sem controle deveria abrir SEV")


# ── §16 política de teste longo ──────────────────────────────────────────────
class TestPoliticaDeTesteLongo(unittest.TestCase):
    def test_controle_longo_sem_autorizacao_para_e_pergunta(self):
        controles = {"CTL-SOAK": {"estimated_duration": 1800,
                                  "gate_required": "PRE_DEPLOY_READY",
                                  "can_run_async": True,
                                  "can_block_development": False}}
        decisao = nucleo.decidir_execucao(controles["CTL-SOAK"],
                                          gate_corrente="PRE_DEPLOY_READY",
                                          autorizados=())
        self.assertEqual(decisao["acao"], "STOP_AND_ASK")
        for campo in ("control_id", "duracao", "gate", "necessidade",
                      "alternativa", "impacto"):
            self.assertIn(campo, decisao["reportar"])

    def test_controle_curto_executa_direto(self):
        controle = {"estimated_duration": 30, "gate_required": "DEVELOPMENT_READY",
                    "can_run_async": False, "can_block_development": True}
        self.assertEqual(
            nucleo.decidir_execucao(controle, gate_corrente="DEVELOPMENT_READY",
                                    autorizados=())["acao"], "EXECUTAR")

    def test_controle_longo_autorizado_executa(self):
        controle = {"estimated_duration": 1800, "gate_required": "PRE_DEPLOY_READY",
                    "can_run_async": True, "can_block_development": False}
        self.assertEqual(
            nucleo.decidir_execucao(controle, gate_corrente="PRE_DEPLOY_READY",
                                    autorizados=("CTL-SOAK",),
                                    control_id="CTL-SOAK")["acao"], "EXECUTAR")

    def test_controle_fora_do_gate_corrente_nao_entra_no_caminho_critico(self):
        controle = {"estimated_duration": 10, "gate_required": "PRODUCTION_READY",
                    "can_run_async": True, "can_block_development": False}
        self.assertEqual(
            nucleo.decidir_execucao(controle, gate_corrente="DEVELOPMENT_READY",
                                    autorizados=())["acao"], "ADIAR")


# ── §17 contrato de probe ────────────────────────────────────────────────────
class TestContratoDeProbe(unittest.TestCase):
    def test_probe_sem_predicado_e_recusado(self):
        with self.assertRaises(nucleo.ProbeInvalido):
            nucleo.validar_probe({"expected_behavior": "responde",
                                  "measurement_method": "http"})

    def test_probe_completo_e_aceito(self):
        nucleo.validar_probe({
            "expected_behavior": "rota responde o contrato de erro conhecido",
            "success_predicate": "status == 422 and corpo.code == 'CF-RULE-422'",
            "failure_predicate": "status != 422",
            "measurement_method": "requisição HTTP com status esperado declarado"})

    def test_sucesso_generico_por_status_e_recusado(self):
        """O erro que contou 422 como falha nasceu de predicado implícito.

        Comparação de status sozinha não é predicado: não diz o que a rota
        deveria responder, só que respondeu algum número.
        """
        with self.assertRaises(nucleo.ProbeInvalido):
            nucleo.validar_probe({
                "expected_behavior": "responde",
                "success_predicate": "status == 200",
                "failure_predicate": "status != 200",
                "measurement_method": "http"})


# ── §15 higiene como policy ──────────────────────────────────────────────────
class TestHigieneComoPolicy(unittest.TestCase):
    def test_higiene_de_evidencia_e_politica_do_nucleo(self):
        self.assertIn("evidence_repository_hygiene", nucleo.politicas())

    def test_politica_de_higiene_declara_severidade(self):
        self.assertEqual(
            nucleo.politicas()["evidence_repository_hygiene"]["sev"], "SEV-037")


if __name__ == "__main__":
    unittest.main(verbosity=1)
