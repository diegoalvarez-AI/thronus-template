#!/usr/bin/env python3
"""Cadeia de construção — `build_chain` e `ai_supply_chain`.

O canon não tinha uma única obrigação de cadeia de suprimento: nada de
inventário, de fixação de versão, de procedência de artefato ou de conferência
do que entra. A varredura que mediu isso encontrou zero em dez eixos.

A propriedade mais importante aqui não é o número de obrigações: é a
**separação**. `build_chain` vale para todo projeto, e `ai_supply_chain` só
para quem carrega modelo, prompt ou definição de ferramenta. Juntar as duas
daria inventário de modelo a um site estático — exatamente o defeito que a
derivação por arquitetura corrigiu, e que a trava
`test_projeto_sem_ia_nao_recebe_obrigacao_de_ia` existe para não repetir.

Cada propriedade tem controle negativo. Verificação que sobrevive à remoção do
que ela verifica é a SEV-040.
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

CAPABILITIES = json.loads(
    (RAIZ / "tca/capabilities.json").read_text(encoding="utf-8"))
ARQUITETURA = (RAIZ / "tca/ARQUITETURA.md").read_text(encoding="utf-8")

GATES = {"ARCHITECTURE_READY", "ENVIRONMENT_BASELINE_READY",
         "DEVELOPMENT_READY", "HOMOLOGATION_READY", "PRE_DEPLOY_READY",
         "PRODUCTION_READY"}

GENERICAS = set(CAPABILITIES["build_chain"]["obrigacoes"])
DE_IA = set(CAPABILITIES["ai_supply_chain"]["obrigacoes"])


def arquitetura(nome):
    return json.loads(
        (RAIZ / f"tca/tests/arquiteturas/{nome}.json").read_text(encoding="utf-8"))


def capabilities_de(nome):
    return {c["capability"] for c in arquitetura(nome)["capabilities"]}


class AsDuasCapabilities(unittest.TestCase):

    def test_existem_e_sao_disjuntas(self):
        self.assertTrue(GENERICAS)
        self.assertTrue(DE_IA)
        self.assertEqual(GENERICAS & DE_IA, set(),
                         "a mesma obrigação em duas capabilities deriva duas "
                         "vezes e invalida a evidência errada quando uma troca")

    def test_toda_obrigacao_vale_num_gate_conhecido(self):
        for cap in ("build_chain", "ai_supply_chain"):
            for nome, gate in CAPABILITIES[cap]["obrigacoes"].items():
                self.assertIn(gate, GATES, f"{nome} aponta gate inexistente")

    def test_toda_obrigacao_usa_o_dominio_construcao(self):
        for nome in GENERICAS | DE_IA:
            self.assertTrue(nome.startswith("construcao."), nome)

    def test_as_duas_citam_fonte(self):
        for cap in ("build_chain", "ai_supply_chain"):
            fonte = CAPABILITIES[cap].get("_fonte", "")
            self.assertTrue(fonte.strip(), f"{cap} sem fonte declarada")
        self.assertIn("SLSA", CAPABILITIES["build_chain"]["_fonte"])
        self.assertIn("SPDX", CAPABILITIES["ai_supply_chain"]["_fonte"])

    def test_a_separacao_esta_justificada_por_escrito(self):
        """Separar sem dizer por quê convida a juntar de novo."""
        self.assertTrue(
            CAPABILITIES["build_chain"].get("_por_que_separada_da_de_ia", "").strip())


class SeparacaoQueSeSustenta(unittest.TestCase):
    """A propriedade que esta MicroSpec existe para garantir."""

    def test_projeto_sem_ia_declara_a_cadeia_generica(self):
        self.assertIn("build_chain", capabilities_de("gamma"))

    def test_projeto_sem_ia_nao_recebe_obrigacao_de_ia(self):
        """Um site estático não precisa de inventário de modelo.

        É o mesmo defeito do perfil `enterprise` que dava teto de token a quem
        não chama modelo: obrigação sem nada a verificar, com pendência aberta.
        """
        self.assertNotIn("ai_supply_chain", capabilities_de("gamma"))
        derivadas = n.assinaturas_de_referencia()["gamma"]["obrigacoes"]
        nomes = {o.split("@", 1)[0] for o in derivadas}
        intrusas = nomes & DE_IA
        self.assertEqual(intrusas, set(),
                         f"projeto sem IA derivou obrigação de IA: {intrusas}")

    def test_projeto_sem_ia_deriva_as_genericas(self):
        derivadas = n.assinaturas_de_referencia()["gamma"]["obrigacoes"]
        nomes = {o.split("@", 1)[0] for o in derivadas}
        faltando = GENERICAS - nomes
        self.assertEqual(faltando, set(),
                         f"a cadeia genérica não derivou: {faltando}")

    def test_projeto_com_ia_deriva_as_duas(self):
        for cenario in ("zeta", "beta"):
            derivadas = n.assinaturas_de_referencia()[cenario]["obrigacoes"]
            nomes = {o.split("@", 1)[0] for o in derivadas}
            self.assertEqual(GENERICAS - nomes, set(), cenario)
            self.assertEqual(DE_IA - nomes, set(), cenario)

    def test_controle_negativo_a_comparacao_discrimina(self):
        """Se a interseção fosse sempre vazia, a trava não provaria nada."""
        self.assertNotEqual(
            {"construcao.inventario_de_ia"} & DE_IA, set(),
            "a comparação não encontra obrigação de IA nem quando ela está lá")


class ProsaEObrigacaoCoincidem(unittest.TestCase):

    def test_toda_obrigacao_e_nomeada_no_arquitetura(self):
        for nome in GENERICAS | DE_IA:
            curto = nome.split(".", 1)[1]
            self.assertTrue(curto in ARQUITETURA,
                            f"{nome} não é nomeada no ARQUITETURA.md")

    def test_a_secao_cita_as_fontes(self):
        for marca in ("SLSA", "SPDX", "ASI04", "ASI05", "QA-02.01",
                      "BR-06.01", "VM-05.01", "AML.M0023", "AML.M0014",
                      "AML.T0109"):
            self.assertTrue(marca in ARQUITETURA, f"{marca} não é citada")

    def test_o_achado_negativo_do_osps_esta_escrito(self):
        """O OSPS não exige fixação de versão, e a seção diz isso — senão a
        obrigação pareceria vir de onde não vem."""
        i = ARQUITETURA.index("construcao.dependencia_fixada")
        trecho = ARQUITETURA[i:i + 900]
        self.assertIn("não", trecho)
        self.assertIn("ASI04", trecho)

    def test_a_fronteira_do_nist_esta_escrita(self):
        """218A é perfil de desenvolvimento de modelo, não de código escrito
        por IA. Atribuir-lhe a obrigação de revisão seria citar fonte que não
        diz aquilo."""
        i = ARQUITETURA.index("construcao.codigo_gerado_passa_por_revisao")
        trecho = ARQUITETURA[i:i + 900]
        self.assertIn("800-218A", trecho)
        self.assertIn("AI Model Development", trecho)

    def test_o_que_ficou_de_fora_esta_declarado(self):
        self.assertIn("Reprodutibilidade de build não entra", ARQUITETURA)


class CoberturaDoCatalogo(unittest.TestCase):

    def test_nenhuma_obrigacao_de_cadeia_fica_inalcancavel(self):
        cobertura = n.cobertura_do_catalogo()
        self.assertEqual(cobertura["inalcancaveis"], [],
                         "obrigação declarada que nenhuma arquitetura deriva")

    def test_a_contagem_fecha(self):
        cobertura = n.cobertura_do_catalogo()
        self.assertEqual(cobertura["obrigacoes_declaradas"],
                         cobertura["obrigacoes_derivaveis"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
