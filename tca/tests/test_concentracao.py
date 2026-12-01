#!/usr/bin/env python3
"""Concentração da suíte — o indicador que o espelhamento não entrega.

A seção 8 manda o teste espelhar o código, e a regra **funciona**: suíte
concentrada é o sintoma de código concentrado, não de teste mal escrito. O que
faltava era alguém olhar o sintoma. Nenhum indicador percebia que um arquivo
valia dois terços da suíte, e por isso nenhum projeto nascia sabendo isso de si.

Importa porque decide se `orcamentos.suite_segundos` é **alcançável por
paralelismo**: total alto com concentração alta não se resolve com mais núcleo.

E há um proxy que foi medido e **recusado**, o que vale registrar: contar
linhas por arquivo apontou 18,7% de concentração nesta suíte onde o tempo
aponta 66,8%. Erro de 3,5x, na direção de dizer que está tudo bem. Proxy que
erra para o lado confortável é pior que lacuna declarada.

Cada propriedade tem controle negativo.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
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


class Projeto(unittest.TestCase):
    """Projeto com um adaptador de cronometragem falso, escrito no teste."""

    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        (self.dir / "docs/ThronusSpec/03_Desenvolvimento").mkdir(parents=True)
        (self.dir / cli.P_INDEX).write_text(json.dumps({
            "estado_da_trilha": {"perfil": "standard"}, "_archive": {"keys": []}}),
            encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def adaptador(self, saida, exit_code=0):
        """Declara um comando que imprime `saida` e sai com `exit_code`."""
        script = self.dir / "falso.py"
        script.write_text(
            "import sys\n"
            f"print({saida!r})\n"
            f"raise SystemExit({exit_code})\n", encoding="utf-8")
        (self.dir / "tca.project.json").write_text(json.dumps(
            {"comandos": {"tempo_por_arquivo_de_teste": "python3 falso.py"}}),
            encoding="utf-8")

    def medir(self):
        return cli._concentracao_da_suite(self.dir, 60)


class OIndicador(Projeto):

    def test_reporta_a_fracao_do_arquivo_dominante(self):
        self.adaptador(json.dumps({"t_a.py": 12.0, "t_b.py": 4.0, "t_c.py": 4.0}))
        d = self.medir()
        self.assertEqual(d["suite_concentracao_pct"]["valor"], 60.0)
        self.assertEqual(d["suite_arquivos_medidos"]["valor"], 3)

    def test_nomeia_o_arquivo_dominante(self):
        """Fração sem o arquivo não é acionável: quem lê precisa saber onde
        mexer."""
        self.adaptador(json.dumps({"t_a.py": 12.0, "t_b.py": 4.0}))
        self.assertIn("t_a.py", self.medir()["suite_concentracao_pct"]["nota"])

    def test_controle_negativo_suite_distribuida_da_numero_baixo(self):
        """Se o indicador reportasse alto sempre, não discriminaria nada — e
        suíte bem distribuída é o estado que ele existe para reconhecer."""
        self.adaptador(json.dumps({f"t_{i}.py": 1.0 for i in range(20)}))
        self.assertEqual(self.medir()["suite_concentracao_pct"]["valor"], 5.0)

    def test_arquivo_unico_da_cem_por_cento(self):
        """Não é defeito do medidor: suíte de um arquivo é 100% concentrada,
        e dizer isso é mais útil que omitir."""
        self.adaptador(json.dumps({"t_unico.py": 3.0}))
        self.assertEqual(self.medir()["suite_concentracao_pct"]["valor"], 100.0)

    def test_nao_embute_limiar(self):
        """Limiar é política e se declara. Comparação contra literal dentro do
        medidor é limiar embutido — a mesma trava de `_ms_estacionadas`."""
        import re
        fonte = (RAIZ / "tca/bin/tca").read_text(encoding="utf-8")
        i = fonte.index("def _concentracao_da_suite")
        corpo = fonte[i:fonte.index("\ndef ", i + 10)]
        depois_da_doc = corpo.split('"""', 2)[2]
        comparacoes = re.findall(r"[<>]=?\s*\d+(?:\.\d+)?", depois_da_doc)
        self.assertEqual([c for c in comparacoes if "0" not in c], [],
                         f"limiar embutido: {comparacoes}")

    def test_controle_negativo_a_trava_do_limiar_pega_comparacao(self):
        import re
        self.assertTrue(re.findall(r"[<>]=?\s*\d+(?:\.\d+)?", "if pct > 40:"))


