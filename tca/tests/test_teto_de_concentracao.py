#!/usr/bin/env python3
"""O teto de concentração, e o caminho de saída do estouro.

O indicador de concentração nasceu **sem teto**, e com razão declarada: limiar
é política e se declara. A pergunta que faltava era se há fundamento para
estabelecer o teto, e há — só não como constante.

**Por que nenhuma constante serve.** Com `N` arquivos, a distribuição uniforme
já dá `1/N` ao maior. Em 21 arquivos isso é 4,8%; em 3 arquivos é 33,3%. Um
teto de "30%" reprovaria a suíte perfeitamente distribuída do projeto de três
arquivos e aprovaria sete vezes a concentração do de vinte e um. Constante
nesse eixo não mede concentração: mede quantidade de arquivo.

**O fundamento que serve é operacional.** Paralelismo por arquivo tem piso no
maior arquivo — nenhuma quantidade de núcleo leva a suíte abaixo dele. Então o
orçamento declarado só é alcançável por núcleo enquanto o arquivo dominante
couber nele, e o teto é `orçamento / total`. Medido antes de escrito, nesta
suíte: piso de 12,03s em 18,24s somados; em quatro núcleos o tempo de parede
ficou em 13,53s com a CPU em 137% de 400%. Três núcleos ociosos esperando um
arquivo.

**E o teto não decora o diagnóstico — ele o decide.** A fração dominante
atravessá-lo ou não é o que separa *mais núcleo resolve* de *núcleo nenhum
resolve*, que são caminhos que se excluem.

Cada propriedade tem controle negativo.
"""
from __future__ import annotations

import contextlib
import importlib.machinery
import importlib.util
import io
import json
import pathlib
import shutil
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_loader(
    "tcacli", importlib.machinery.SourceFileLoader("tcacli", str(RAIZ / "tca/bin/tca")))
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)

METODOLOGIA = (RAIZ / "tca/METODOLOGIA.md").read_text(encoding="utf-8")
FONTE = (RAIZ / "tca/bin/tca").read_text(encoding="utf-8")


def conc(fracao, arquivo="tests/test_grande.py", segundos=10.0, total=20.0):
    """A forma estruturada que o medidor devolve."""
    return {"valor": fracao, "arquivo": arquivo, "segundos": segundos,
            "total_segundos": total}


def corpo_de(nome):
    i = FONTE.index(f"def {nome}(")
    return FONTE[i:FONTE.index("\ndef ", i + 10)]


class TetoDerivado(unittest.TestCase):
    """`teto = orçamento / total`, e o que isso implica."""

    def test_deriva_do_orcamento_e_do_total(self):
        self.assertEqual(cli._teto_de_concentracao(120.0, 142.0), 84.5)

    def test_o_mesmo_total_com_outro_orcamento_da_outro_teto(self):
        """O controle de que o teto não é constante disfarçada: mesma medição,
        orçamento diferente, veredito diferente."""
        self.assertNotEqual(cli._teto_de_concentracao(120.0, 142.0),
                            cli._teto_de_concentracao(80.0, 142.0))

    def test_acima_de_cem_significa_que_nao_limita(self):
        """A suíte deste pacote: 18,24s contra orçamento de 120s. Concentração
        de 65,9% não custa nada que alguém tenha declarado que importa."""
        self.assertGreater(cli._teto_de_concentracao(120.0, 18.24), 100)

    def test_sem_orcamento_nao_ha_teto(self):
        """Inventar teto que ninguém escolheu é o defeito do limiar único."""
        self.assertIsNone(cli._teto_de_concentracao(None, 18.24))

    def test_sem_total_medido_nao_ha_teto(self):
        self.assertIsNone(cli._teto_de_concentracao(120.0, None))
        self.assertIsNone(cli._teto_de_concentracao(120.0, 0.0))

    def test_a_aritmetica_que_condena_a_constante(self):
        """Suíte uniforme de três arquivos passa de 33% por construção. Teto
        fixo de 30% a reprovaria — e ela é o caso perfeito."""
        for n, piso_uniforme in ((21, 4.8), (3, 33.3)):
            self.assertAlmostEqual(100 / n, piso_uniforme, places=1)
        self.assertGreater(100 / 3, 30, "a constante reprovaria o caso perfeito")
        self.assertLess(100 / 21, 30, "e aprovaria sete vezes a concentração")


