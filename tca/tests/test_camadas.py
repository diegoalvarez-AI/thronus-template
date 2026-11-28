#!/usr/bin/env python3
"""Contrato de camadas — a regra que o canon afirmava e a maquinaria não tinha.

A `DIVIDA-TCA-002` listou sete bloqueantes mecanicamente detectáveis sem
detector e disse, das três de isolamento de camadas: *"O canon declara que a
verificação é mecânica e o registro de severidade diz que não há detector. Uma
das duas afirmações está errada, e é a do registro."*

As duas estavam. **Não havia obrigação nenhuma de isolamento de camadas no
catálogo** — nenhum projeto derivava a regra, nenhum declarava verificação, e a
SEV-034 nunca disparava porque não havia o que verificar. E o
`tca.project.json` deste repositório declarava verificação para
`camadas.contrato_verificado_no_build`, nome inexistente: `cmd_produto`
consulta o mapa a partir das obrigações derivadas, então a chave nunca foi
lida. Era cobertura aparente.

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


def _mod(nome, caminho):
    spec = importlib.util.spec_from_loader(
        nome, importlib.machinery.SourceFileLoader(nome, str(RAIZ / caminho)))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


n = _mod("n", "tca/nucleo.py")
cli = _mod("tcacli", "tca/bin/tca")

POLITICAS = json.loads((RAIZ / "tca/politicas.json").read_text(encoding="utf-8"))
ARQUITETURA = (RAIZ / "tca/ARQUITETURA.md").read_text(encoding="utf-8")
PROJETO = json.loads((RAIZ / "tca.project.json").read_text(encoding="utf-8"))
SEVERIDADES = json.loads(
    (RAIZ / "tca/severidades.json").read_text(encoding="utf-8"))

AS_TRES = (
    "camadas.contrato_declarado",
    "camadas.contrato_imposto_no_repositorio",
    "camadas.teste_de_infraestrutura_isolado",
)


def severidade(ident):
    for x in SEVERIDADES["registro"]:
        if x.get("id") == ident:
            return x
    return None


def arquitetura(nome):
    return json.loads((RAIZ / f"tca/tests/arquiteturas/{nome}.json")
                      .read_text(encoding="utf-8"))


def derivar(cenario, perfil):
    return n.derivar_obrigacoes(arquitetura(cenario), catalogo=n.catalogo(),
                                politicas=n.politicas(),
                                perfil_cfg=n.perfil(perfil))


def nomes(obrigacoes):
    return {o["id"] for o in obrigacoes}


class APoliticaExiste(unittest.TestCase):

    def test_as_tres_obrigacoes_entram_no_catalogo(self):
        ob = POLITICAS["layer_contract"]["obrigacoes"]
        self.assertEqual(set(ob), set(AS_TRES))

    def test_valem_no_gate_de_desenvolvimento(self):
        """Contrato de camadas é desenho: cobrar no PRE_DEPLOY seria cobrar
        depois de construído sobre ele."""
        for o, gate in POLITICAS["layer_contract"]["obrigacoes"].items():
            self.assertEqual(gate, "DEVELOPMENT_READY", o)

    def test_a_politica_cita_a_fonte_e_os_precedentes(self):
        fonte = POLITICAS["layer_contract"]["_fonte"]
        self.assertIn("secao 8", fonte)
        self.assertIn("SEV-017", fonte)
        self.assertIn("SEV-045", fonte)
        self.assertIn("thronus-os", fonte)


class NanoNaoRecebe(unittest.TestCase):
    """A propriedade que impede o defeito do limiar único."""

    def test_nano_nao_lista_a_politica(self):
        nano = json.loads((RAIZ / "profiles/nano.json").read_text(encoding="utf-8"))
        self.assertNotIn("layer_contract", nano["politicas"])

    def test_nano_nao_deriva_nenhuma_das_tres(self):
        """Script de uma pasta não tem camada para isolar. É o controle
        negativo da derivação: a mesma arquitetura, só mudando o perfil."""
        derivadas = nomes(derivar("beta", "nano"))
        intrusas = derivadas & set(AS_TRES)
        self.assertEqual(intrusas, set(), f"nano derivou camadas: {intrusas}")

    def test_controle_positivo_a_mesma_arquitetura_em_micro_deriva(self):
        """Se nenhum perfil derivasse, o teste acima não provaria nada."""
        derivadas = nomes(derivar("beta", "micro"))
        faltando = set(AS_TRES) - derivadas
        self.assertEqual(faltando, set(), f"micro não derivou: {faltando}")

    def test_os_outros_quatro_perfis_listam(self):
        for perfil in ("micro", "agentes", "standard", "enterprise"):
            self.assertIn("layer_contract", n.perfil(perfil)["politicas"], perfil)

    def test_o_motivo_da_excecao_de_nano_esta_por_escrito(self):
        """Exceção sem motivo cresce por conveniência até cobrir tudo."""
        self.assertTrue(
            POLITICAS["layer_contract"].get("_por_que_nao_vale_para_nano", "").strip())


class VerificacaoObrigatoria(unittest.TestCase):
    """Onde o canon afirma que a verificação existe, ausência é contradição do
    canon — e não pendência com dono."""

    def test_a_politica_marca_as_tres(self):
        self.assertEqual(
            set(POLITICAS["layer_contract"]["_verificacao_obrigatoria"]),
            set(AS_TRES))

    def test_a_marcacao_vive_na_fonte_nunca_no_projeto(self):
        """Projeto que escolhesse o nível rebaixaria bloqueante por
        conveniência. A chave não existe no tca.project.json."""
        self.assertNotIn("_verificacao_obrigatoria", PROJETO)
        self.assertNotIn("verificacao_obrigatoria", PROJETO)

    def test_o_detector_reconhece_as_tres(self):
        exigidas = cli._verificacao_obrigatoria(derivar("beta", "enterprise"))
        self.assertEqual(exigidas & set(AS_TRES), set(AS_TRES))

    def test_controle_negativo_nao_marca_o_que_nao_e_marcado(self):
        """Se marcasse tudo, a distinção entre SEV-046 e SEV-034 sumiria e todo
        projeto nasceria reprovando."""
        obrigacoes = derivar("beta", "enterprise")
        exigidas = cli._verificacao_obrigatoria(obrigacoes)
        self.assertLess(len(exigidas), len(obrigacoes))
        self.assertNotIn("seguranca.cifra_em_transito", exigidas)
        self.assertNotIn("reversibilidade.marcador_execucao_unica", exigidas)

    def test_controle_negativo_sem_obrigacao_nenhuma_devolve_vazio(self):
        self.assertEqual(cli._verificacao_obrigatoria([]), set())

    def test_a_sev019_declara_por_que_nao_e_obrigatoria(self):
        """A prosa da seção 7 não afirma verificação mecânica desta regra.
        Marcá-la estenderia a afirmação do canon além do que ele diz."""
        self.assertTrue(
            severidade("SEV-019").get("_por_que_sem_verificacao_obrigatoria", "").strip())


class SeveridadesComDetector(unittest.TestCase):

    def test_as_quatro_saem_da_divida(self):
        for ident in ("SEV-015", "SEV-016", "SEV-017", "SEV-019"):
            s = severidade(ident)
            self.assertTrue(s["detectado_por"], f"{ident} segue sem detector")
            self.assertEqual(s["deteccao"], "automatica", ident)

    def test_cada_uma_aponta_obrigacao_que_existe(self):
        """Detector que aponta obrigação inexistente é a SEV-047 dentro do
        próprio registro."""
        catalogo = {}
        for src in (n.catalogo(), n.politicas()):
            for v in src.values():
                catalogo.update(v.get("obrigacoes") or {})
        for ident in ("SEV-015", "SEV-016", "SEV-017", "SEV-019"):
            obr = severidade(ident)["obrigacao"]
            self.assertIn(obr, catalogo, f"{ident} aponta {obr}, que não existe")

    def test_as_duas_novas_estao_no_registro(self):
        for ident in ("SEV-046", "SEV-047"):
            s = severidade(ident)
            self.assertIsNotNone(s, ident)
            self.assertEqual(s["severidade"], "bloqueante")
            self.assertEqual(s["deteccao"], "automatica")
            self.assertEqual(s["detectado_por"], "tca produto")

    def test_a_sev047_registra_o_precedente_que_a_gerou(self):
        origem = severidade("SEV-047")["origem"]
        self.assertIn("camadas.contrato_verificado_no_build", origem)
        self.assertIn("SEV-039", origem)


class VerificacaoOrfa(unittest.TestCase):
    """A chave que nunca foi lida."""

    def test_este_repositorio_nao_declara_mais_nenhuma(self):
        chaves = [k for k in PROJETO["verificacoes"] if not k.startswith("_")]
        self.assertEqual(chaves, [], f"voltaram chaves órfãs: {chaves}")

    def test_o_esvaziamento_diz_por_que(self):
        """Mapa vazio sem explicação é indistinguível de esquecimento."""
        self.assertTrue(PROJETO["verificacoes"].get("_por_que_vazio", "").strip())
        self.assertIn("camadas.contrato_verificado_no_build",
                      PROJETO["verificacoes"]["_nota"])

    def test_a_chave_antiga_nao_corresponde_a_obrigacao_nenhuma(self):
        """Era isto que ninguém tinha olhado."""
        catalogo = {}
        for src in (n.catalogo(), n.politicas()):
            for v in src.values():
                catalogo.update(v.get("obrigacoes") or {})
        self.assertNotIn("camadas.contrato_verificado_no_build", catalogo)


class ProsaECatalogoCoincidem(unittest.TestCase):

    def test_as_tres_sao_nomeadas_na_secao_8(self):
        i = ARQUITETURA.index("## 8. Estrutura e isolamento")
        trecho = ARQUITETURA[i:ARQUITETURA.index("## 9.", i)]
        for nome in AS_TRES:
            self.assertTrue(nome in trecho, f"{nome} não é nomeada na seção 8")

    def test_a_secao_registra_o_achado_e_as_duas_severidades(self):
        i = ARQUITETURA.index("## 8. Estrutura e isolamento")
        trecho = ARQUITETURA[i:ARQUITETURA.index("## 9.", i)]
        for marca in ("SEV-015", "SEV-016", "SEV-017", "SEV-046", "SEV-047",
                      "SEV-045", "SEV-034", "nano"):
            self.assertTrue(marca in trecho, f"{marca} não é citada na seção 8")

    def test_a_catraca_da_divida_003_nao_cresce(self):
        """Obrigação nova nasce com a prosa que a nomeia."""
        todas = {}
        for src in (n.catalogo(), n.politicas()):
            for v in src.values():
                todas.update(v.get("obrigacoes") or {})
        sem = [o for o in todas if o.split(".", 1)[1] not in ARQUITETURA]
        self.assertLessEqual(len(sem), 56, f"{len(sem)} contra a base 56")


class CoberturaDoCatalogo(unittest.TestCase):

    def test_nada_fica_inalcancavel(self):
        self.assertEqual(n.cobertura_do_catalogo()["inalcancaveis"], [])

    def test_a_contagem_fecha(self):
        c = n.cobertura_do_catalogo()
        self.assertEqual(c["obrigacoes_declaradas"], c["obrigacoes_derivaveis"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