class SemDadoEhLacuna(Projeto):
    """Quatro caminhos de ausência, e nenhum deles aprova por omissão."""

    def test_sem_comando_declarado(self):
        (self.dir / "tca.project.json").write_text("{}", encoding="utf-8")
        d = self.medir()
        self.assertIn("_lacuna", d)
        self.assertIn("tempo_por_arquivo_de_teste", d["_lacuna"])

    def test_saida_que_nao_e_json(self):
        self.adaptador("isto nao e json")
        self.assertIsNone(self.medir()["suite_concentracao_pct"]["valor"])

    def test_adaptador_que_falha(self):
        self.adaptador(json.dumps({"t_a.py": 1.0}), exit_code=3)
        d = self.medir()
        self.assertIsNone(d["suite_concentracao_pct"]["valor"])
        self.assertIn("exit 3", d["suite_concentracao_pct"]["nota"])

    def test_tempos_zerados(self):
        """Suíte que mede zero não é suíte distribuída: é suíte não medida."""
        self.adaptador(json.dumps({"t_a.py": 0.0, "t_b.py": 0.0}))
        self.assertIsNone(self.medir()["suite_concentracao_pct"]["valor"])

    def test_controle_negativo_o_caminho_bom_nao_e_lacuna(self):
        self.adaptador(json.dumps({"t_a.py": 2.0, "t_b.py": 1.0}))
        self.assertNotIn("_lacuna", self.medir())