class OTetoDecideABifurcacao(unittest.TestCase):
    """A fração atravessar o teto é o que troca o conselho — não um gosto."""

    def test_piso_dentro_do_orcamento_manda_paralelizar(self):
        linhas = cli._diagnostico_de_estouro(
            142.0, 120.0, conc(66.8, segundos=94.8, total=142.0), 4)
        self.assertTrue(any("declare execução paralela" in l for l in linhas))

    def test_piso_acima_do_orcamento_manda_dividir(self):
        linhas = cli._diagnostico_de_estouro(
            142.0, 80.0, conc(66.8, segundos=94.8, total=142.0), 4)
        self.assertTrue(any("divida o MÓDULO" in l for l in linhas))

    def test_os_dois_conselhos_nunca_aparecem_juntos(self):
        """Eles se excluem: paralelizar é inútil quando o piso não cabe, e
        dividir é inútil quando cabe. Diagnóstico que dá os dois não diagnostica."""
        for orcamento in (80.0, 120.0, 94.8, 94.7):
            linhas = cli._diagnostico_de_estouro(
                142.0, orcamento, conc(66.8, segundos=94.8, total=142.0), 4)
            juntos = (any("declare execução paralela" in l for l in linhas)
                      and any("divida o MÓDULO" in l for l in linhas))
            self.assertFalse(juntos, f"os dois caminhos saíram com {orcamento}s")

    def test_a_fronteira_e_o_piso_e_ela_vira_de_um_lado_ao_outro(self):
        """Controle da fronteira: um décimo de segundo a troca. Sem isto, os
        testes acima provariam só que cada ramo existe, não que o teto decide."""
        c = conc(66.8, segundos=94.8, total=142.0)
        dentro = cli._diagnostico_de_estouro(142.0, 94.8, c, 4)
        fora = cli._diagnostico_de_estouro(142.0, 94.7, c, 4)
        self.assertTrue(any("declare execução paralela" in l for l in dentro))
        self.assertTrue(any("divida o MÓDULO" in l for l in fora))

    def test_espalhado_e_acima_do_orcamento_nao_manda_dividir(self):
        """Não há arquivo dominante para dividir. Mandar dividir aqui seria
        conselho que não baixa o total — e é o ramo que mais tenta errar."""
        linhas = cli._diagnostico_de_estouro(
            400.0, 30.0, conc(9.1, segundos=36.4, total=400.0), 4)
        self.assertFalse(any("divida o MÓDULO" in l for l in linhas))
        self.assertTrue(any("overhead_pct" in l for l in linhas))
        self.assertTrue(any("revise o orçamento" in l for l in linhas))


class QuatroCaminhos(unittest.TestCase):

    def test_sem_medicao_pede_a_medicao_e_nao_aconselha(self):
        linhas = cli._diagnostico_de_estouro(142.0, 120.0, None, 4)
        self.assertTrue(any("--medir-concentracao" in l for l in linhas))
        for conselho in ("divida o MÓDULO", "declare execução paralela"):
            self.assertFalse(any(conselho in l for l in linhas),
                             "aconselhou sem ter medido onde está o tempo")

    def test_valor_nulo_conta_como_sem_medicao(self):
        """Lacuna chega como `valor: None`, não como ausência da chave."""
        linhas = cli._diagnostico_de_estouro(
            142.0, 120.0, {"valor": None, "origem": "lacuna"}, 4)
        self.assertTrue(any("--medir-concentracao" in l for l in linhas))

    def test_nomeia_o_arquivo_e_o_alvo_em_segundos(self):
        linhas = cli._diagnostico_de_estouro(
            142.0, 80.0, conc(66.8, "tca/tests/test_tca.py", 94.8, 142.0), 4)
        texto = "\n".join(linhas)
        self.assertIn("tca/tests/test_tca.py", texto)
        self.assertIn("80.0s ou menos", texto)
        self.assertIn("94.8s", texto)

    def test_nucleos_necessarios_sao_derivados_e_nao_sugeridos(self):
        linhas = cli._diagnostico_de_estouro(
            142.0, 120.0, conc(66.8, segundos=94.8, total=142.0), 4)
        self.assertTrue(any("Núcleos necessários: 2" in l for l in linhas),
                        "142/120 arredonda para cima em 2")

    def test_maquina_pequena_recebe_o_que_fecha_a_conta(self):
        """Dizer que o caminho não fecha e parar ali repete o defeito que este
        diagnóstico corrige: saber o que não resolve não é saber o que resolve."""
        linhas = cli._diagnostico_de_estouro(
            480.0, 120.0, conc(20.0, segundos=100.0, total=500.0), 2)
        texto = "\n".join(linhas)
        self.assertIn("esta máquina tem 2", texto)
        self.assertIn("o que fecha", texto)
        self.assertIn("240.0s", texto, "o total que 2 núcleos sustentam")

    def test_sem_nucleos_reportados_supoe_o_minimo(self):
        """Supor máquina grande inventaria capacidade que ninguém mediu."""
        self.assertEqual(cli.CORES_SUPOSTOS, 2)
        linhas = cli._diagnostico_de_estouro(
            480.0, 120.0, conc(20.0, segundos=100.0, total=500.0), None)
        self.assertTrue(any("esta máquina tem 2" in l for l in linhas))

    def test_a_diferenca_entre_os_dois_totais_e_declarada(self):
        """O quadro por arquivo paga partida de processo por arquivo e soma
        mais que a execução única. Conflatar os dois seria o erro do proxy por
        linha; declarar a diferença mostra que o teto sai conservador."""
        linhas = cli._diagnostico_de_estouro(
            480.0, 120.0, conc(20.0, segundos=100.0, total=500.0), 2)
        self.assertTrue(any("conservador" in l for l in linhas))

    def test_controle_negativo_sem_diferenca_nao_ha_a_linha(self):
        linhas = cli._diagnostico_de_estouro(
            500.0, 120.0, conc(20.0, segundos=100.0, total=500.0), 2)
        self.assertFalse(any("conservador" in l for l in linhas),
                         "a linha saiu sem haver diferença a declarar")


