#!/usr/bin/env python3
"""Agente que age — a capability `agent_runtime`.

Antes destas travas, a frase mais importante do canon sobre agente era prosa:
"o agente nunca executa ação irreversível sem confirmação humana explícita"
estava na seção 3 do ARQUITETURA e no invariante do perfil, e a SEV-018 a
registrava como **bloqueante com `detectado_por: null`**. Regra bloqueante que
nenhuma verificação colhe é promessa, e promessa não reprova portão.

Cada propriedade aqui tem controle negativo: a verificação é exercida sobre
uma entrada sabidamente ruim e precisa reprovar. Afirmação que sobrevive à
remoção do que ela afirma é a SEV-040.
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
SEVERIDADES = json.loads(
    (RAIZ / "tca/severidades.json").read_text(encoding="utf-8"))
ARQUITETURA = (RAIZ / "tca/ARQUITETURA.md").read_text(encoding="utf-8")
ZETA = json.loads(
    (RAIZ / "tca/tests/arquiteturas/zeta.json").read_text(encoding="utf-8"))

GATES = {"ARCHITECTURE_READY", "ENVIRONMENT_BASELINE_READY",
         "DEVELOPMENT_READY", "HOMOLOGATION_READY", "PRE_DEPLOY_READY",
         "PRODUCTION_READY"}


def severidade(ident):
    reg = SEVERIDADES["registro"]
    itens = reg if isinstance(reg, list) else list(reg.values())
    for x in itens:
        if x.get("id") == ident:
            return x
    return None


class CapabilityDeAgente(unittest.TestCase):
    """A capability existe, é completa e cada obrigação vale num gate."""

    def test_capability_declarada_com_obrigacoes(self):
        self.assertIn("agent_runtime", CAPABILITIES)
        ob = CAPABILITIES["agent_runtime"]["obrigacoes"]
        self.assertGreaterEqual(len(ob), 9, "agente com menos de nove "
                                "obrigações não cobre a superfície levantada")

    def test_toda_obrigacao_vale_num_gate_conhecido(self):
        for nome, gate in CAPABILITIES["agent_runtime"]["obrigacoes"].items():
            self.assertIn(gate, GATES, f"{nome} aponta gate inexistente")

    def test_toda_obrigacao_usa_o_dominio_agente(self):
        """Obrigação de agente que se chame de outra coisa não é encontrável
        por quem procura o que governa agente."""
        for nome in CAPABILITIES["agent_runtime"]["obrigacoes"]:
            self.assertTrue(nome.startswith("agente."), nome)

    def test_a_capability_cita_a_fonte(self):
        fonte = CAPABILITIES["agent_runtime"].get("_fonte", "")
        self.assertIn("OWASP", fonte)
        self.assertIn("ATLAS", fonte)

    def test_controle_negativo_gate_invalido_e_pego(self):
        """Se a checagem de gate passasse com gate inventado, ela não checa."""
        falsas = {"agente.x": "QUANDO_DER"}
        self.assertFalse(
            all(g in GATES for g in falsas.values()),
            "a comparação de gate aceitaria um gate que não existe")


class DetectorDaSev018(unittest.TestCase):
    """O que esta MicroSpec existe para corrigir."""

    def test_sev018_tem_detector(self):
        sev = severidade("SEV-018")
        self.assertIsNotNone(sev, "SEV-018 desapareceu do registro")
        self.assertTrue(
            (sev.get("detectado_por") or "").strip(),
            "SEV-018 voltou a ser bloqueante sem detector")

    def test_sev018_continua_bloqueante(self):
        """Dar detector não é afrouxar: a severidade não muda."""
        self.assertEqual(severidade("SEV-018")["severidade"], "bloqueante")

    def test_o_detector_aponta_a_verificacao_que_existe(self):
        detector = severidade("SEV-018")["detectado_por"]
        self.assertIn("tca produto", detector)

    #: Bloqueantes sem detector que já existiam quando esta trava nasceu.
    #: Medida, não estimada: dez de trinta e quatro. Ver
    #: `DIVIDA-TCA-002_BLOQUEANTES_SEM_DETECTOR.md`. A trava é catraca: a lista
    #: pode encolher sem atrito e **não pode crescer**. Zerá-la aqui, de uma
    #: vez, seria escrever detector para dez violações num passe de eixo de
    #: agente — exatamente o acréscimo sem decisão que a DECISAO-TCA-001
    #: existe para impedir.
    #: Catraca apertada a cada pagamento da DIVIDA-TCA-002. Deixá-la larga
    #: depois de pagar é parar de medir: bloqueante que PERDESSE o detector
    #: voltaria para dentro da base e passaria calado.
    #:   2.20.0  10 — SEV-001 002 015 016 017 019 021 022 029 031
    #:   2.20.1   7 — as três de julgamento ganham signatário
    #:   2.23.0   3 — as três de camadas e a SEV-019 ganham a cadeia até o portão
    #:   2.23.1   1 — SEV-001 no selfcheck, SEV-029 no `exige` que ninguém lia
    #:   2.23.2   0 — SEV-002 pela procedência do catálogo. Dívida paga.
    #:
    #: Base vazia é o estado em que a catraca deixa de tolerar e passa a exigir:
    #: qualquer bloqueante sem detector reprova, sem exceção herdada. É também
    #: onde ela fica mais frágil, porque não mede o que a DIVIDA-TCA-004 mede —
    #: detector DECLARADO que não compõe portão. As duas travas se somam.
    BASE_SEM_DETECTOR: set[str] = set()

    def test_nenhum_bloqueante_novo_nasce_sem_detector(self):
        """A varredura que generaliza o defeito da SEV-018.

        Residual e informativo podem depender de revisor humano. Bloqueante
        sem detector é portão que não fecha — e a SEV-018 não era exceção:
        era o décimo primeiro caso.
        """
        reg = SEVERIDADES["registro"]
        itens = reg if isinstance(reg, list) else list(reg.values())
        orfas = {x["id"] for x in itens
                 if x.get("severidade") == "bloqueante"
                 and not (x.get("detectado_por") or "").strip()}
        novas = orfas - self.BASE_SEM_DETECTOR
        self.assertEqual(novas, set(),
                         f"bloqueante nova sem detector: {sorted(novas)}")
        self.assertNotIn("SEV-018", orfas,
                         "a SEV-018 voltou para a lista que ela saiu")

    def test_controle_negativo_a_varredura_pega_detector_vazio(self):
        amostra = [{"id": "SEV-XXX", "severidade": "bloqueante",
                    "detectado_por": None}]
        orfas = [x["id"] for x in amostra
                 if x.get("severidade") == "bloqueante"
                 and not (x.get("detectado_por") or "").strip()]
        self.assertEqual(orfas, ["SEV-XXX"],
                         "a varredura não pegaria um detector nulo")


class ProsaEObrigacaoCoincidem(unittest.TestCase):
    """Obrigação sem prosa é sigla; prosa sem obrigação é a SEV-034."""

    def test_toda_obrigacao_aparece_no_arquitetura(self):
        for nome in CAPABILITIES["agent_runtime"]["obrigacoes"]:
            curto = nome.split(".", 1)[1]
            # `assertTrue` e não `assertIn`: a mensagem de falha do segundo
            # despeja o ARQUITETURA.md inteiro, e o que interessa é o nome.
            self.assertTrue(curto in ARQUITETURA,
                            f"{nome} não é nomeada no ARQUITETURA.md")

    def test_a_secao_cita_as_fontes_nomeadas(self):
        for marca in ("ASI01", "ASI02", "ASI03", "ASI05", "LLM06",
                      "AML.M0029", "AML.M0030", "AML.T0051"):
            self.assertTrue(marca in ARQUITETURA, f"{marca} não é citada")

    def test_a_secao_declara_o_que_nao_e_da_especificacao_do_mcp(self):
        """A honestidade que a DECISAO-TCA-002 exige: o MCP não diz que
        resultado de ferramenta é não confiável, e isso está escrito."""
        self.assertTrue("MCP" in ARQUITETURA, "o ARQUITETURA não cita o MCP")
        trecho = ARQUITETURA[ARQUITETURA.index("não confiável"):][:1200]
        self.assertIn("política nossa", trecho)


class ArquiteturaDeReferencia(unittest.TestCase):
    """Capability sem arquitetura que a derive é regra morta — SEV-039."""

    def test_zeta_declara_a_capability(self):
        caps = {c["capability"] for c in ZETA["capabilities"]}
        self.assertIn("agent_runtime", caps)

    def test_zeta_usa_o_perfil_que_nao_tinha_referencia(self):
        self.assertEqual(ZETA["perfil"], "agentes")

    def test_zeta_declara_as_regras_que_a_secao_exige(self):
        """Como requisito, e nao como constraint: `constraints` exclui
        capability do escopo, com kind e proveniência — não é lugar de regra
        textual. Requisito aponta obrigação, que é o mecanismo."""
        textos = " ".join(r["texto"] for r in ZETA["requisitos"])
        self.assertIn("separadas", textos)
        self.assertIn("proposito aberto", textos)

    def test_zeta_nao_usa_constraint_como_deposito_de_regra(self):
        for c in ZETA["constraints"]:
            self.assertIn("capability", c)
            self.assertIn("kind", c)
            self.assertTrue(c.get("source_ref"))

    def test_todo_requisito_de_zeta_aponta_obrigacao_existente(self):
        """Contra o catálogo inteiro, não contra uma capability.

        A primeira versão comparava só com `agent_runtime`, e reprovou quando
        o eixo B deu a zeta um requisito de cadeia de construção — obrigação
        legítima, de outra capability. O que a asserção quer dizer é que
        nenhum requisito aponta obrigação que não existe; o universo dela é o
        catálogo, não o pedaço que esta MicroSpec escreveu.
        """
        declaradas = {o for cap, v in CAPABILITIES.items()
                      if not cap.startswith("_")
                      for o in (v.get("obrigacoes") or {})}
        for r in ZETA["requisitos"]:
            for ob in r["obrigacoes"]:
                self.assertIn(ob, declaradas,
                              f"{r['id']} aponta obrigação inexistente: {ob}")

    def test_nenhuma_obrigacao_de_agente_fica_inalcancavel(self):
        cobertura = n.cobertura_do_catalogo()
        self.assertEqual(cobertura["inalcancaveis"], [],
                         "obrigação declarada que nenhuma arquitetura deriva")

    def test_controle_negativo_requisito_orfao_seria_pego(self):
        declaradas = set(CAPABILITIES["agent_runtime"]["obrigacoes"])
        self.assertNotIn("agente.obrigacao_que_nao_existe", declaradas,
                         "a comparação aceitaria obrigação inventada")


if __name__ == "__main__":
    unittest.main(verbosity=2)