class OAdaptadorDestePacote(unittest.TestCase):
    """A TCA declara o seu, e serve de exemplo legível para quem escrever o seu."""

    def test_o_projeto_declara_o_comando(self):
        cfg = json.loads((RAIZ / "tca.project.json").read_text(encoding="utf-8"))
        self.assertIn("tempo_por_arquivo_de_teste", cfg["comandos"])

    def test_o_adaptador_existe_e_e_executavel(self):
        alvo = RAIZ / "tca/bin/tempo_por_arquivo.py"
        self.assertTrue(alvo.is_file())
        import os
        self.assertTrue(os.access(alvo, os.X_OK), "sem bit de execução")

    ADAPTADOR = RAIZ / "tca/bin/tempo_por_arquivo.py"

    def rodar(self, *args, ambiente=None):
        import os
        import subprocess
        import sys
        amb = {**os.environ, **(ambiente or {})}
        return subprocess.run([sys.executable, str(self.ADAPTADOR), *args],
                              capture_output=True, text=True, cwd=str(RAIZ),
                              env=amb, timeout=120)

    def test_o_adaptador_cumpre_o_contrato_de_saida(self):
        """Última linha com `{"<arquivo>": <segundos>}`. O contrato é do canon
        e vale para qualquer stack; a implementação é de cada projeto.

        Em diretório isolado, e não sobre a suíte real: rodar a suíte aqui faria
        este teste custar o tempo dela inteira, e foi assim que a primeira
        versão estourou o limite.
        """
        alvo = pathlib.Path(tempfile.mkdtemp())
        try:
            (alvo / "test_lento.py").write_text("import time\ntime.sleep(0.25)\n",
                                                encoding="utf-8")
            (alvo / "test_rapido.py").write_text("pass\n", encoding="utf-8")
            r = self.rodar(str(alvo))
            self.assertEqual(r.returncode, 0, r.stderr[-400:])
            d = json.loads(r.stdout.strip().splitlines()[-1])
            self.assertEqual(set(d), {"test_lento.py", "test_rapido.py"})
            self.assertGreater(d["test_lento.py"], d["test_rapido.py"],
                              "o adaptador não distingue arquivo lento de rápido")
        finally:
            shutil.rmtree(alvo, ignore_errors=True)

    def test_a_guarda_de_reentrancia_recusa_medicao_aninhada(self):
        """A suíte testa o adaptador, e o adaptador roda a suíte. Sem guarda,
        medir concentração dispara recursão — a primeira versão deste arquivo
        estourou o tempo limite exatamente assim.

        A guarda vive no adaptador, não no teste que a descobriu: qualquer
        projeto cujo adaptador execute a suíte e cuja suíte teste o adaptador
        cai no mesmo buraco.
        """
        alvo = pathlib.Path(tempfile.mkdtemp())
        try:
            (alvo / "test_x.py").write_text("pass\n", encoding="utf-8")
            r = self.rodar(str(alvo), ambiente={"TCA_MEDINDO_CONCENTRACAO": "1"})
            self.assertEqual(r.returncode, 0)
            self.assertEqual(json.loads(r.stdout.strip().splitlines()[-1]), {})
            self.assertIn("aninhada", r.stderr)
        finally:
            shutil.rmtree(alvo, ignore_errors=True)

    def test_controle_negativo_sem_a_marca_o_adaptador_mede(self):
        """Se ele devolvesse vazio sempre, a guarda acima não provaria nada."""
        alvo = pathlib.Path(tempfile.mkdtemp())
        try:
            (alvo / "test_x.py").write_text("pass\n", encoding="utf-8")
            r = self.rodar(str(alvo))
            self.assertEqual(set(json.loads(r.stdout.strip().splitlines()[-1])),
                             {"test_x.py"})
        finally:
            shutil.rmtree(alvo, ignore_errors=True)

    def test_a_marca_e_propagada_aos_filhos(self):
        """É o que fecha a recursão: o processo filho precisa VER a marca."""
        fonte = self.ADAPTADOR.read_text(encoding="utf-8")
        self.assertIn("env=ambiente", fonte)
        self.assertIn("MARCA: \"1\"", fonte)

    def test_a_recusa_do_proxy_por_linha_esta_registrada(self):
        """Medi os dois e o proxy errou 3,5x para o lado confortável. Recusa
        sem o número registrado volta como 'boa ideia' no próximo passe."""
        fonte = (RAIZ / "tca/bin/tempo_por_arquivo.py").read_text(encoding="utf-8")
        self.assertIn("18,7", fonte)
        self.assertIn("66,8", fonte)

    def test_o_medidor_nao_abre_arquivo_de_teste(self):
        """A trava do proxy recusado: contagem de linha não pode voltar por
        conveniência.

        A primeira versão desta trava procurava `splitlines`, e reprovou o
        `saida.strip().splitlines()[-1]` que lê a SAÍDA do adaptador. Medir a
        coisa errada é o defeito que este indicador inteiro existe para evitar,
        e a trava não podia repeti-lo: o que se proíbe é **abrir arquivo**.
        """
        fonte = (RAIZ / "tca/bin/tca").read_text(encoding="utf-8")
        i = fonte.index("def _concentracao_da_suite")
        corpo = fonte[i:fonte.index("\ndef ", i + 10)]
        for proibido in ("read_text", "open(", ".glob(", "st_size"):
            self.assertTrue(proibido not in corpo,
                            f"{proibido}: o medidor voltou a olhar arquivo "
                            "em vez de consumir o adaptador")

    def test_controle_negativo_a_trava_pega_leitura_de_arquivo(self):
        """Semeia o defeito: se a varredura não pegasse uma leitura, ela
        aprovaria o proxy por linha de volta."""
        amostra = 'n = len(p.read_text().splitlines())'
        self.assertTrue(any(x in amostra for x in ("read_text", "open(", ".glob(")))


class OCanonDeclara(unittest.TestCase):

    def test_a_secao_de_testes_declara_o_indicador(self):
        self.assertTrue("suite_concentracao_pct" in METODOLOGIA)
        self.assertTrue("tempo_por_arquivo_de_teste" in METODOLOGIA)

    def test_o_canon_explica_que_a_forma_da_suite_espelha_o_codigo(self):
        i = METODOLOGIA.index("## 8. Convenção de testes")
        trecho = METODOLOGIA[i:METODOLOGIA.index("## 9.", i)]
        self.assertTrue("espelha" in trecho.lower())
        self.assertTrue("66,8" in trecho, "o número medido não está na prosa")

    def test_o_canon_declara_que_o_limiar_e_politica(self):
        i = METODOLOGIA.index("## 8. Convenção de testes")
        trecho = METODOLOGIA[i:METODOLOGIA.index("## 9.", i)]
        self.assertTrue("política" in trecho,
                        "a prosa não diz que o limiar é política")


if __name__ == "__main__":
    unittest.main(verbosity=2)