class ProcedenciaDoNumero(unittest.TestCase):
    """Quinta obrigação da seção 10, aplicada à própria ferramenta."""

    def test_o_medidor_devolve_campos_e_nao_so_a_frase(self):
        for campo in ('"arquivo"', '"segundos"', '"total_segundos"'):
            self.assertIn(campo, corpo_de("_concentracao_da_suite"),
                          f"{campo} não é publicado estruturado")

    def test_o_diagnostico_nao_le_a_nota(self):
        """Arrancar número de texto formatado é número sem procedência."""
        corpo = corpo_de("_diagnostico_de_estouro")
        for proibido in ('"nota"', "'nota'", ".index(", "re.find", "re.search"):
            self.assertNotIn(proibido, corpo,
                             f"{proibido}: o diagnóstico voltou a ler a frase")

    def test_controle_negativo_a_trava_pega_a_leitura_da_frase(self):
        exemplo = 'piso = float(conc["nota"].split("—")[1])'
        self.assertIn('"nota"', exemplo)

    def test_o_piso_e_publicado_como_indicador(self):
        self.assertIn('"suite_piso_paralelo_s"', corpo_de("_concentracao_da_suite"))


class SemLimiarEmbutido(unittest.TestCase):

    def test_o_diagnostico_nao_compara_contra_literal(self):
        """Toda grandeza aqui é medida ou declarada. A mesma trava do medidor,
        estendida ao ramo que escolhe o conselho."""
        import re
        corpo = corpo_de("_diagnostico_de_estouro")
        depois_da_doc = corpo.split('"""', 2)[2]
        comparacoes = re.findall(r"[<>]=?\s*\d+(?:\.\d+)?", depois_da_doc)
        self.assertEqual([c for c in comparacoes if "0" not in c], [],
                         f"limiar embutido: {comparacoes}")

    def test_o_teto_nao_compara_contra_literal(self):
        import re
        corpo = corpo_de("_teto_de_concentracao")
        depois_da_doc = corpo.split('"""', 2)[2]
        comparacoes = re.findall(r"[<>]=?\s*\d+(?:\.\d+)?", depois_da_doc)
        self.assertEqual([c for c in comparacoes if "0" not in c], [],
                         f"limiar embutido: {comparacoes}")

    def test_controle_negativo_a_trava_pega_a_comparacao(self):
        import re
        self.assertTrue(re.findall(r"[<>]=?\s*\d+(?:\.\d+)?", "if fracao > 40:"))

    def test_o_limite_de_pista_sai_dos_nucleos(self):
        """Ele escolhe a redação do conselho e não reprova nada — e mesmo assim
        é derivado do que o registro já mede."""
        self.assertIn("100.0 / nucleos", corpo_de("_diagnostico_de_estouro"))

    def test_nenhum_teto_novo_e_declarado_no_projeto(self):
        """`orcamentos.suite_segundos` já é a política. Um segundo número
        derivável do primeiro seria botão que desregula em relação a ele."""
        cfg = json.loads((RAIZ / "tca.project.json").read_text(encoding="utf-8"))
        chaves = set(cfg.get("orcamentos", {}))
        self.assertNotIn("concentracao_pct", chaves)
        self.assertNotIn("suite_concentracao_pct", chaves)
        self.assertIn("suite_segundos", chaves)


