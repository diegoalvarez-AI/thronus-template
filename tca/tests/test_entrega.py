#!/usr/bin/env python3
"""Superfície de entrega — um UC não é entregue por existir regra.

Biblioteca padrão apenas. Executar: python3 tca/tests/test_entrega.py

A TCA sabia dizer que uma obrigação transversal estava satisfeita e não sabia
perguntar **entregue a quem, por onde**. Um projeto podia fechar vinte e duas
Micro Specs, passar no portão de produto, e não ter uma linha de persistência,
nenhum endpoint e nenhuma tela.

Aqui a necessidade de cada dimensão é **derivada dos fatos do UC** — quem é o
ator, por que canal chega, se muda estado, se persiste, se é protegido, se
atravessa fronteira externa. Nunca do perfil, nunca da stack.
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


def uc(identificador="UC-001", **fatos):
    base = {"id": identificador, "titulo": "caso sintético",
            "atores": ["humano_interno"], "canais": ["web"],
            "muta_estado": True, "persiste": True, "protegido": True,
            "boundary_externo": False,
            "source_ref": "docs/use-cases/UC-001.md"}
    base.update(fatos)
    return base


def arquitetura(*casos, perfil="standard", **extra):
    entrada = {"schema": "tca/architecture-input/1", "projeto": "T",
               "perfil": perfil,
               "capabilities": [{"capability": "relational_database",
                                 "source_ref": "ADR-T"},
                                {"capability": "identity", "source_ref": "ADR-T"},
                                {"capability": "audit", "source_ref": "ADR-T"},
                                {"capability": "frontend_runtime",
                                 "source_ref": "ADR-T"}],
               "bindings": [{"capability": c["capability"],
                             "implementacao": "impl-do-projeto", "config": {},
                             "source_ref": "ADR-T"}
                            for c in ({"capability": "relational_database"},
                                      {"capability": "identity"},
                                      {"capability": "audit"},
                                      {"capability": "frontend_runtime"})],
               "constraints": [], "requisitos": [],
               "casos_de_uso": list(casos)}
    entrada.update(extra)
    return entrada


def surfaces(entrada):
    return nucleo.derivar_superficies(entrada)


def de(entrada, identificador="UC-001"):
    return next(s for s in surfaces(entrada) if s["uc"] == identificador)


# ── 1..6 — necessidade derivada dos fatos ────────────────────────────────────
class TestNecessidade(unittest.TestCase):
    def test_1_uc_web_humano_sem_ui_nao_e_entregue(self):
        s = de(arquitetura(uc()))
        self.assertEqual(s["dimensoes"]["UI"]["necessidade"], "REQUIRED")
        self.assertNotEqual(s["estado"], "DELIVERED")
        self.assertIn("UI", s["faltando"])

    def test_2_uc_com_estado_sem_persistencia_nao_e_entregue(self):
        s = de(arquitetura(uc(persiste=True)))
        self.assertEqual(s["dimensoes"]["PERSISTENCE"]["necessidade"], "REQUIRED")
        self.assertIn("PERSISTENCE", s["faltando"])

    def test_3_uc_remoto_sem_api_nao_e_entregue(self):
        s = de(arquitetura(uc(atores=["sistema_externo"], canais=["api"])))
        self.assertEqual(s["dimensoes"]["API"]["necessidade"], "REQUIRED")
        self.assertIn("API", s["faltando"])

    def test_4_uc_protegido_sem_permissao_nao_e_entregue(self):
        s = de(arquitetura(uc(protegido=True)))
        for dimensao in ("AUTHN", "AUTHZ"):
            self.assertEqual(s["dimensoes"][dimensao]["necessidade"], "REQUIRED")
            self.assertIn(dimensao, s["faltando"])

    def test_5_job_interno_dispensa_ui(self):
        s = de(arquitetura(uc(atores=["agendador"], canais=["fila"],
                              protegido=False)))
        self.assertEqual(s["dimensoes"]["UI"]["necessidade"], "NOT_REQUIRED")
        self.assertEqual(s["dimensoes"]["API"]["necessidade"], "NOT_REQUIRED")
        self.assertNotIn("UI", s["faltando"])

    def test_6_perfil_nao_impoe_frontend_a_projeto_api_only(self):
        somente_api = uc(atores=["sistema_externo"], canais=["api"])
        for perfil in ("nano", "micro", "agentes", "standard", "enterprise"):
            s = de(arquitetura(somente_api, perfil=perfil))
            self.assertEqual(s["dimensoes"]["UI"]["necessidade"], "NOT_REQUIRED",
                             f"perfil {perfil} impôs UI")
            self.assertEqual(s["dimensoes"]["UAT"]["necessidade"], "NOT_REQUIRED",
                             f"perfil {perfil} impôs UAT sem ator humano")

    def test_dimensoes_sempre_exigidas(self):
        s = de(arquitetura(uc(atores=["agendador"], canais=["fila"],
                              muta_estado=False, persiste=False,
                              protegido=False)))
        for dimensao in ("DOMAIN", "APPLICATION", "ENVIRONMENT"):
            self.assertEqual(s["dimensoes"][dimensao]["necessidade"], "REQUIRED")

    def test_boundary_externo_exige_integracao(self):
        s = de(arquitetura(uc(boundary_externo=True)))
        self.assertEqual(s["dimensoes"]["INTEGRATION"]["necessidade"], "REQUIRED")
        sem = de(arquitetura(uc(boundary_externo=False)))
        self.assertEqual(sem["dimensoes"]["INTEGRATION"]["necessidade"],
                         "NOT_REQUIRED")

    def test_mutacao_remota_exige_idempotencia(self):
        s = de(arquitetura(uc(muta_estado=True, canais=["api"],
                              atores=["sistema_externo"])))
        self.assertEqual(s["dimensoes"]["IDEMPOTENCY"]["necessidade"], "REQUIRED")
        leitura = de(arquitetura(uc(muta_estado=False, persiste=False)))
        self.assertEqual(leitura["dimensoes"]["IDEMPOTENCY"]["necessidade"],
                         "NOT_REQUIRED")

    def test_auditoria_exigida_quando_muta_e_protegido(self):
        s = de(arquitetura(uc(muta_estado=True, protegido=True)))
        self.assertEqual(s["dimensoes"]["AUDIT"]["necessidade"], "REQUIRED")

    def test_toda_necessidade_declara_porque(self):
        for s in surfaces(arquitetura(uc(), uc("UC-002", atores=["agendador"],
                                             canais=["fila"]))):
            for dimensao, d in s["dimensoes"].items():
                self.assertTrue(d["porque"].strip(), f"{s['uc']}/{dimensao}")


# ── entregue só quando verificado ────────────────────────────────────────────
class TestEntrega(unittest.TestCase):
    def _tudo_verificado(self, entrada, identificador="UC-001"):
        s = de(entrada, identificador)
        return {f"{identificador}:{d}": "VERIFIED"
                for d, v in s["dimensoes"].items()
                if v["necessidade"] == "REQUIRED"}

    def test_uc_com_todas_as_dimensoes_verificadas_e_entregue(self):
        entrada = arquitetura(uc())
        estado = self._tudo_verificado(entrada)
        s = next(x for x in nucleo.derivar_superficies(entrada, estado=estado)
                 if x["uc"] == "UC-001")
        self.assertEqual(s["estado"], "DELIVERED")
        self.assertEqual(s["faltando"], [])

    def test_uma_dimensao_declarada_sem_evidencia_nao_entrega(self):
        entrada = arquitetura(uc())
        estado = self._tudo_verificado(entrada)
        estado["UC-001:UI"] = "DECLARED"
        s = next(x for x in nucleo.derivar_superficies(entrada, estado=estado)
                 if x["uc"] == "UC-001")
        self.assertNotEqual(s["estado"], "DELIVERED")
        self.assertIn("UI", s["faltando"])

    def test_dimensao_nao_exigida_nao_impede_entrega(self):
        entrada = arquitetura(uc(atores=["agendador"], canais=["fila"],
                                 protegido=False, boundary_externo=False))
        estado = self._tudo_verificado(entrada)
        s = next(x for x in nucleo.derivar_superficies(entrada, estado=estado)
                 if x["uc"] == "UC-001")
        self.assertEqual(s["estado"], "DELIVERED")


# ── 7 — coberturas ───────────────────────────────────────────────────────────
class TestCoberturas(unittest.TestCase):
    def test_7_cobertura_de_produto_nao_chega_a_cem_com_lacuna(self):
        entrada = arquitetura(uc())
        estado = {f"UC-001:{d}": "VERIFIED"
                  for d, v in de(entrada)["dimensoes"].items()
                  if v["necessidade"] == "REQUIRED" and d != "UI"}
        c = nucleo.coberturas(entrada, estado=estado)
        self.assertEqual(c["DOMAIN_COVERAGE"], 100.0)
        self.assertEqual(c["APPLICATION_COVERAGE"], 100.0)
        self.assertLess(c["DELIVERY_SURFACE_COVERAGE"], 100.0)
        self.assertLess(c["PRODUCT_COVERAGE"], 100.0,
                        "cobertura de produto cheia com UI faltando")

    def test_cobertura_de_produto_cheia_so_com_tudo_verificado(self):
        entrada = arquitetura(uc())
        estado = {f"UC-001:{d}": "VERIFIED"
                  for d, v in de(entrada)["dimensoes"].items()
                  if v["necessidade"] == "REQUIRED"}
        c = nucleo.coberturas(entrada, estado=estado)
        self.assertEqual(c["PRODUCT_COVERAGE"], 100.0)

    def test_coberturas_sao_separadas(self):
        c = nucleo.coberturas(arquitetura(uc()), estado={})
        for chave in ("DOMAIN_COVERAGE", "APPLICATION_COVERAGE",
                      "DELIVERY_SURFACE_COVERAGE", "ENVIRONMENT_COVERAGE",
                      "E2E_COVERAGE", "PRODUCT_COVERAGE"):
            self.assertIn(chave, c)

    def test_dominio_verde_nao_arrasta_entrega(self):
        """O defeito em uma linha: regra pronta não é produto pronto."""
        entrada = arquitetura(uc())
        estado = {"UC-001:DOMAIN": "VERIFIED", "UC-001:APPLICATION": "VERIFIED"}
        c = nucleo.coberturas(entrada, estado=estado)
        self.assertEqual(c["DOMAIN_COVERAGE"], 100.0)
        self.assertEqual(c["APPLICATION_COVERAGE"], 100.0)
        self.assertEqual(c["DELIVERY_SURFACE_COVERAGE"], 0.0)
        self.assertEqual(c["E2E_COVERAGE"], 0.0)
        # Miolo pronto move a agulha do produto muito pouco: é essa distância
        # que a cobertura agregada escondia.
        self.assertLess(c["PRODUCT_COVERAGE"], 20.0)
        self.assertEqual(c["entregues"], 0)

    def test_projeto_sem_uc_nao_quebra(self):
        entrada = arquitetura()
        self.assertEqual(surfaces(entrada), [])
        self.assertIsNone(nucleo.coberturas(entrada, estado={})["PRODUCT_COVERAGE"])


# ── 8, 9 — idempotência e delta ──────────────────────────────────────────────
class TestIdempotencia(unittest.TestCase):
    def test_8_segunda_derivacao_e_identica(self):
        entrada = arquitetura(uc(), uc("UC-002", atores=["agendador"],
                                       canais=["fila"]))
        saidas = {json.dumps(surfaces(entrada), sort_keys=True,
                             ensure_ascii=False) for _ in range(3)}
        self.assertEqual(len(saidas), 1)

    def test_8b_ordem_de_declaracao_nao_muda_o_resultado(self):
        """Chamar duas vezes o mesmo objeto não prova determinismo.

        A saída tem de ser a mesma com os casos declarados em qualquer ordem,
        senão dois projetos idênticos divergem por acidente de edição.
        """
        a = uc("UC-001")
        b = uc("UC-002", atores=["agendador"], canais=["fila"], protegido=False)
        direta = surfaces(arquitetura(a, b))
        invertida = surfaces(arquitetura(b, a))
        self.assertEqual([s["uc"] for s in direta], ["UC-001", "UC-002"])
        self.assertEqual(json.dumps(direta, sort_keys=True, ensure_ascii=False),
                         json.dumps(invertida, sort_keys=True, ensure_ascii=False))

    def test_9_mudanca_de_arquitetura_recalcula_so_o_afetado(self):
        antes = arquitetura(uc(), uc("UC-002", atores=["agendador"],
                                     canais=["fila"], protegido=False))
        depois = copy.deepcopy(antes)
        for caso in depois["casos_de_uso"]:
            if caso["id"] == "UC-002":
                caso["canais"] = ["api"]
                caso["atores"] = ["sistema_externo"]

        delta = nucleo.delta_de_superficies(antes, depois)
        self.assertEqual(sorted(delta["CHANGED"]), ["UC-002"])
        self.assertEqual(delta["UNCHANGED"], ["UC-001"])
        self.assertTrue(delta["ADDED"] == delta["REMOVED"] == [])

    def test_delta_vazio_quando_nada_muda(self):
        entrada = arquitetura(uc())
        self.assertTrue(nucleo.delta_de_superficies(entrada, entrada)["vazio"])

    def test_uc_novo_aparece_como_added(self):
        antes = arquitetura(uc())
        depois = arquitetura(uc(), uc("UC-002"))
        delta = nucleo.delta_de_superficies(antes, depois)
        self.assertEqual(delta["ADDED"], ["UC-002"])
        self.assertEqual(delta["UNCHANGED"], ["UC-001"])


# ── 10 — gate ────────────────────────────────────────────────────────────────
class TestGateDeHomologacao(unittest.TestCase):
    def test_gate_esta_no_lifecycle_canonico(self):
        self.assertIn("HOMOLOGATION_READY", nucleo.GATES)
        self.assertLess(nucleo.GATES.index("DEVELOPMENT_READY"),
                        nucleo.GATES.index("HOMOLOGATION_READY"))
        self.assertLess(nucleo.GATES.index("HOMOLOGATION_READY"),
                        nucleo.GATES.index("PRE_DEPLOY_READY"))

    def test_10_gate_bloqueia_com_p0(self):
        entrada = arquitetura(uc())
        avaliacao = nucleo.avaliar_homologacao(entrada, estado={})
        self.assertEqual(avaliacao["estado"], "BLOCKED")
        p0 = [g for g in avaliacao["gaps"]
              if g["classificacao"] == "P0_HOMOLOGATION_BLOCKER"]
        self.assertTrue(p0)
        self.assertIn("UI", {g["dimensao"] for g in p0})

    def test_gate_libera_quando_nao_ha_p0(self):
        entrada = arquitetura(uc())
        estado = {f"UC-001:{d}": "VERIFIED"
                  for d, v in de(entrada)["dimensoes"].items()
                  if v["necessidade"] == "REQUIRED"}
        avaliacao = nucleo.avaliar_homologacao(entrada, estado=estado)
        self.assertEqual(avaliacao["estado"], "OK")
        self.assertEqual(avaliacao["gaps"], [])

    def test_dimensao_adiada_para_gate_posterior_nao_e_p0(self):
        """O portão de homologação não cobra o que só é exigido depois dele."""
        adiado = uc(boundary_externo=True,
                    lifecycle_por_dimensao={"INTEGRATION": "PRE_DEPLOY_READY"})
        entrada = arquitetura(adiado)
        s = de(entrada)
        self.assertEqual(s["dimensoes"]["INTEGRATION"]["necessidade"], "REQUIRED")
        self.assertIn("INTEGRATION", s["faltando"])

        dimensoes = {g["dimensao"]
                     for g in nucleo.avaliar_homologacao(entrada, estado={})["gaps"]}
        self.assertNotIn("INTEGRATION", dimensoes)
        self.assertIn("UI", dimensoes, "as demais continuam sendo cobradas")

    def test_adiamento_para_gate_desconhecido_e_recusado(self):
        with self.assertRaises(nucleo.ArquiteturaInconsistente):
            surfaces(arquitetura(uc(
                lifecycle_por_dimensao={"INTEGRATION": "GATE_INVENTADO"})))
        with self.assertRaises(nucleo.ArquiteturaInconsistente):
            surfaces(arquitetura(uc(
                lifecycle_por_dimensao={"DIMENSAO_INVENTADA": "PRE_DEPLOY_READY"})))

    def test_gap_de_dimensao_nao_exigida_nao_existe(self):
        entrada = arquitetura(uc(atores=["agendador"], canais=["fila"],
                                 protegido=False))
        dimensoes = {g["dimensao"]
                     for g in nucleo.avaliar_homologacao(entrada, estado={})["gaps"]}
        self.assertNotIn("UI", dimensoes)
        self.assertNotIn("AUTHZ", dimensoes)


# ── requisitos de superfície no setup/backlog ────────────────────────────────
class TestRequisitosDeSuperficie(unittest.TestCase):
    def test_setup_gera_requisito_por_uc_e_dimensao(self):
        entrada = arquitetura(uc(), uc("UC-002", atores=["agendador"],
                                       canais=["fila"], protegido=False))
        requisitos = nucleo.requisitos_de_superficie(entrada)
        ids = {r["id"] for r in requisitos}
        self.assertIn("UC-001:UI", ids)
        self.assertNotIn("UC-002:UI", ids)
        for r in requisitos:
            self.assertIn("lifecycle", r)
            self.assertTrue(r["porque"].strip())
            self.assertTrue(r["source_ref"].strip())

    def test_requisitos_nao_duplicam(self):
        entrada = arquitetura(uc(), uc("UC-002"))
        ids = [r["id"] for r in nucleo.requisitos_de_superficie(entrada)]
        self.assertEqual(len(ids), len(set(ids)))

    def test_uc_sem_proveniencia_e_recusado(self):
        entrada = arquitetura(uc())
        entrada["casos_de_uso"][0].pop("source_ref")
        with self.assertRaises(nucleo.ArquiteturaInconsistente):
            surfaces(entrada)

    def test_ator_ou_canal_desconhecido_e_recusado(self):
        with self.assertRaises(nucleo.ArquiteturaInconsistente):
            surfaces(arquitetura(uc(atores=["inventado"])))
        with self.assertRaises(nucleo.ArquiteturaInconsistente):
            surfaces(arquitetura(uc(canais=["telepatia"])))


# ── compatibilidade retroativa ───────────────────────────────────────────────
class TestCompatibilidadeRetroativa(unittest.TestCase):
    """Projeto que existia antes das dimensões não pode quebrar."""

    def setUp(self):
        import shutil
        import tempfile
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def _projeto_legado(self) -> dict:
        """Entrada arquitetural sem a chave `casos_de_uso`, como as antigas."""
        entrada = arquitetura()
        entrada.pop("casos_de_uso")
        return entrada

    def test_entrada_sem_casos_de_uso_nao_quebra(self):
        legado = self._projeto_legado()
        self.assertEqual(nucleo.derivar_superficies(legado), [])
        self.assertEqual(nucleo.requisitos_de_superficie(legado), [])
        c = nucleo.coberturas(legado, estado={})
        self.assertIsNone(c["PRODUCT_COVERAGE"])
        self.assertEqual(c["casos_de_uso"], 0)

    def test_gate_de_projeto_legado_nao_inventa_gap(self):
        avaliacao = nucleo.avaliar_homologacao(self._projeto_legado(), estado={})
        self.assertEqual(avaliacao["gaps"], [])
        self.assertEqual(avaliacao["estado"], "OK")

    def test_derivacao_de_obrigacoes_ignora_casos_de_uso(self):
        """As obrigações transversais seguem derivando como antes."""
        legado = self._projeto_legado()
        com_uc = arquitetura(uc())
        chaves = lambda e: {o["id"] for o in nucleo.derivar_obrigacoes(
            e, catalogo=nucleo.catalogo(), politicas=nucleo.politicas(),
            perfil_cfg=nucleo.perfil("standard"))}
        self.assertEqual(chaves(legado), chaves(com_uc))

    def test_auditar_e_mapear_estado_de_projeto_existente(self):
        """Declarar os UCs depois expõe as lacunas sem alterar nada mais."""
        legado = self._projeto_legado()
        auditado = copy.deepcopy(legado)
        auditado["casos_de_uso"] = [uc("UC-001"), uc("UC-002",
                                                     atores=["agendador"],
                                                     canais=["fila"],
                                                     protegido=False)]
        delta = nucleo.delta_de_superficies(legado, auditado)
        self.assertEqual(delta["ADDED"], ["UC-001", "UC-002"])
        self.assertEqual(delta["REMOVED"], [])

        gaps = nucleo.avaliar_homologacao(auditado, estado={})["gaps"]
        self.assertTrue(gaps)
        self.assertEqual({g["classificacao"] for g in gaps},
                         {"P0_HOMOLOGATION_BLOCKER"})

    def test_segunda_execucao_da_migracao_e_no_change(self):
        auditado = arquitetura(uc("UC-001"), uc("UC-002"))
        primeira = nucleo.derivar_superficies(auditado)
        segunda = nucleo.derivar_superficies(auditado)
        self.assertEqual(json.dumps(primeira, sort_keys=True, ensure_ascii=False),
                         json.dumps(segunda, sort_keys=True, ensure_ascii=False))
        self.assertTrue(nucleo.delta_de_superficies(auditado, auditado)["vazio"])

    def test_bootstrap_cria_o_estado_de_entrega(self):
        plano = nucleo.plano_de_bootstrap(self.tmp, projeto="P", perfil="nano")
        nucleo.aplicar_bootstrap(plano)
        alvo = self.tmp / nucleo.P_ENTREGA_ESTADO
        self.assertTrue(alvo.exists())
        self.assertEqual(json.loads(alvo.read_text(encoding="utf-8"))["dimensoes"],
                         {})
        segundo = nucleo.plano_de_bootstrap(self.tmp, projeto="P", perfil="nano")
        self.assertEqual({i["acao"] for i in segundo["itens"]}, {"NO_CHANGE"})


# ── agnosticismo ─────────────────────────────────────────────────────────────
class TestAgnosticismo(unittest.TestCase):
    def test_derivacao_nao_nomeia_tecnologia(self):
        fonte = (PKG / "nucleo.py").read_text(encoding="utf-8").lower()
        inicio = fonte.index("# ── superfície de entrega")
        trecho = fonte[inicio:]
        proibidos = ("react", "vue", "angular", "next", "django", "rails",
                     "flask", "postgres", "mysql", "rest", "graphql", "grpc",
                     "html", "css", "javascript", "swagger", "openapi")
        # Casamento por token inteiro: "o resto é máquina" não é REST.
        import re
        vazados = sorted(x for x in proibidos
                         if re.search(rf"\b{re.escape(x)}\b", trecho))
        self.assertEqual(vazados, [])


if __name__ == "__main__":
    unittest.main(verbosity=1)
