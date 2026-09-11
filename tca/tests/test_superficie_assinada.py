#!/usr/bin/env python3
"""MS-PJI-0 — o subsistema de entrega entra na identidade semântica.

Até `2.17.2` a assinatura cobria só `derivar_obrigacoes`. Retirar `UI` de ator
humano — quebra real para qualquer projeto derivado — movia o hash do canon e
era classificada `NEUTRA`: o portão via que algo mudou e media o efeito errado.

Aqui a trava é sobre comportamento observável, não sobre texto. Refatoração que
não muda resultado derivado continua `NEUTRA`; mudança de regra não.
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

EPSILON = json.loads(
    (RAIZ / "tca/tests/arquiteturas/epsilon.json").read_text(encoding="utf-8"))


def _uc(identificador, **campos):
    base = {"id": identificador, "source_ref": "REF", "atores": [], "canais": [],
            "muta_estado": False, "persiste": False, "protegido": False}
    return {**base, **campos}


def _arquitetura(*casos, capabilities=("relational_database",)):
    return {"schema": "tca/architecture-input/1", "projeto": "SINTETICA",
            "perfil": "standard",
            "capabilities": [{"capability": c, "source_ref": "REF"}
                             for c in capabilities],
            "bindings": [], "constraints": [], "requisitos": [],
            "casos_de_uso": list(casos)}


class SuperficieEntraNaAssinatura(unittest.TestCase):
    def test_assinatura_carrega_o_eixo_de_superficie(self):
        a = n.assinatura_de_obrigacoes(EPSILON)
        self.assertIn("superficies", a)
        self.assertTrue(a["superficies"], "cenário com casos de uso sem superfície")

    def test_arquitetura_sem_casos_de_uso_nao_inventa_superficie(self):
        vazia = _arquitetura()
        self.assertEqual(n.assinatura_de_superficie(vazia), [])

    def test_superficie_nomeia_uc_dimensao_e_gate(self):
        itens = n.assinatura_de_superficie(EPSILON)
        self.assertIn("UC-H01:UI@HOMOLOGATION_READY", itens)

    def test_digest_cobre_os_dois_eixos(self):
        """Digest que ignora um eixo deixa o eixo fora da identidade."""
        so_obrigacoes = n._digest([sorted(
            (o["id"], o["lifecycle"]) for o in n.derivar_obrigacoes(
                EPSILON, catalogo=n.catalogo(), politicas=n.politicas(),
                perfil_cfg=n.perfil(EPSILON["perfil"])))])
        self.assertNotEqual(n.assinatura_de_obrigacoes(EPSILON)["digest"],
                            so_obrigacoes)


class RegraDeSuperficiePorAtorECanal(unittest.TestCase):
    """Prova que a regra não força tela onde não cabe."""

    def _dimensoes(self, caso, capabilities=("relational_database",)):
        arq = _arquitetura(caso, capabilities=capabilities)
        return n.derivar_superficies(arq)[0]["dimensoes"]

    def test_humano_em_canal_interativo_exige_tela(self):
        d = self._dimensoes(_uc("UC-1", atores=["humano_interno"], canais=["web"]))
        self.assertEqual(d["UI"]["necessidade"], "REQUIRED")

    def test_worker_nao_ganha_tela(self):
        d = self._dimensoes(_uc("UC-2", atores=["processo_interno"],
                                canais=["fila", "interno"]))
        self.assertEqual(d["UI"]["necessidade"], "NOT_REQUIRED")
        self.assertEqual(d["UAT"]["necessidade"], "NOT_REQUIRED")

    def test_job_agendado_nao_ganha_tela(self):
        d = self._dimensoes(_uc("UC-3", atores=["agendador"], canais=["lote"]))
        self.assertEqual(d["UI"]["necessidade"], "NOT_REQUIRED")

    def test_integracao_m2m_nao_exige_interface_humana(self):
        d = self._dimensoes(_uc("UC-4", atores=["sistema_externo"], canais=["api"]))
        self.assertEqual(d["UI"]["necessidade"], "NOT_REQUIRED")
        self.assertEqual(d["UAT"]["necessidade"], "NOT_REQUIRED")
        self.assertEqual(d["API"]["necessidade"], "REQUIRED")

    def test_humano_em_canal_nao_interativo_e_o_caso_discriminante(self):
        """Ator humano sem canal interativo: hoje não exige tela, e exige aceite."""
        d = self._dimensoes(_uc("UC-5", atores=["humano_externo"], canais=["api"]))
        self.assertEqual(d["UI"]["necessidade"], "NOT_REQUIRED")
        self.assertEqual(d["UAT"]["necessidade"], "REQUIRED")


class EfeitoDeMudancaDeSuperficie(unittest.TestCase):
    """Controles positivos: o classificador tem de acusar diferença conhecida."""

    def test_remover_dimensao_exigida_e_quebra(self):
        antes = {"e": {"obrigacoes": [], "superficies": ["UC-1:UI@HOMOLOGATION_READY"]}}
        depois = {"e": {"obrigacoes": [], "superficies": []}}
        r = n.classificar_compatibilidade(antes, depois)
        self.assertEqual(r["efeito"], "QUEBRA")
        self.assertEqual(r["detalhe"]["e"]["por_eixo"]["superficies"]["removidas"],
                         ["UC-1:UI@HOMOLOGATION_READY"])

    def test_exigir_dimensao_nova_e_aditiva(self):
        antes = {"e": {"obrigacoes": [], "superficies": []}}
        depois = {"e": {"obrigacoes": [], "superficies": ["UC-1:UI@HOMOLOGATION_READY"]}}
        self.assertEqual(n.classificar_compatibilidade(antes, depois)["efeito"],
                         "ADITIVA")

    def test_mudar_o_gate_da_dimensao_e_quebra(self):
        antes = {"e": {"obrigacoes": [], "superficies": ["UC-1:UI@HOMOLOGATION_READY"]}}
        depois = {"e": {"obrigacoes": [], "superficies": ["UC-1:UI@PRODUCTION_READY"]}}
        self.assertEqual(n.classificar_compatibilidade(antes, depois)["efeito"],
                         "QUEBRA")

    def test_sem_mudanca_observavel_permanece_neutra(self):
        """Identidade semântica, não textual: refatoração não pode virar quebra."""
        a = n.assinaturas_de_referencia()
        self.assertEqual(n.classificar_compatibilidade(a, a)["efeito"], "NEUTRA")

    def test_detector_separa_os_eixos(self):
        antes = {"e": {"obrigacoes": ["x@A"], "superficies": ["UC-1:UI@B"]}}
        depois = {"e": {"obrigacoes": [], "superficies": ["UC-1:UI@B", "UC-2:API@B"]}}
        eixos = n.classificar_compatibilidade(antes, depois)["detalhe"]["e"]["por_eixo"]
        self.assertEqual(eixos["obrigacoes"]["removidas"], ["x@A"])
        self.assertEqual(eixos["superficies"]["adicionadas"], ["UC-2:API@B"])


class CoberturaSemanticaDeSuperficie(unittest.TestCase):
    def test_todo_cenario_canonico_e_alcancavel(self):
        c = n.cobertura_de_superficie()
        self.assertEqual(c["dimensoes_sem_cenario"], [])
        self.assertEqual(c["atores_sem_cenario"], [])
        self.assertEqual(c["canais_sem_cenario"], [])

    def test_detecta_dimensao_sem_cenario(self):
        """Controle positivo: só um worker exercita poucas dimensões."""
        so_worker = {"x": _arquitetura(
            _uc("UC-W", atores=["processo_interno"], canais=["fila"]))}
        c = n.cobertura_de_superficie(arquiteturas=so_worker)
        self.assertIn("UI", c["dimensoes_sem_cenario"])
        self.assertIn("UAT", c["dimensoes_sem_cenario"])

    def test_detecta_ator_sem_cenario(self):
        so_worker = {"x": _arquitetura(
            _uc("UC-W", atores=["processo_interno"], canais=["fila"]))}
        c = n.cobertura_de_superficie(arquiteturas=so_worker)
        self.assertIn("humano_interno", c["atores_sem_cenario"])

    def test_detecta_canal_sem_cenario(self):
        so_worker = {"x": _arquitetura(
            _uc("UC-W", atores=["processo_interno"], canais=["fila"]))}
        c = n.cobertura_de_superficie(arquiteturas=so_worker)
        self.assertIn("web", c["canais_sem_cenario"])


class Determinismo(unittest.TestCase):
    def test_assinatura_de_superficie_e_estavel(self):
        self.assertEqual(n.assinatura_de_superficie(EPSILON),
                         n.assinatura_de_superficie(EPSILON))

    def test_assinatura_independe_da_ordem_dos_casos_de_uso(self):
        embaralhada = dict(EPSILON)
        embaralhada["casos_de_uso"] = list(reversed(EPSILON["casos_de_uso"]))
        self.assertEqual(n.assinatura_de_superficie(EPSILON),
                         n.assinatura_de_superficie(embaralhada))

    def test_geracao_repetida_produz_a_mesma_identidade(self):
        self.assertEqual(n.assinaturas_de_referencia(),
                         n.assinaturas_de_referencia())

    def test_assinatura_nao_carrega_dado_volatil(self):
        """Estado de execução é volátil; necessidade e gate não."""
        itens = n.assinatura_de_superficie(EPSILON)
        for volatil in ("VERIFIED", "MISSING", "DECLARED", "NOT_REQUIRED"):
            self.assertFalse([i for i in itens if volatil in i],
                             f"{volatil} entrou na assinatura")


class Deriva(unittest.TestCase):
    def test_lock_antigo_sem_superficie_reporta_o_eixo_novo(self):
        lock = {"tca": {"versao": "2.17.2", "canon_sha256": "x",
                        "assinaturas": {"e": {"obrigacoes": [], "digest": "d"}}}}
        agora = {"e": {"obrigacoes": [], "superficies": ["UC-1:UI@HOMOLOGATION_READY"]}}
        r = n.deriva_de_canon(lock, canon_digest="y", versao="2.18.0",
                              assinaturas=agora)
        self.assertEqual(r["estado"], "ADITIVA")
        self.assertIn("UC-1:UI@HOMOLOGATION_READY",
                      r["mudanca"]["detalhe"]["e"]["adicionadas"])

    def test_lock_legado_sem_assinatura_continua_indeterminado(self):
        r = n.deriva_de_canon({"tca": {"versao": "2.16.1", "canon_sha256": "x"}},
                              canon_digest="y", versao="2.18.0")
        self.assertEqual(r["estado"], "INDETERMINADO")


if __name__ == "__main__":
    unittest.main(verbosity=1)