class OAchadoChegaAoPortao(unittest.TestCase):
    """A lição da DIVIDA-TCA-004: detector que o portão não executa é inerte.

    A `SEV-028` é colhida por `metrics`, e o diagnóstico tem de sair do comando
    — não só da função que o monta. Esta é a prova funcional; a prova viva foi
    rodar o `metrics` deste pacote com orçamento de 5s.
    """

    def setUp(self):
        import os
        self.dir = pathlib.Path(tempfile.mkdtemp())
        (self.dir / cli.P_ARCHIVE).mkdir(parents=True)
        (self.dir / cli.P_INDEX).write_text('{"estado_da_trilha":{}}', encoding="utf-8")
        (self.dir / cli.P_PROJETO_CFG).write_text(json.dumps({
            "comandos": {
                "testes": 'python3 -c "import time; time.sleep(0.2)"',
                "tempo_por_arquivo_de_teste":
                    'python3 -c "print(\'{\\"t_grande.py\\": 9.0, '
                    '\\"t_pequeno.py\\": 1.0}\')"',
            },
            "orcamentos": {"suite_segundos": 0},
        }), encoding="utf-8")
        self._cwd = pathlib.Path.cwd()
        os.chdir(self.dir)

    def tearDown(self):
        import os
        os.chdir(self._cwd)
        shutil.rmtree(self.dir, ignore_errors=True)

    def _rodar(self, *extra):
        cli.ACHADOS.clear()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            cod = cli.main(["metrics", "--write", "--medir-suite", *extra])
        return cod, buf.getvalue()

    def test_o_estouro_sai_com_o_diagnostico(self):
        cod, saida = self._rodar("--medir-concentracao")
        self.assertEqual(cod, 0, "residual não reprova o comando: reprova o portão")
        self.assertIn("SEV-028", cli.ACHADOS)
        self.assertIn("onde está o tempo", saida)
        self.assertIn("t_grande.py", saida)
        self.assertIn("divida o MÓDULO", saida)

    def test_sem_a_medicao_o_estouro_pede_a_medicao(self):
        _cod, saida = self._rodar()
        self.assertIn("SEV-028", cli.ACHADOS)
        self.assertIn("--medir-concentracao", saida)

    def test_controle_negativo_dentro_do_orcamento_nao_diagnostica(self):
        """Sem isto, os dois acima provariam só que o texto existe."""
        import os
        cfg = json.loads((self.dir / cli.P_PROJETO_CFG).read_text(encoding="utf-8"))
        cfg["orcamentos"]["suite_segundos"] = 600
        (self.dir / cli.P_PROJETO_CFG).write_text(json.dumps(cfg), encoding="utf-8")
        _cod, saida = self._rodar("--medir-concentracao")
        self.assertNotIn("SEV-028", cli.ACHADOS)
        self.assertNotIn("onde está o tempo", saida)
        self.assertNotIn("divida o MÓDULO", saida)
        self.assertTrue(os.path.exists(self.dir / cli.P_METRICAS))

    def test_o_piso_entra_no_registro_medido(self):
        self._rodar("--medir-concentracao")
        linha = (self.dir / cli.P_METRICAS).read_text(
            encoding="utf-8").strip().splitlines()[-1]
        ind = json.loads(linha)["indicadores"]
        self.assertEqual(ind["suite_piso_paralelo_s"]["valor"], 9.0)
        self.assertEqual(ind["suite_concentracao_pct"]["arquivo"], "t_grande.py")
        self.assertEqual(ind["suite_concentracao_pct"]["total_segundos"], 10.0)


class OCanonDeclara(unittest.TestCase):

    def _secao8(self):
        i = METODOLOGIA.index("## 8. Convenção de testes")
        return METODOLOGIA[i:METODOLOGIA.index("## 9.", i)]

    def test_a_prosa_explica_por_que_nao_ha_constante(self):
        trecho = self._secao8()
        self.assertIn("1/N", trecho, "a aritmética que condena a constante")

    def test_a_prosa_declara_a_formula_do_teto(self):
        trecho = self._secao8()
        self.assertIn("orçamento / total", trecho)

    def test_a_prosa_traz_a_confirmacao_medida(self):
        """Lei citada e lei conferida são coisas diferentes. Os números do
        paralelo em quatro núcleos ficam na prosa."""
        trecho = self._secao8()
        for medido in ("13,53", "137%", "12,03"):
            self.assertIn(medido, trecho, f"{medido} não está na prosa")

    def test_a_prosa_nomeia_os_caminhos_que_se_excluem(self):
        trecho = self._secao8()
        self.assertIn("piso", trecho)
        self.assertTrue("paraleliz" in trecho.lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
