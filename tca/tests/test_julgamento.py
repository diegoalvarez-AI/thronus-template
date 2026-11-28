#!/usr/bin/env python3
"""Bloqueante de julgamento exige signatário nomeado.

Havia um buraco na regra de não compensação: bloqueante que nenhuma
verificação consegue colher **nunca aparece como achado**, e portão que nunca
recebe o achado fecha como se a condição estivesse satisfeita. Era bloqueante
no papel e nada na prática.

A simetria com a pendência residual é exata. Residual exige responsável
nomeado; julgamento exige signatário nomeado. O que muda é o que se atesta: o
responsável assume uma pendência que existe, o signatário atesta que avaliou e
não encontrou.

Cada propriedade aqui tem controle negativo. Verificação que sobrevive à
remoção do que ela verifica é a SEV-040.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import pathlib
import unittest

RAIZ = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_loader(
    "tcacli", importlib.machinery.SourceFileLoader("tcacli", str(RAIZ / "tca/bin/tca")))
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)

SEVERIDADES = json.loads(
    (RAIZ / "tca/severidades.json").read_text(encoding="utf-8"))
METODOLOGIA = (RAIZ / "tca/METODOLOGIA.md").read_text(encoding="utf-8")

DETECCOES = {"automatica", "automatica_pendente", "julgamento"}
DE_JULGAMENTO = {"SEV-021", "SEV-022", "SEV-031"}


def registro():
    reg = SEVERIDADES["registro"]
    itens = reg if isinstance(reg, list) else list(reg.values())
    return {x["id"]: x for x in itens}


class ClassificacaoDaDeteccao(unittest.TestCase):

    def test_todo_bloqueante_declara_como_e_detectado(self):
        """Sem a classificação, não há como distinguir dívida de impossível."""
        sem = [i for i, s in registro().items()
               if s.get("severidade") == "bloqueante"
               and s.get("deteccao") not in DETECCOES]
        self.assertEqual(sem, [], f"bloqueantes sem classificação: {sem}")

    def test_automatica_tem_detector_e_pendente_nao(self):
        for ident, s in registro().items():
            if s.get("deteccao") == "automatica":
                self.assertTrue(
                    (s.get("detectado_por") or "").strip(),
                    f"{ident} diz detecção automática e não tem detector")
            elif s.get("deteccao") == "automatica_pendente":
                self.assertFalse(
                    (s.get("detectado_por") or "").strip(),
                    f"{ident} tem detector e segue marcada como pendente")

    def test_julgamento_declara_por_que_nao_tem_detector(self):
        for ident in DE_JULGAMENTO:
            s = registro()[ident]
            self.assertEqual(s.get("deteccao"), "julgamento", ident)
            self.assertTrue(s.get("_por_que_sem_detector", "").strip(), ident)

    def test_controle_negativo_classificacao_invalida_e_pega(self):
        amostra = {"SEV-XXX": {"severidade": "bloqueante",
                               "deteccao": "mais_ou_menos"}}
        sem = [i for i, s in amostra.items()
               if s.get("severidade") == "bloqueante"
               and s.get("deteccao") not in DETECCOES]
        self.assertEqual(sem, ["SEV-XXX"],
                         "a varredura aceitaria uma classificação inventada")


class ExigenciaDeSignatario(unittest.TestCase):

    def test_as_tres_exigem_signatario(self):
        for ident in DE_JULGAMENTO:
            self.assertTrue(registro()[ident].get("exige_signatario"), ident)

    def test_o_portao_sabe_quais_exigem(self):
        self.assertEqual(cli._julgamento_pendente(registro()),
                         sorted(DE_JULGAMENTO))

    def test_nenhuma_automatica_exige_signatario(self):
        """Exigir assinatura do que a máquina colhe transformaria a regra em
        carimbo em todo portão, e carimbo em todo portão não é autorização."""
        indevidas = [i for i, s in registro().items()
                     if s.get("exige_signatario")
                     and s.get("deteccao") != "julgamento"]
        self.assertEqual(indevidas, [], f"exigem assinatura sem ser de "
                                        f"julgamento: {indevidas}")

    def test_controle_negativo_registro_sem_julgamento_nao_exige_nada(self):
        """Se a função devolvesse lista não vazia para qualquer registro, ela
        não discrimina — e o portão passaria a cobrar assinatura por acidente."""
        limpo = {i: {k: v for k, v in s.items() if k != "exige_signatario"}
                 for i, s in registro().items()}
        self.assertEqual(cli._julgamento_pendente(limpo), [])

    def test_controle_negativo_uma_so_basta_para_cobrar(self):
        amostra = {"SEV-AAA": {"exige_signatario": True}}
        self.assertEqual(cli._julgamento_pendente(amostra), ["SEV-AAA"])


class EscopoDaExigencia(unittest.TestCase):
    """A exigência vale ao fechar portão nomeado, não em toda invocação.

    A primeira versão desta regra cobrava assinatura sempre, inclusive numa
    checagem de rotina. Portão que atrapalha o uso comum é o portão que
    ninguém respeita — o próprio canon diz isso sobre limiar único.
    """

    def setUp(self):
        cli.ACHADOS.clear()

    def test_avaliacao_sem_portao_nomeado_nao_cobra_assinatura(self):
        self.assertEqual(
            cli.main(["gate", "--classe", "fix", "--achados", "SEV-014"]), 0,
            "checagem de rotina passou a exigir assinatura")

    def test_fechar_portao_nomeado_sem_assinatura_bloqueia(self):
        self.assertEqual(
            cli.main(["gate", "--portao", "governance"]), 1,
            "portao nomeado fechou sem ninguem assinar")

    def test_o_achado_emitido_e_o_sev032(self):
        cli.main(["gate", "--portao", "governance"])
        self.assertIn("SEV-032", cli.ACHADOS)

    def test_controle_negativo_portao_nomeado_e_a_condicao(self):
        """Se bloqueasse nos dois casos, o escopo nao existiria."""
        cli.ACHADOS.clear()
        sem_portao = cli.main(["gate", "--classe", "fix", "--achados", "SEV-014"])
        cli.ACHADOS.clear()
        com_portao = cli.main(["gate", "--portao", "governance"])
        self.assertNotEqual(sem_portao, com_portao,
                            "nomear o portao nao muda nada: a regra nao tem escopo")


class RegraEscritaNoCanon(unittest.TestCase):
    """Regra que vive só no código é regra que ninguém pode contestar."""

    def test_a_metodologia_declara_a_quarta_propriedade(self):
        self.assertTrue("depende de julgamento humano" in METODOLOGIA)
        self.assertTrue("exige signatário nomeado" in METODOLOGIA)

    def test_a_metodologia_declara_a_simetria_com_o_residual(self):
        self.assertTrue("responsável" in METODOLOGIA)
        trecho = METODOLOGIA[METODOLOGIA.index("Bloqueante de julgamento"):][:2600]
        self.assertIn("signatário", trecho)
        self.assertIn("SEV-021", trecho)
        self.assertIn("SEV-040", trecho)

    def test_a_metodologia_declara_as_tres_classificacoes(self):
        trecho = METODOLOGIA[METODOLOGIA.index("Bloqueante de julgamento"):][:3200]
        for valor in sorted(DETECCOES):
            self.assertIn(valor, trecho, f"{valor} não é documentado")

    def test_o_registro_explica_a_regra(self):
        self.assertIn("julgamento",
                      SEVERIDADES["_severidades"]["bloqueante"])
        self.assertTrue(SEVERIDADES.get("_regra_do_julgamento", "").strip())

    def test_sev032_continua_sendo_o_achado_reaproveitado(self):
        """A regra não criou severidade nova: reusou a que já dizia isso."""
        sev = registro()["SEV-032"]
        self.assertEqual(sev["severidade"], "bloqueante")
        self.assertIn("signatário", sev["violacao"].lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
