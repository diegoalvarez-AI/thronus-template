#!/usr/bin/env python3
"""Segredo, cifra e fronteira de rede — os três pares que faltavam.

A `DECISAO-TCA-002` listou quatro pares ausentes no vocabulário existente. O
detector da SEV-018 saiu no eixo A; estes são os outros três: cifra em repouso,
prazo e escopo de credencial, e canal de saída declarado.

Cada um encaixa num par que já existia pela metade — havia cifra em trânsito e
não em repouso, havia segredo fora do código e nada sobre por quanto tempo ele
vale, havia controle de entrada e nada sobre saída.

E havia uma ausência maior, medida ao escrever isto: `seguranca.*` e
`segredos.*` existiam no catálogo e **nenhuma delas era descrita no
ARQUITETURA.md**. Obrigação sem verificação é a SEV-034; obrigação sem prosa é
o defeito gêmeo, e quem recebe o achado não tem onde ler o que ele quer dizer.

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

CAPABILITIES = json.loads(
    (RAIZ / "tca/capabilities.json").read_text(encoding="utf-8"))
POLITICAS = json.loads(
    (RAIZ / "tca/politicas.json").read_text(encoding="utf-8"))
ARQUITETURA = (RAIZ / "tca/ARQUITETURA.md").read_text(encoding="utf-8")

#: Onde repousa estado durável. A cifra em repouso nasce daqui, e não de uma
#: política `sempre`: projeto que não guarda estado não a recebe.
COM_ESTADO_DURAVEL = ("relational_database", "object_storage",
                      "document_database", "backup")

OS_TRES_PARES = (
    "seguranca.cifra_em_repouso",
    "segredos.escopo_minimo_declarado",
    "segredos.prazo_e_rotacao_declarados",
    "seguranca.canal_de_saida_declarado",
)


def obrigacoes_de(cap):
    return CAPABILITIES[cap]["obrigacoes"]


def todas_as_obrigacoes():
    fora = {}
    for k, v in CAPABILITIES.items():
        if not k.startswith("_"):
            fora.update(v.get("obrigacoes") or {})
    for k, v in POLITICAS.items():
        if not k.startswith("_"):
            for o, g in (v.get("obrigacoes") or {}).items():
                fora.setdefault(o, g)
    return fora


class CifraEmRepouso(unittest.TestCase):
    """O par que faltava de `encryption_in_transit`."""

    def test_vive_onde_ha_estado_duravel(self):
        for cap in COM_ESTADO_DURAVEL:
            self.assertIn("seguranca.cifra_em_repouso", obrigacoes_de(cap),
                          f"{cap} guarda estado e não exige cifra em repouso")

    def test_nao_e_politica_sempre(self):
        """Fosse `sempre`, um site estático receberia cifra de banco que não
        tem — o mesmo defeito do teto de token em projeto sem modelo."""
        for nome, pol in POLITICAS.items():
            if nome.startswith("_"):
                continue
            self.assertNotIn("seguranca.cifra_em_repouso",
                             pol.get("obrigacoes") or {},
                             "cifra em repouso virou política universal")

    def test_projeto_sem_estado_duravel_nao_a_recebe(self):
        """PROJECT_ALPHA só tem frontend. É o controle negativo da derivação."""
        derivadas = n.assinaturas_de_referencia()["alpha"]["obrigacoes"]
        nomes = {o.split("@", 1)[0] for o in derivadas}
        self.assertNotIn("seguranca.cifra_em_repouso", nomes)

    def test_projeto_com_banco_a_recebe(self):
        derivadas = n.assinaturas_de_referencia()["beta"]["obrigacoes"]
        nomes = {o.split("@", 1)[0] for o in derivadas}
        self.assertIn("seguranca.cifra_em_repouso", nomes)

    def test_o_par_de_transito_continua_universal(self):
        """Todo projeto tem fronteira; esse par é `sempre` e segue assim."""
        self.assertTrue(
            POLITICAS["encryption_in_transit"]["aplica_se"].get("sempre"))


class PrazoEscopoDeCredencial(unittest.TestCase):

    def test_as_duas_entram_em_secret_management(self):
        ob = obrigacoes_de("secret_management")
        self.assertIn("segredos.escopo_minimo_declarado", ob)
        self.assertIn("segredos.prazo_e_rotacao_declarados", ob)

    def test_escopo_e_de_desenho_e_prazo_e_de_operacao(self):
        """Gates diferentes porque se verificam em momentos diferentes."""
        ob = obrigacoes_de("secret_management")
        self.assertEqual(ob["segredos.escopo_minimo_declarado"],
                         "DEVELOPMENT_READY")
        self.assertEqual(ob["segredos.prazo_e_rotacao_declarados"],
                         "PRE_DEPLOY_READY")

    def test_a_capability_cita_a_fonte(self):
        fonte = CAPABILITIES["secret_management"].get("_fonte", "")
        self.assertIn("MCP", fonte)
        self.assertIn("ASI03", fonte)


class CanalDeSaida(unittest.TestCase):

    def test_entra_na_fronteira_de_rede(self):
        self.assertIn("seguranca.canal_de_saida_declarado",
                      obrigacoes_de("network_boundary"))

    def test_a_fonte_nomeia_os_caminhos_de_exfiltracao(self):
        fonte = CAPABILITIES["network_boundary"].get("_fonte", "")
        for tecnica in ("AML.T0024", "AML.T0086", "AML.T0136"):
            self.assertIn(tecnica, fonte)

    def test_a_prosa_explica_por_que_saida_importa(self):
        i = ARQUITETURA.index("canal_de_saida_declarado")
        trecho = ARQUITETURA[i:i + 900]
        self.assertIn("exfiltra", trecho.lower())


class ProsaECatalogoLigados(unittest.TestCase):
    """O que esta MicroSpec corrigiu, e a catraca do que ela não corrigiu."""

    def test_os_tres_pares_sao_nomeados_na_prosa(self):
        for nome in OS_TRES_PARES:
            curto = nome.split(".", 1)[1]
            self.assertTrue(curto in ARQUITETURA,
                            f"{nome} não é nomeada no ARQUITETURA.md")

    def test_as_antigas_de_seguranca_e_segredo_tambem(self):
        """Elas existiam no catálogo e não eram descritas em lugar nenhum."""
        for nome in ("seguranca.cifra_em_transito",
                     "seguranca.cabecalhos_declarados",
                     "seguranca.limitacao_de_abuso",
                     "segredos.injecao_fora_do_codigo",
                     "segredos.ausencia_nos_logs",
                     "segredos.ausencia_no_repositorio",
                     "segredos.ausencia_na_evidencia"):
            curto = nome.split(".", 1)[1]
            self.assertTrue(curto in ARQUITETURA,
                            f"{nome} voltou a ficar sem prosa")

    #: Obrigações cujo identificador ainda não aparece na prosa. A catraca:
    #: pode encolher sem atrito, não pode crescer. Ver `DIVIDA-TCA-003`.
    #: Em boa parte dos casos o conceito ESTÁ descrito — timeout, retry e
    #: correlation id estão nas seções 2 e 4 — e falta só o vínculo.
    #:   28/11  56 — medida inicial
    #:   28/11  55 — a seção 7-bis descreve recuperação
    #:
    #: **Limitação declarada desta medida.** Ela confere a PRESENÇA do
    #: identificador no documento, não que ele esteja descrito. A seção 1-bis
    #: nomeava as três de `recuperacao.*` só para dizer que NÃO as cobria, e
    #: essa menção de adiamento contava como vínculo — por isso escrever a
    #: seção inteira derrubou a conta em um, e não em quatro. A catraca serve
    #: ao que foi feita para servir, impedir obrigação nova de nascer sem
    #: prosa; como medida de cobertura ela superestima. `test_recuperacao.py`
    #: mostra a forma mais forte: procurar o identificador DENTRO da seção.
    SEM_VINCULO = 55

    def test_o_vinculo_que_falta_nao_cresce(self):
        todas = todas_as_obrigacoes()
        sem = sorted(o for o in todas
                     if o.split(".", 1)[1] not in ARQUITETURA)
        self.assertLessEqual(
            len(sem), self.SEM_VINCULO,
            f"obrigação nova sem prosa: {len(sem)} contra a base "
            f"{self.SEM_VINCULO}. Toda obrigação nova nomeia a sua.")

    def test_controle_negativo_a_varredura_encontra_o_que_falta(self):
        """Se ela devolvesse lista vazia, a catraca não mediria nada."""
        todas = todas_as_obrigacoes()
        sem = [o for o in todas if o.split(".", 1)[1] not in ARQUITETURA]
        self.assertTrue(sem, "a varredura não encontra desvinculada nenhuma")

    def test_recuperacao_fica_declarada_como_pendente(self):
        self.assertIn("DIVIDA-TCA-003", ARQUITETURA)
        self.assertIn("recuperacao.rto_medido", ARQUITETURA)


class CoberturaDoCatalogo(unittest.TestCase):

    def test_nada_fica_inalcancavel(self):
        self.assertEqual(n.cobertura_do_catalogo()["inalcancaveis"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
