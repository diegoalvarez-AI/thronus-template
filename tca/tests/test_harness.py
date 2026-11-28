#!/usr/bin/env python3
"""O harness é superfície, não só fornecedor de capacidade.

Durante quatro versões o contrato da seção 0 disse o que o harness precisa
**poder** fazer e nada sobre o que o limita — e duas das capacidades são as
mais amplas que existem: `CAP-FS` é escrever qualquer arquivo e `CAP-SHELL` é
executar qualquer comando, as duas marcadas obrigatórias. A metodologia exigia
dar disco e shell a um agente e não pedia fronteira em troca.

O campo que carrega a regra é `aplicacao`. Fronteira cujo cumprimento depende
só de configuração por máquina não é fronteira, é intenção — e o precedente
está registrado: a SEV-037 nasceu de 1,2 GB de log que entrou no índice porque
o hook local depende de `core.hooksPath`, e naquela máquina não estava.

Cada propriedade tem controle negativo.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import pathlib
import re
import unittest

RAIZ = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_loader(
    "tcacli", importlib.machinery.SourceFileLoader("tcacli", str(RAIZ / "tca/bin/tca")))
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)

METODOLOGIA = (RAIZ / "tca/METODOLOGIA.md").read_text(encoding="utf-8")
PROJETO = json.loads((RAIZ / "tca.project.json").read_text(encoding="utf-8"))
SEVERIDADES = json.loads(
    (RAIZ / "tca/severidades.json").read_text(encoding="utf-8"))


def severidade(ident):
    reg = SEVERIDADES["registro"]
    itens = reg if isinstance(reg, list) else list(reg.values())
    for x in itens:
        if x.get("id") == ident:
            return x
    return None


class ContratoEVerificacaoCoincidem(unittest.TestCase):
    """A lista do código tem de ser a tabela do canon, ou a verificação mede
    outra coisa que não o contrato."""

    def test_as_obrigatorias_do_codigo_sao_as_da_tabela(self):
        tabela = METODOLOGIA[METODOLOGIA.index("| ID | Capacidade"):]
        tabela = tabela[:tabela.index("### O harness é superfície")]
        obrigatorias = set(re.findall(r"\*\*(CAP-[A-Z]+)\*\*\s*\|[^|]*\|\s*sim\s*\|",
                                      tabela))
        self.assertEqual(obrigatorias, set(cli.HARNESS_OBRIGATORIAS),
                         "a tabela da seção 0 e HARNESS_OBRIGATORIAS divergiram")

    def test_a_secao_existe_e_nomeia_as_duas_amplas(self):
        i = METODOLOGIA.index("### O harness é superfície")
        trecho = METODOLOGIA[i:i + 3000]
        self.assertIn("CAP-FS", trecho)
        self.assertIn("CAP-SHELL", trecho)
        self.assertIn("SEV-044", trecho)
        self.assertIn("SEV-045", trecho)

    def test_a_secao_cita_o_precedente_e_a_fonte(self):
        i = METODOLOGIA.index("### O harness é superfície")
        trecho = METODOLOGIA[i:i + 3000]
        self.assertIn("SEV-037", trecho)
        self.assertIn("core.hooksPath", trecho)
        self.assertIn("AML.T0112.000", trecho)

    def test_todo_campo_da_fronteira_e_documentado(self):
        i = METODOLOGIA.index("### O harness é superfície")
        trecho = METODOLOGIA[i:i + 3000]
        for campo in cli.FRONTEIRA_CAMPOS:
            self.assertIn(campo, trecho, f"{campo} não é documentado")


class SeveridadesDoHarness(unittest.TestCase):

    def test_as_duas_estao_no_registro_com_detector(self):
        for ident in ("SEV-044", "SEV-045"):
            s = severidade(ident)
            self.assertIsNotNone(s, ident)
            self.assertEqual(s["severidade"], "bloqueante")
            self.assertEqual(s["deteccao"], "automatica")
            self.assertIn("selfcheck", s["detectado_por"])

    def test_a_sev045_cita_o_precedente_que_a_gerou(self):
        self.assertIn("SEV-037", severidade("SEV-045")["origem"])


class ConferenciaDaFronteira(unittest.TestCase):
    """O detector, exercido sobre entradas boas e ruins."""

    def test_este_repositorio_declara_a_propria_fronteira(self):
        achados = cli._conferir_fronteira(PROJETO.get("harness", {}))
        self.assertEqual(achados, [], f"a TCA não cumpre a própria regra: {achados}")

    def test_controle_negativo_ausencia_total_e_sev044(self):
        achados = cli._conferir_fronteira({})
        self.assertEqual([s for s, _ in achados], ["SEV-044"])

    def test_controle_negativo_campo_faltando_e_sev044(self):
        parcial = {c: "x" for c in cli.FRONTEIRA_CAMPOS}
        parcial.pop("segredo_fora_do_alcance")
        parcial["aplicacao"] = [{"onde": "ci", "no_repositorio": True}]
        achados = cli._conferir_fronteira(parcial)
        self.assertIn("SEV-044", [s for s, _ in achados])

    def test_controle_negativo_aplicacao_so_local_e_sev045(self):
        """A propriedade central: fronteira só local não é fronteira."""
        so_local = {c: "x" for c in cli.FRONTEIRA_CAMPOS}
        so_local["aplicacao"] = [
            {"onde": "tca/git-hooks/pre-commit", "no_repositorio": False}]
        achados = cli._conferir_fronteira(so_local)
        self.assertIn("SEV-045", [s for s, _ in achados])

    def test_controle_positivo_um_ponto_no_repositorio_basta(self):
        """Senão a trava reprovaria toda declaração, e reprovar tudo é não
        discriminar nada."""
        valido = {c: "x" for c in cli.FRONTEIRA_CAMPOS}
        valido["aplicacao"] = [
            {"onde": "tca/git-hooks/pre-commit", "no_repositorio": False},
            {"onde": ".github/workflows/governance.yml", "no_repositorio": True},
        ]
        self.assertEqual(cli._conferir_fronteira(valido), [])

    def test_controle_negativo_ponto_sem_onde_e_sev044(self):
        vago = {c: "x" for c in cli.FRONTEIRA_CAMPOS}
        vago["aplicacao"] = [{"no_repositorio": True}]
        achados = cli._conferir_fronteira(vago)
        self.assertIn("SEV-044", [s for s, _ in achados])


class HonestidadeDaDeclaracao(unittest.TestCase):
    """Declaração que esconde o que não cobre é pior que ausência: ela dá a
    impressão de cobertura."""

    def test_o_que_nao_conta_diz_por_que_nao_conta(self):
        for a in PROJETO["harness"]["aplicacao"]:
            if a.get("no_repositorio") is not True:
                self.assertTrue(
                    a.get("_por_que_nao_conta", "").strip(),
                    f"{a.get('onde')} não conta e não diz por quê")

    def test_a_guarda_de_evidencia_existe_no_ci(self):
        """A §11 afirmava que a guarda roda em pre-commit E em CI. Só o hook
        local existia, e o eixo C encontrou isso ao exigir que a fronteira
        declarasse onde é imposta."""
        ci = (RAIZ / ".github/workflows/governance.yml").read_text(encoding="utf-8")
        self.assertIn("higiene_de_evidencia.py", ci,
                      "a afirmação do ARQUITETURA.md §11 continua falsa")

    def test_a_suite_declarada_e_a_suite_inteira(self):
        """`comandos.testes` nomeava um arquivo e a suíte tem quinze.

        360 dos 516 testes — toda trava dos eixos A, B e C, dos três pares e da
        `DIVIDA-TCA-002` — não entravam na contagem do `selfcheck` nem do
        `metrics`. A declaração media 30% do que existia e dizia ser a suíte.

        A trava cobra **descoberta**, não lista: lista escrita à mão envelhece
        uma vez por arquivo novo, e foi assim que isto aconteceu.
        """
        cmd = PROJETO["comandos"]["testes"]
        self.assertIn("discover", cmd, "a suíte declarada voltou a ser uma lista")
        arquivos = sorted((RAIZ / "tca/tests").glob("test_*.py"))
        self.assertGreater(len(arquivos), 10, f"só {len(arquivos)} arquivos?")
        for arq in arquivos:
            self.assertNotIn(arq.name, cmd,
                             f"{arq.name} nomeado à mão em comandos.testes")

    def test_o_ci_roda_a_suite_inteira(self):
        """O passo de CI rodava `test_tca.py` e só ele. Verificação que não
        executa é indistinguível de verificação que passa — é a razão declarada
        do `tca selfcheck` existir, aplicada ao próprio CI."""
        ci = (RAIZ / ".github/workflows/governance.yml").read_text(encoding="utf-8")
        self.assertIn("unittest discover", ci,
                      "o CI voltou a rodar um arquivo só")

    def test_controle_negativo_a_descoberta_encontra_todos_os_arquivos(self):
        """Se o padrão não casasse com nada, `discover` passaria com zero
        testes e a trava acima aprovaria uma suíte vazia."""
        import unittest as _u
        suite = _u.TestLoader().discover(str(RAIZ / "tca/tests"), pattern="test_*.py",
                                         top_level_dir=str(RAIZ / "tca/tests"))
        self.assertGreater(suite.countTestCases(), 400,
                           f"a descoberta achou {suite.countTestCases()} testes")

    def test_a_aplicacao_no_repositorio_aponta_arquivo_que_existe(self):
        for a in PROJETO["harness"]["aplicacao"]:
            if a.get("no_repositorio") is True:
                caminho = RAIZ / a["onde"]
                self.assertTrue(caminho.exists(),
                                f"{a['onde']} declarado e inexistente")


if __name__ == "__main__":
    unittest.main(verbosity=2)
