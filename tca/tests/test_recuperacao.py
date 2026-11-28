#!/usr/bin/env python3
"""Recuperação — a seção que a DIVIDA-TCA-003 deixou pendente.

Quatro obrigações existiam no catálogo e nenhuma era descrita no
`ARQUITETURA.md`. A seção 1-bis as deixou de fora de propósito — *"tem fonte
própria e merece seção própria"* — e a dívida registrou a pendência.

Ao escrever a seção apareceu o defeito que a ausência de prosa escondia: as
duas obrigações que **dão sentido** às outras duas eram listadas **só pelo
perfil `enterprise`**. Projeto `standard` com `backup` recebia *faça cópia
periódica* e *declare o RTO*, e nada que exigisse a cópia verificada ou o
ensaio. O catálogo entregava, abaixo de `enterprise`, exatamente a configuração
que a seção existe para condenar.

Cada propriedade tem controle negativo.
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

ARQUITETURA = (RAIZ / "tca/ARQUITETURA.md").read_text(encoding="utf-8")
CAPABILITIES = json.loads((RAIZ / "tca/capabilities.json").read_text(encoding="utf-8"))
POLITICAS = json.loads((RAIZ / "tca/politicas.json").read_text(encoding="utf-8"))

AS_QUATRO = ("recuperacao.copia_periodica", "recuperacao.copia_verificada",
             "recuperacao.rto_medido", "escalabilidade.ensaio_de_restauracao")

POLITICAS_DE_RECUPERACAO = ("backup_if_required", "restore_verification_if_required")


def secao_7bis():
    i = ARQUITETURA.index("## 7-bis. Recuperação")
    return ARQUITETURA[i:ARQUITETURA.index("## 8.", i)]


def arquitetura(nome):
    return json.loads((RAIZ / f"tca/tests/arquiteturas/{nome}.json")
                      .read_text(encoding="utf-8"))


def derivadas(cenario):
    e = arquitetura(cenario)
    return {o["id"] for o in n.derivar_obrigacoes(
        e, catalogo=n.catalogo(), politicas=n.politicas(),
        perfil_cfg=n.perfil(e["perfil"]))}


class ASecaoExiste(unittest.TestCase):

    def test_as_quatro_sao_descritas_dentro_da_secao(self):
        """Dentro da seção, não em qualquer lugar do arquivo.

        A diferença importa: a seção 1-bis **nomeava** as três de
        `recuperacao.*` só para dizer que não as cobria, e uma varredura de
        presença no documento inteiro contaria essa menção de adiamento como
        vínculo. Nomear para adiar não é descrever.
        """
        trecho = secao_7bis()
        for nome in AS_QUATRO:
            self.assertIn(nome, trecho, f"{nome} não é descrita na seção 7-bis")

    def test_controle_negativo_a_busca_por_secao_discrimina(self):
        """Se o recorte fosse o arquivo todo, o teste acima passaria com a
        seção vazia — foi exatamente o que deixou estas quatro passarem."""
        trecho = secao_7bis()
        self.assertNotIn("camadas.contrato_declarado", trecho)
        self.assertNotIn("construcao.inventario_de_ia", trecho)
        self.assertLess(len(trecho), len(ARQUITETURA) / 4)

    def test_a_secao_cita_as_fontes_internas(self):
        trecho = secao_7bis()
        self.assertIn("seção 6", trecho)
        self.assertIn("seção 7", trecho)

    def test_a_promessa_da_secao_1bis_foi_cumprida(self):
        """Ela dizia que recuperação ficaria na DIVIDA-TCA-003. Deixar a
        promessa no texto depois de cumprida é apontar para pendência que não
        existe mais."""
        i = ARQUITETURA.index("## 1-bis.")
        um_bis = ARQUITETURA[i:ARQUITETURA.index("## 2.", i)]
        self.assertIn("7-bis", um_bis)

    def test_o_que_fica_de_fora_esta_declarado(self):
        trecho = secao_7bis()
        self.assertIn("RPO", trecho)
        self.assertIn("geograficamente separada", trecho)


class OFiltroDePerfilNaoSubtraiMais(unittest.TestCase):
    """O defeito que a ausência de prosa escondia."""

    def test_as_duas_politicas_valem_fora_de_enterprise(self):
        for perfil in ("micro", "agentes", "standard", "enterprise"):
            listadas = n.perfil(perfil)["politicas"]
            for pol in POLITICAS_DE_RECUPERACAO:
                self.assertIn(pol, listadas, f"{perfil} não lista {pol}")

    def test_nano_nao_lista(self):
        """Script de uma pasta que declarasse backup é caso que não existe, e
        a exceção segue a mesma forma da política de camadas."""
        nano = json.loads((RAIZ / "profiles/nano.json").read_text(encoding="utf-8"))
        for pol in POLITICAS_DE_RECUPERACAO:
            self.assertNotIn(pol, nano["politicas"])

    def test_a_capability_e_quem_discrimina_nao_o_perfil(self):
        for pol in POLITICAS_DE_RECUPERACAO:
            self.assertEqual(POLITICAS[pol]["aplica_se"], {"capability": "backup"})

    def test_standard_com_backup_deriva_as_quatro(self):
        obtidas = derivadas("epsilon") & set(AS_QUATRO)
        self.assertEqual(obtidas, set(AS_QUATRO),
                         f"faltando: {set(AS_QUATRO) - obtidas}")

    def test_controle_negativo_projeto_sem_backup_nao_recebe_nenhuma(self):
        """Senão a regra viraria obrigação sem nada a verificar — o defeito do
        teto de token em site estático."""
        intrusas = derivadas("alpha") & set(AS_QUATRO)
        self.assertEqual(intrusas, set(), f"alpha não tem backup e derivou: {intrusas}")

    def test_enterprise_com_backup_continua_derivando(self):
        self.assertEqual(derivadas("delta") & set(AS_QUATRO), set(AS_QUATRO))


class ACombinacaoAgoraEMedivel(unittest.TestCase):
    """A identidade mede efeito através das seis arquiteturas de referência."""

    def test_existe_referencia_standard_com_backup(self):
        """Sem ela, mudança que atinge projeto `standard` real mediria NEUTRA:
        a SEV-039 guarda obrigação inalcançável, não combinação não exercida."""
        achou = False
        for nome in ("alpha", "beta", "delta", "epsilon", "gamma", "zeta"):
            e = arquitetura(nome)
            if e["perfil"] == "standard" and any(
                    c["capability"] == "backup" for c in e["capabilities"]):
                achou = True
        self.assertTrue(achou, "nenhuma referência é standard com backup")

    def test_o_motivo_de_epsilon_ter_backup_esta_por_escrito(self):
        self.assertTrue(arquitetura("epsilon").get("_porque_backup", "").strip())

    def test_toda_capability_declarada_tem_binding(self):
        e = arquitetura("epsilon")
        decl = {c["capability"] for c in e["capabilities"]}
        vinc = {b["capability"] for b in e["bindings"]}
        self.assertEqual(decl - vinc, set(), "capability sem binding")


class AusenciaDeVerificacaoEResidual(unittest.TestCase):
    """A distinção com a seção 8, que é de o que o canon afirma."""

    def test_nenhuma_das_quatro_e_verificacao_obrigatoria(self):
        for nome, entrada in list(CAPABILITIES.items()) + list(POLITICAS.items()):
            if nome.startswith("_"):
                continue
            exigidas = set(entrada.get("_verificacao_obrigatoria") or [])
            intrusas = exigidas & set(AS_QUATRO)
            self.assertEqual(intrusas, set(),
                             f"{nome} marcou recuperação como obrigatória: {intrusas}")

    def test_controle_negativo_a_marcacao_existe_e_e_usada_em_camadas(self):
        """Se nenhuma entrada usasse a marcação, o teste acima não provaria
        nada sobre a distinção."""
        self.assertTrue(POLITICAS["layer_contract"]["_verificacao_obrigatoria"])

    def test_a_distincao_esta_justificada_por_escrito(self):
        trecho = secao_7bis()
        self.assertIn("SEV-046", trecho)
        self.assertIn("SEV-034", trecho)
        self.assertIn("SEV-019", trecho)


class ProcedenciaAponta(unittest.TestCase):

    def test_as_tres_entradas_citam_a_secao_nova(self):
        for src, chave in ((CAPABILITIES, "backup"),
                           (POLITICAS, "backup_if_required"),
                           (POLITICAS, "restore_verification_if_required")):
            self.assertIn("secao 7-bis", src[chave]["_fonte"], chave)

    def test_nenhuma_procedencia_ainda_aponta_a_divida(self):
        """A seção existe: citar a dívida seria apontar para pendência paga."""
        for src, chave in ((CAPABILITIES, "backup"),
                           (POLITICAS, "backup_if_required"),
                           (POLITICAS, "restore_verification_if_required")):
            self.assertNotIn("DIVIDA-TCA-003", src[chave]["_fonte"], chave)


class CoberturaDoCatalogo(unittest.TestCase):

    def test_nada_fica_inalcancavel(self):
        self.assertEqual(n.cobertura_do_catalogo()["inalcancaveis"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
