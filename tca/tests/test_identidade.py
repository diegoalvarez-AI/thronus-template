#!/usr/bin/env python3
"""Identidade do canon — versão é rótulo, canon é conteúdo.

Antes desta trava, `2.16.1` nomeava dois catálogos diferentes: o do template e
o que o projeto derivado tinha instalado. Quem declarasse conformidade com
"TCA 2.16.1" fazia afirmação infalsificável.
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


def assinatura(*obrigacoes):
    return {"obrigacoes": list(obrigacoes), "digest": "x"}


class Compatibilidade(unittest.TestCase):
    def test_sem_mudanca_e_neutra(self):
        a = {"alpha": assinatura("x.y@DEVELOPMENT_READY")}
        r = n.classificar_compatibilidade(a, a)
        self.assertEqual(r["efeito"], "NEUTRA")
        self.assertEqual(r["bump_minimo"], "patch")
        self.assertEqual(r["detalhe"], {})

    def test_obrigacao_nova_e_aditiva(self):
        a = {"alpha": assinatura("x.y@DEVELOPMENT_READY")}
        b = {"alpha": assinatura("x.y@DEVELOPMENT_READY", "x.z@PRE_DEPLOY_READY")}
        r = n.classificar_compatibilidade(a, b)
        self.assertEqual(r["efeito"], "ADITIVA")
        self.assertEqual(r["bump_minimo"], "minor")
        self.assertEqual(r["detalhe"]["alpha"]["adicionadas"],
                         ["x.z@PRE_DEPLOY_READY"])

    def test_obrigacao_removida_quebra(self):
        a = {"alpha": assinatura("x.y@DEVELOPMENT_READY", "x.z@PRE_DEPLOY_READY")}
        b = {"alpha": assinatura("x.y@DEVELOPMENT_READY")}
        r = n.classificar_compatibilidade(a, b)
        self.assertEqual(r["efeito"], "QUEBRA")
        self.assertEqual(r["detalhe"]["alpha"]["removidas"], ["x.z@PRE_DEPLOY_READY"])

    def test_mudar_o_gate_da_obrigacao_quebra(self):
        """Adiar obrigação muda o contrato tanto quanto removê-la."""
        a = {"alpha": assinatura("x.y@DEVELOPMENT_READY")}
        b = {"alpha": assinatura("x.y@PRODUCTION_READY")}
        self.assertEqual(n.classificar_compatibilidade(a, b)["efeito"], "QUEBRA")

    def test_arquitetura_nova_nao_quebra_as_antigas(self):
        a = {"alpha": assinatura("x.y@DEVELOPMENT_READY")}
        b = {"alpha": assinatura("x.y@DEVELOPMENT_READY"),
             "delta": assinatura("w.k@DEVELOPMENT_READY")}
        self.assertEqual(n.classificar_compatibilidade(a, b)["efeito"], "ADITIVA")


class Bump(unittest.TestCase):
    def test_patch_basta_para_neutra(self):
        self.assertTrue(n.bump_suficiente("2.17.0", "2.17.1", "patch"))

    def test_patch_nao_basta_para_aditiva(self):
        self.assertFalse(n.bump_suficiente("2.17.0", "2.17.1", "minor"))

    def test_minor_basta_para_aditiva(self):
        self.assertTrue(n.bump_suficiente("2.17.0", "2.18.0", "minor"))

    def test_versao_parada_nunca_basta(self):
        for minimo in ("patch", "minor", "major"):
            self.assertFalse(n.bump_suficiente("2.17.0", "2.17.0", minimo))

    def test_versao_regredida_nunca_basta(self):
        self.assertFalse(n.bump_suficiente("2.17.0", "2.16.9", "patch"))

    def test_versao_nao_semantica_e_erro(self):
        with self.assertRaises(n.IdentidadeInconsistente):
            n.bump_suficiente("2.17", "2.18", "patch")


class Verificacao(unittest.TestCase):
    def setUp(self):
        self.assinaturas = {"alpha": assinatura("x.y@DEVELOPMENT_READY")}
        self.atestado = {"versao": "2.17.0", "canon_sha256": "abc",
                         "compatibilidade": "ADITIVA",
                         "assinaturas": self.assinaturas}

    def test_canon_igual_e_obrigacoes_iguais_passa(self):
        r = n.verificar_identidade(canon_digest="abc", versao="2.17.0",
                                   atestado=self.atestado,
                                   assinaturas=self.assinaturas)
        self.assertEqual(r["estado"], "OK")
        self.assertEqual(r["falhas"], [])

    def test_canon_mudou_sem_atestado_reprova(self):
        r = n.verificar_identidade(canon_digest="OUTRO", versao="2.17.0",
                                   atestado=self.atestado,
                                   assinaturas=self.assinaturas)
        self.assertEqual(r["estado"], "DIVERGENTE")
        self.assertIn("CANON_SEM_ATESTADO", r["falhas"])

    def test_obrigacao_nova_sem_atestado_reprova(self):
        agora = {"alpha": assinatura("x.y@DEVELOPMENT_READY", "x.z@PRE_DEPLOY_READY")}
        r = n.verificar_identidade(canon_digest="abc", versao="2.17.0",
                                   atestado=self.atestado, assinaturas=agora)
        self.assertIn("OBRIGACOES_MUDARAM_SEM_ATESTADO", r["falhas"])

    def test_versao_diferente_do_atestado_reprova(self):
        r = n.verificar_identidade(canon_digest="abc", versao="2.18.0",
                                   atestado=self.atestado,
                                   assinaturas=self.assinaturas)
        self.assertIn("VERSAO_DIVERGE_DO_ATESTADO", r["falhas"])

    def test_compatibilidade_nao_declarada_reprova(self):
        atestado = dict(self.atestado, compatibilidade=None)
        r = n.verificar_identidade(canon_digest="abc", versao="2.17.0",
                                   atestado=atestado, assinaturas=self.assinaturas)
        self.assertIn("COMPATIBILIDADE_NAO_DECLARADA", r["falhas"])


class Deriva(unittest.TestCase):
    def test_lock_sem_assinatura_e_indeterminado(self):
        """Degradar para INDETERMINADO, nunca para OK."""
        r = n.deriva_de_canon({"tca": {"versao": "2.16.1", "canon_sha256": "x"}},
                              canon_digest="y", versao="2.17.0")
        self.assertEqual(r["estado"], "INDETERMINADO")
        self.assertTrue(r["canon_mudou"])

    def test_lock_com_assinatura_nomeia_a_obrigacao_nova(self):
        lock = {"tca": {"versao": "2.16.1", "canon_sha256": "x",
                        "assinaturas": {"alpha": assinatura("x.y@DEVELOPMENT_READY")}}}
        agora = {"alpha": assinatura("x.y@DEVELOPMENT_READY", "x.z@PRE_DEPLOY_READY")}
        r = n.deriva_de_canon(lock, canon_digest="y", versao="2.17.0",
                              assinaturas=agora)
        self.assertEqual(r["estado"], "ADITIVA")
        self.assertEqual(r["mudanca"]["detalhe"]["alpha"]["adicionadas"],
                         ["x.z@PRE_DEPLOY_READY"])

    def test_canon_identico_nao_reporta_deriva(self):
        a = {"alpha": assinatura("x.y@DEVELOPMENT_READY")}
        lock = {"tca": {"versao": "2.17.0", "canon_sha256": "x", "assinaturas": a}}
        r = n.deriva_de_canon(lock, canon_digest="x", versao="2.17.0",
                              assinaturas=a)
        self.assertEqual(r["estado"], "OK")
        self.assertFalse(r["canon_mudou"])


class CatalogoAlcancavel(unittest.TestCase):
    """Detector precisa provar que detecta.

    A primeira versão destes testes só afirmava lista vazia — e sobreviveu à
    mutação que zera a lista, porque a mutação satisfazia a asserção. Cada
    propriedade aqui tem controle positivo: uma entrada sabidamente ruim sobre
    a qual o detector tem de acusar.
    """

    def test_nenhuma_obrigacao_declarada_e_inalcancavel(self):
        c = n.cobertura_do_catalogo()
        self.assertEqual(c["inalcancaveis"], [])
        self.assertEqual(c["obrigacoes_declaradas"], c["obrigacoes_derivaveis"])

    def test_detecta_obrigacao_inalcancavel(self):
        """Controle positivo: política presa a capability que não existe."""
        pol = dict(n.politicas())
        pol["politica_fantasma"] = {
            "descricao": "regra declarada e inalcancavel",
            "obrigacoes": {"fantasma.obrigacao_orfa": "DEVELOPMENT_READY"},
            "aplica_se": {"capability": "capability_que_nao_existe"},
        }
        c = n.cobertura_do_catalogo(politicas_=pol)
        self.assertIn("fantasma.obrigacao_orfa", c["inalcancaveis"])
        self.assertLess(c["obrigacoes_derivaveis"], c["obrigacoes_declaradas"])

    def test_toda_capability_tem_arquitetura_de_referencia(self):
        c = n.cobertura_do_catalogo()
        self.assertEqual(c["capabilities_sem_arquitetura_de_referencia"], [])

    def test_detecta_capability_sem_arquitetura_de_referencia(self):
        """Controle positivo: capability que nenhuma arquitetura exercita."""
        cat = dict(n.catalogo())
        cat["capability_nunca_exercida"] = {
            "descricao": "existe no catalogo e em nenhuma arquitetura",
            "obrigacoes": {"orfa.obrigacao": "DEVELOPMENT_READY"},
        }
        c = n.cobertura_do_catalogo(catalogo_=cat)
        self.assertIn("capability_nunca_exercida",
                      c["capabilities_sem_arquitetura_de_referencia"])


class AtestadoReal(unittest.TestCase):
    def test_identidade_do_repositorio_descreve_o_canon(self):
        atestado = n.identidade()
        self.assertEqual(atestado["versao"],
                         (RAIZ / "tca/VERSION").read_text(encoding="utf-8").strip())
        r = n.verificar_identidade(
            canon_digest=__import__("hashlib").sha256(
                (RAIZ / "tca/CANON.sha256").read_bytes()).hexdigest(),
            versao=atestado["versao"])
        self.assertEqual(r["estado"], "OK", r["falhas"])

    def test_identidade_fica_fora_do_canon(self):
        """Assinatura não é parte do documento que assina."""
        canon = (RAIZ / "tca/CANON.sha256").read_text(encoding="utf-8")
        self.assertNotIn("IDENTIDADE.json", canon)

    def test_assinatura_e_deterministica(self):
        a = n.assinaturas_de_referencia()
        b = n.assinaturas_de_referencia()
        self.assertEqual(a, b)

    def test_arquiteturas_distintas_tem_assinaturas_distintas(self):
        a = n.assinaturas_de_referencia()
        digests = {v["digest"] for v in a.values()}
        self.assertEqual(len(digests), len(a))


if __name__ == "__main__":
    unittest.main(verbosity=1)
