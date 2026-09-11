#!/usr/bin/env python3
"""PJI — prontidão de release é propriedade do produto, não soma de componentes.

O defeito que esta suíte fecha: `casos_de_uso = []` produzia `gaps = 0` e
`estado = OK`. A conjunção sobre conjunto vazio é verdadeira, logo a ausência de
prova era indistinguível da prova. Nenhum E2E teria sido cobrado — não havia
nada declarado a cobrar.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import pathlib
import unittest

RAIZ = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_loader(
    "n", importlib.machinery.SourceFileLoader("n", str(RAIZ / "tca/nucleo.py")))
n = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n)

CAPS = ("relational_database", "queue_or_broker", "identity", "audit",
        "frontend_runtime", "integration_transport")


def uc(identificador, **campos):
    base = {"id": identificador, "source_ref": "REF", "atores": [], "canais": [],
            "muta_estado": False, "persiste": False, "protegido": False}
    return {**base, **campos}


def t(de, ator, ato, canal, alvo_uc, para, **extra):
    return {"de": de, "ator": ator, "ato": ato, "canal": canal, "uc": alvo_uc,
            "para": para, **extra}


def arq(*casos, release=None, jornadas=(), fixtures=()):
    return {"schema": "tca/architecture-input/1", "projeto": "SINTETICA",
            "perfil": "standard",
            "capabilities": [{"capability": c, "source_ref": "REF"} for c in CAPS],
            "bindings": [], "constraints": [], "requisitos": [],
            "casos_de_uso": list(casos),
            **({"release_target": release} if release else {}),
            "jornadas": list(jornadas), "fixtures": list(fixtures)}


def tudo_verificado(entrada):
    """Estado em que cada dimensão exigida está VERIFIED — o pior caso do defeito."""
    estado = {}
    for s in n.derivar_superficies(entrada):
        for nome, d in s["dimensoes"].items():
            if d["necessidade"] == "REQUIRED":
                estado[f"{s['uc']}:{nome}"] = "VERIFIED"
    return estado


def alcance_provado(release_id, **excecoes):
    return {f"{release_id}:{p}": excecoes.get(p, "VERIFIED")
            for p in n.PROVAS_DE_ALCANCE}


RT = {"id": "RT-1", "atores": ["humano_interno"],
      "entry_point": {"canal": "web", "ref": "REF"}, "jornadas": ["J1"],
      "fronteiras_externas": []}

UC_HUMANO = uc("UC-A", atores=["humano_interno"], canais=["web"],
               muta_estado=True, persiste=True, protegido=True)
UC_WORKER = uc("UC-B", atores=["processo_interno"], canais=["fila"],
               muta_estado=True, persiste=True)
J_OK = {"id": "J1", "entrada": "INICIO", "terminal": "FIM", "transicoes": [
    t("INICIO", "humano_interno", "abrir", "web", "UC-A", "MEIO"),
    t("MEIO", "processo_interno", "processar", "fila", "UC-B", "FIM")]}


def release_pronto():
    e = arq(UC_HUMANO, UC_WORKER, release=RT, jornadas=[J_OK])
    estado = {**tudo_verificado(e), **alcance_provado("RT-1")}
    return e, estado


# ── vacuidade ────────────────────────────────────────────────────────────────
class Vacuidade(unittest.TestCase):
    def test_v0_sem_caso_de_uso_e_sem_release_nao_e_pronto(self):
        """O defeito original: conjunção sobre conjunto vazio aprovava."""
        r = n.avaliar_release(arq())
        self.assertEqual(r["estado"], "NOT_DECLARED")
        self.assertNotEqual(r["estado"], "HOMOLOGATION_READY")

    def test_v0_nao_vira_falha_do_produto(self):
        """Ausência de evidência não é FAIL, e também não é READY."""
        r = n.avaliar_release(arq())
        self.assertNotIn(r["estado"], ("NOT_INTEGRATED", "HOMOLOGATION_READY"))
        self.assertIn(r["estado"], n.ESTADOS_DE_RELEASE)

    def test_v1_release_com_jornadas_vazias_nao_e_pronto(self):
        vazio = {**RT, "jornadas": []}
        r = n.avaliar_release(arq(UC_HUMANO, release=vazio))
        self.assertEqual(r["estado"], "UNPROVEN")

    def test_v2_jornada_sem_caminho_ate_o_terminal_nao_e_pronta(self):
        j = {"id": "J1", "entrada": "INICIO", "terminal": "INALCANCAVEL",
             "transicoes": [t("INICIO", "humano_interno", "abrir", "web",
                              "UC-A", "MEIO")]}
        e = arq(UC_HUMANO, release=RT, jornadas=[j])
        r = n.avaliar_release(e, estado={**tudo_verificado(e),
                                         **alcance_provado("RT-1")})
        self.assertNotEqual(r["estado"], "HOMOLOGATION_READY")
        self.assertTrue([g for g in r["gaps"]
                         if g.get("estado") == "BROKEN_NAVIGATION"])

    def test_v3_tudo_local_pronto_sem_jornada_nao_e_pronto(self):
        e = arq(UC_HUMANO, UC_WORKER)
        r = n.avaliar_release(e, estado=tudo_verificado(e))
        self.assertEqual(r["estado"], "NOT_DECLARED")


# ── negativos A–M ────────────────────────────────────────────────────────────
class Negativos(unittest.TestCase):
    def test_g_cem_por_cento_local_nao_prova_release(self):
        e, estado = release_pronto()
        superficies = n.derivar_superficies(e, estado=estado)
        self.assertTrue(all(s["estado"] == "DELIVERED" for s in superficies))
        sem_alcance = n.avaliar_release(e, estado=tudo_verificado(e))
        self.assertNotEqual(sem_alcance["estado"], "HOMOLOGATION_READY")

    def test_a_ato_humano_sem_superficie_bloqueia(self):
        e, estado = release_pronto()
        estado["UC-A:UI"] = "MISSING"
        r = n.avaliar_release(e, estado=estado)
        self.assertNotEqual(r["estado"], "HOMOLOGATION_READY")
        self.assertTrue([g for g in r["gaps"]
                         if g.get("estado") == "MISSING_SURFACE"])

    def test_b_navegacao_quebrada_bloqueia(self):
        j = {"id": "J1", "entrada": "INICIO", "terminal": "FIM", "transicoes": [
            t("INICIO", "humano_interno", "abrir", "web", "UC-A", "ORFAO"),
            t("MEIO", "processo_interno", "processar", "fila", "UC-B", "FIM")]}
        e = arq(UC_HUMANO, UC_WORKER, release=RT, jornadas=[j])
        r = n.avaliar_release(e, estado={**tudo_verificado(e),
                                         **alcance_provado("RT-1")})
        self.assertNotEqual(r["estado"], "HOMOLOGATION_READY")
        estados = {g.get("estado") for g in r["gaps"]}
        self.assertTrue({"BROKEN_NAVIGATION", "MISSING_STATE_TRANSITION"} & estados)

    def test_c_fixture_que_fabrica_resultado_bloqueia(self):
        e, estado = release_pronto()
        e["fixtures"] = [{"id": "F1", "estabelece": "MEIO"}]
        r = n.avaliar_release(e, estado=estado)
        self.assertNotEqual(r["estado"], "HOMOLOGATION_READY")
        self.assertTrue([g for g in r["gaps"]
                         if g.get("estado") == "REQUIRES_TECHNICAL_INTERVENTION"])

    def test_c_fixture_de_precondicao_institucional_nao_bloqueia(self):
        """Controle positivo do detector: fixture legítima não pode reprovar."""
        e, estado = release_pronto()
        e["fixtures"] = [{"id": "F1", "estabelece": "UNIDADE_CADASTRADA"}]
        self.assertEqual(n.avaliar_release(e, estado=estado)["estado"],
                         "HOMOLOGATION_READY")

    def test_d_fronteira_externa_declarada_nao_bloqueia(self):
        rt = {**RT, "fronteiras_externas": [
            {"ref": "F-EXT", "terminal_honesto": "MEIO", "source_ref": "REF"}]}
        uc_ext = uc("UC-X", atores=["sistema_externo"], canais=["api"],
                    persiste=True, protegido=True, boundary_externo=True)
        # O terminal é o último estado de responsabilidade própria; a entrega
        # externa continua depois dele.
        j = {"id": "J1", "entrada": "INICIO", "terminal": "MEIO", "transicoes": [
            t("INICIO", "humano_interno", "abrir", "web", "UC-A", "MEIO"),
            t("MEIO", "sistema_externo", "entregar", "api", "UC-X", "FIM",
              fronteira_externa="F-EXT")]}
        e = arq(UC_HUMANO, uc_ext, release=rt, jornadas=[j])
        r = n.avaliar_release(e, estado={**tudo_verificado(e),
                                         **alcance_provado("RT-1")})
        self.assertEqual(r["estado"], "HOMOLOGATION_READY")
        self.assertEqual([c["capacidade"] for c in r["capabilidades_externas"]],
                         ["PARTIAL"], "capacidade externa foi promovida junto")

    def test_d_fronteira_nao_declarada_bloqueia(self):
        """Controle positivo: sem declaração, a fronteira não isola nada."""
        uc_ext = uc("UC-X", atores=["sistema_externo"], canais=["api"],
                    persiste=True, protegido=True, boundary_externo=True)
        # Idêntico ao caso D salvo por uma coisa: `RT` não declara a fronteira.
        # O terminal é interno e alcançável, então só a legitimidade decide.
        j = {"id": "J1", "entrada": "INICIO", "terminal": "MEIO", "transicoes": [
            t("INICIO", "humano_interno", "abrir", "web", "UC-A", "MEIO"),
            t("MEIO", "sistema_externo", "entregar", "api", "UC-X", "FIM",
              fronteira_externa="F-EXT")]}
        e = arq(UC_HUMANO, uc_ext, release=RT, jornadas=[j])
        r = n.avaliar_release(e, estado={**tudo_verificado(e),
                                         **alcance_provado("RT-1")})
        self.assertNotEqual(r["estado"], "HOMOLOGATION_READY")
        self.assertFalse(r["capabilidades_externas"][0]["legitima"])

    def test_e_capability_fora_do_release_nao_bloqueia(self):
        e, estado = release_pronto()
        e["casos_de_uso"].append(uc("UC-FORA", atores=["humano_interno"],
                                    canais=["web"], persiste=True))
        r = n.avaliar_release(e, estado=estado)
        self.assertNotIn("UC-FORA", r["escopo"])
        self.assertEqual(r["estado"], "HOMOLOGATION_READY")

    def test_f_ato_humano_por_canal_inadequado_nao_completa_jornada(self):
        uc_api = uc("UC-C", atores=["humano_externo"], canais=["api"],
                    persiste=True, protegido=True)
        j = {"id": "J1", "entrada": "INICIO", "terminal": "FIM", "transicoes": [
            t("INICIO", "humano_externo", "aprovar", "web", "UC-C", "FIM")]}
        rt = {**RT, "atores": ["humano_externo"]}
        e = arq(uc_api, release=rt, jornadas=[j])
        estado = {**tudo_verificado(e), **alcance_provado("RT-1")}
        self.assertTrue(all(s["estado"] == "DELIVERED"
                            for s in n.derivar_superficies(e, estado=estado)))
        r = n.avaliar_release(e, estado=estado)
        self.assertNotEqual(r["estado"], "HOMOLOGATION_READY")
        self.assertTrue([g for g in r["gaps"]
                         if g.get("estado") == "MISSING_SURFACE"])

    def test_h_transicao_orfa_e_detectada(self):
        j = {"id": "J1", "entrada": "INICIO", "terminal": "FIM", "transicoes": [
            t("INICIO", "humano_interno", "abrir", "web", "UC-A", "FIM"),
            t("SOLTO", "processo_interno", "processar", "fila", "UC-B", "FIM")]}
        e = arq(UC_HUMANO, UC_WORKER, release=RT, jornadas=[j])
        r = n.avaliar_release(e, estado={**tudo_verificado(e),
                                         **alcance_provado("RT-1")})
        self.assertTrue([g for g in r["gaps"] if "órfã" in g.get("porque", "")])

    def test_fronteira_externa_nao_torna_terminal_alcancavel(self):
        """Terminal T2 que só a fronteira externa produz não é alcançável.

        Grafo interno alcança T1; a fronteira começa em T1; nada liga T1 a T2
        por responsabilidade própria. Sem esta trava, declarar a aresta externa
        bastava para o terminal aparecer alcançável.
        """
        rt = {**RT, "fronteiras_externas": [
            {"ref": "F-EXT", "terminal_honesto": "T1", "source_ref": "REF"}]}
        uc_ext = uc("UC-X", atores=["sistema_externo"], canais=["api"],
                    persiste=True, protegido=True, boundary_externo=True)
        j = {"id": "J1", "entrada": "INICIO", "terminal": "T2", "transicoes": [
            t("INICIO", "humano_interno", "abrir", "web", "UC-A", "T1"),
            t("T1", "sistema_externo", "entregar", "api", "UC-X", "T2",
              fronteira_externa="F-EXT")]}
        e = arq(UC_HUMANO, uc_ext, release=rt, jornadas=[j])
        estado = {**tudo_verificado(e), **alcance_provado("RT-1")}
        derivada = n.derivar_jornadas(e, estado=estado)[0]
        self.assertFalse(derivada["terminal_alcancavel"],
                         "aresta de fronteira externa contou como interna")
        r = n.avaliar_release(e, estado=estado)
        self.assertNotEqual(r["estado"], "HOMOLOGATION_READY")

    def test_terminal_interno_antes_da_fronteira_e_alcancavel(self):
        """Controle positivo: com T1 como terminal, a fronteira não atrapalha."""
        rt = {**RT, "fronteiras_externas": [
            {"ref": "F-EXT", "terminal_honesto": "T1", "source_ref": "REF"}]}
        uc_ext = uc("UC-X", atores=["sistema_externo"], canais=["api"],
                    persiste=True, protegido=True, boundary_externo=True)
        j = {"id": "J1", "entrada": "INICIO", "terminal": "T1", "transicoes": [
            t("INICIO", "humano_interno", "abrir", "web", "UC-A", "T1"),
            t("T1", "sistema_externo", "entregar", "api", "UC-X", "T2",
              fronteira_externa="F-EXT")]}
        e = arq(UC_HUMANO, uc_ext, release=rt, jornadas=[j])
        estado = {**tudo_verificado(e), **alcance_provado("RT-1")}
        self.assertTrue(n.derivar_jornadas(e, estado=estado)[0]["terminal_alcancavel"])
        self.assertEqual(n.avaliar_release(e, estado=estado)["estado"],
                         "HOMOLOGATION_READY")

    def test_i_terminal_inalcancavel_bloqueia_mesmo_com_transicoes_completas(self):
        """Isola a checagem de terminal: ciclo fechado, toda transição completa.

        Sem este caso, a trava de terminal inalcançável era redundante — outra
        checagem sempre pegava primeiro, e removê-la não reprovava nada.
        """
        j = {"id": "J1", "entrada": "INICIO", "terminal": "FIM", "transicoes": [
            t("INICIO", "humano_interno", "abrir", "web", "UC-A", "VOLTA"),
            t("VOLTA", "processo_interno", "reabrir", "fila", "UC-B", "INICIO")]}
        e = arq(UC_HUMANO, UC_WORKER, release=RT, jornadas=[j])
        estado = {**tudo_verificado(e), **alcance_provado("RT-1")}
        derivada = n.derivar_jornadas(e, estado=estado)[0]
        self.assertTrue(all(x["estado"] == "COMPLETE"
                            for x in derivada["transicoes"]))
        self.assertEqual(derivada["orfas"], [])
        r = n.avaliar_release(e, estado=estado)
        self.assertNotEqual(r["estado"], "HOMOLOGATION_READY")
        self.assertTrue([g for g in r["gaps"]
                         if "não é alcançável" in g.get("porque", "")])

    def test_canal_de_maquina_cobra_a_dimensao_do_canal(self):
        """Isola o mapa canal→dimensão: `api` consome API, não UI."""
        uc_api = uc("UC-M", atores=["sistema_externo"], canais=["api"],
                    persiste=True, protegido=True)
        j = {"id": "J1", "entrada": "INICIO", "terminal": "FIM", "transicoes": [
            t("INICIO", "humano_interno", "abrir", "web", "UC-A", "MEIO"),
            t("MEIO", "sistema_externo", "entregar", "api", "UC-M", "FIM")]}
        e = arq(UC_HUMANO, uc_api, release=RT, jornadas=[j])
        estado = {**tudo_verificado(e), **alcance_provado("RT-1")}
        self.assertEqual(n.avaliar_release(e, estado=estado)["estado"],
                         "HOMOLOGATION_READY")
        estado["UC-M:API"] = "MISSING"
        r = n.avaliar_release(e, estado=estado)
        self.assertNotEqual(r["estado"], "HOMOLOGATION_READY")
        self.assertTrue([g for g in r["gaps"]
                         if g.get("estado") == "MISSING_BACKEND_CONNECTION"],
                        "canal de máquina deixou de cobrar a dimensão do canal")

    def test_i_terminal_sem_caminho_desde_a_entrada(self):
        j = {"id": "J1", "entrada": "OUTRO", "terminal": "FIM", "transicoes": [
            t("INICIO", "humano_interno", "abrir", "web", "UC-A", "FIM")]}
        e = arq(UC_HUMANO, release=RT, jornadas=[j])
        derivadas = n.derivar_jornadas(e, estado=tudo_verificado(e))
        self.assertFalse(derivadas[0]["terminal_alcancavel"])

    def test_l_release_target_ausente_nao_e_ready(self):
        e = arq(UC_HUMANO, jornadas=[J_OK])
        self.assertEqual(n.avaliar_release(e, estado=tudo_verificado(e))["estado"],
                         "NOT_DECLARED")

    def test_m_ato_humano_sem_uc_responsavel(self):
        j = {"id": "J1", "entrada": "INICIO", "terminal": "FIM", "transicoes": [
            t("INICIO", "humano_interno", "abrir", "web", "UC-INEXISTENTE", "FIM")]}
        e = arq(UC_HUMANO, release=RT, jornadas=[j])
        r = n.avaliar_release(e, estado={**tudo_verificado(e),
                                         **alcance_provado("RT-1")})
        self.assertTrue([g for g in r["gaps"]
                         if g.get("estado") == "MISSING_ACTION"])


# ── positivos ────────────────────────────────────────────────────────────────
class Positivos(unittest.TestCase):
    def test_g1_jornada_completa_com_alcance_provado_e_pronta(self):
        """Controle positivo geral: sem ele, um gate que reprova tudo passaria."""
        e, estado = release_pronto()
        r = n.avaliar_release(e, estado=estado)
        self.assertEqual(r["estado"], "HOMOLOGATION_READY", r["gaps"])

    def test_alcance_nao_provado_para_antes_de_homologacao(self):
        e, estado = release_pronto()
        for prova, esperado in (("ambiente", "INTEGRATED"),
                                ("entry_point", "DEPLOYABLE"),
                                ("autenticacao", "DEPLOYABLE")):
            parcial = {**estado, **alcance_provado("RT-1", **{prova: "MISSING"})}
            self.assertEqual(n.avaliar_release(e, estado=parcial)["estado"],
                             esperado, prova)

    def test_g5_release_sem_ator_humano_nao_exige_jornada(self):
        rt = {"id": "RT-2", "atores": ["sistema_externo"],
              "entry_point": {"canal": "api", "ref": "REF"}, "jornadas": [],
              "fronteiras_externas": []}
        e = arq(UC_WORKER, release=rt)
        r = n.avaliar_release(e, estado={**tudo_verificado(e),
                                         **alcance_provado("RT-2")})
        self.assertIsNone(r["camadas"]["jornada"])
        self.assertEqual(r["estado"], "HOMOLOGATION_READY")

    def test_escopo_e_derivado_do_fecho_das_jornadas(self):
        e, _ = release_pronto()
        self.assertEqual(n.fecho_do_release(e), ["UC-A", "UC-B"])

    def test_homologation_ready_nao_e_homologated(self):
        e, estado = release_pronto()
        self.assertEqual(n.avaliar_release(e, estado=estado)["estado"],
                         "HOMOLOGATION_READY")
        self.assertIn("HOMOLOGATED", n.ESTADOS_DE_RELEASE)


class SuperficieConsumida(unittest.TestCase):
    """A PJI consome a superfície assinada em 2.18.0; não cria um segundo motor."""

    def _ui(self, caso):
        e = arq(caso)
        return n.derivar_superficies(e)[0]["dimensoes"]["UI"]["necessidade"]

    def test_humano_web_continua_exigindo_ui(self):
        self.assertEqual(self._ui(UC_HUMANO), "REQUIRED")

    def test_humano_api_nao_ganha_ui_artificial(self):
        self.assertEqual(self._ui(uc("UC-V", atores=["humano_externo"],
                                     canais=["api"])), "NOT_REQUIRED")

    def test_worker_job_e_m2m_nao_ganham_ui(self):
        for caso in (uc("UC-W", atores=["processo_interno"], canais=["fila"]),
                     uc("UC-J", atores=["agendador"], canais=["lote"]),
                     uc("UC-M", atores=["sistema_externo"], canais=["api"])):
            self.assertEqual(self._ui(caso), "NOT_REQUIRED", caso["id"])

    def test_jornada_nao_altera_necessidade_de_dimensao(self):
        """Trava do desenho: com e sem jornada, a superfície é a mesma."""
        sem = arq(UC_HUMANO, UC_WORKER)
        com = arq(UC_HUMANO, UC_WORKER, release=RT, jornadas=[J_OK])
        self.assertEqual(n.assinatura_de_superficie(sem),
                         n.assinatura_de_superficie(com))


class Regressao(unittest.TestCase):
    def test_delta_sem_mudanca_nao_afeta_jornada(self):
        e, _ = release_pronto()
        d = n.delta_de_jornadas(e, e)
        self.assertTrue(d["vazio"])
        self.assertEqual(d["AFETADAS"], [])

    def test_delta_que_toca_uc_da_jornada_marca_a_jornada(self):
        """Proteger a UC do worker acrescenta AUTHN/AUTHZ — mudança real."""
        e, _ = release_pronto()
        alterada = json.loads(json.dumps(e))
        alterada["casos_de_uso"][1]["protegido"] = True
        self.assertIn("UC-B", n.delta_de_superficies(e, alterada)["CHANGED"])
        self.assertIn("J1", n.delta_de_jornadas(e, alterada)["AFETADAS"])

    def test_delta_que_nao_toca_a_jornada_nao_a_marca(self):
        e, _ = release_pronto()
        alterada = json.loads(json.dumps(e))
        alterada["casos_de_uso"].append(uc("UC-FORA", atores=["agendador"],
                                           canais=["lote"]))
        self.assertEqual(n.delta_de_jornadas(e, alterada)["AFETADAS"], [])


class Validacao(unittest.TestCase):
    def test_jornada_sem_terminal_e_erro(self):
        with self.assertRaises(n.JornadaInconsistente):
            n.derivar_jornadas(arq(UC_HUMANO, release=RT, jornadas=[
                {"id": "J1", "entrada": "INICIO", "transicoes": []}]))

    def test_release_que_referencia_jornada_inexistente_e_erro(self):
        with self.assertRaises(n.JornadaInconsistente):
            n.avaliar_release(arq(UC_HUMANO, release=RT))


if __name__ == "__main__":
    unittest.main(verbosity=1)
