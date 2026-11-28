#!/usr/bin/env python3
"""Portão assinado por Micro Spec, e custo por MS declarado.

Dois achados que a medição deixou à vista:

- **23 portões avaliados e nunca fechados por nome** no histórico, com as 22
  Micro Specs fechando de todo modo. A seção 1 declara o gate humano "único
  antes de escrever código em todo perfil" e `close-ms` conferia o formato do
  ID, a idempotência e a reabertura — portão nenhum. O ritual existia e não
  estava em uso;
- **`token_por_ms` como lacuna**, com a justificativa de que "o harness não
  expõe consumo ao processo". Verdade para o processo, não para quem conduz: o
  número está na tela de quem executou, e a TCA já tem o contrato para receber
  número declarado — é o do `--testes`.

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
    """Projeto derivado mínimo, com um perfil de verdade copiado do template."""

    PERFIL = "standard"

    def setUp(self):
        import os
        cli.ACHADOS.clear()
        self._cwd = pathlib.Path.cwd()
        self.dir = pathlib.Path(tempfile.mkdtemp())
        (self.dir / cli.P_ARCHIVE).mkdir(parents=True)
        (self.dir / "profiles").mkdir()
        (self.dir / "context").mkdir(exist_ok=True)
        shutil.copy(RAIZ / f"profiles/{self.PERFIL}.json",
                    self.dir / f"profiles/{self.PERFIL}.json")
        (self.dir / cli.P_INDEX).write_text(json.dumps({
            "estado_da_trilha": {"perfil": self.PERFIL, "micro_spec_ativa": None,
                                 "ultima_micro_spec_concluida": "MS-007"},
            "_archive": {"keys": ["ms007"]}}), encoding="utf-8")
        (self.dir / cli.P_CTX).write_text("**MS ativa:** —\n", encoding="utf-8")
        (self.dir / "tca.project.json").write_text("{}", encoding="utf-8")
        (self.dir / "tca.signatarios.json").write_text(
            json.dumps({"padrao": ["Diego Alvarez"], "portoes": {}}), encoding="utf-8")
        os.chdir(self.dir)

    def tearDown(self):
        import os
        os.chdir(self._cwd)
        shutil.rmtree(self.dir, ignore_errors=True)

    def archive(self, ms="ms007", **extra):
        (self.dir / cli.P_ARCHIVE / f"{ms}.json").write_text(json.dumps({
            "ms": f"MS-{ms[2:]}", "titulo": "X", "data_conclusao": "2026-11-28",
            "fase": "COMMIT", "tca": "2.24.3", "contexto_ativo": "x", **extra}),
            encoding="utf-8")

    def sem_perfil(self):
        """Simula projeto que vendorizou TCA anterior: o perfil não declara."""
        f = self.dir / f"profiles/{self.PERFIL}.json"
        d = json.loads(f.read_text(encoding="utf-8"))
        d.pop("portao_por_ms", None)
        f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")


class PortaoPorMs(Projeto):

    def test_ms_fechada_sem_portao_assinado_reprova(self):
        self.archive()
        cli.ACHADOS.clear()
        self.assertEqual(cli.main(["verify"]), 1)
        self.assertIn("SEV-001", cli.ACHADOS)

    def test_controle_positivo_com_portao_assinado_para_a_ms_passa(self):
        self.archive()
        cli.main(["gate", "--portao", "MS-007", "--ms", "MS-007",
                  "--assinar", "Diego Alvarez"])
        cli.ACHADOS.clear()
        self.assertEqual(cli.main(["verify"]), 0)
        self.assertNotIn("SEV-001", cli.ACHADOS)

    def test_portao_assinado_de_OUTRA_ms_nao_serve(self):
        """A propriedade que o `--ms` existe para tornar verificável: antes
        dele o registro não se ligava a MS nenhuma, e qualquer portão fechado
        em qualquer momento 'cobria' todas."""
        self.archive()
        cli.main(["gate", "--portao", "MS-999", "--ms", "MS-999",
                  "--assinar", "Diego Alvarez"])
        cli.ACHADOS.clear()
        self.assertEqual(cli.main(["verify"]), 1)
        self.assertIn("SEV-001", cli.ACHADOS)

    def test_portao_sem_signatario_nao_serve(self):
        """Autorização sem pessoa identificada é a SEV-032. Aceitar portão não
        assinado aqui devolveria o buraco que a 2.20.1 fechou."""
        self.archive()
        cli.main(["gate", "--portao", "MS-007", "--ms", "MS-007"])
        cli.ACHADOS.clear()
        self.assertEqual(cli.main(["verify"]), 1)
        self.assertIn("SEV-001", cli.ACHADOS)

    def test_condicionado_fecha_o_portao(self):
        """Pendência acompanhada com responsável nomeado fecha. Tratar o
        CONDICIONADO como não fechamento apagaria a distinção que o registro de
        severidade existe para fazer."""
        self.archive()
        cli.main(["gate", "--portao", "MS-007", "--ms", "MS-007",
                  "--assinar", "Diego Alvarez", "--achados", "SEV-020",
                  "--pendencia", "SEV-020=Diego Alvarez"])
        cli.ACHADOS.clear()
        self.assertEqual(cli.main(["verify"]), 0)

    def test_controle_negativo_perfil_sem_o_campo_nao_e_reprovado(self):
        """A regra não é retroativa, e isso é por construção: projeto que
        vendorizou TCA anterior não tem `portao_por_ms` nos seus profiles."""
        self.archive()
        self.sem_perfil()
        cli.ACHADOS.clear()
        self.assertEqual(cli.main(["verify"]), 0)
        self.assertNotIn("SEV-001", cli.ACHADOS)

    def test_os_cinco_perfis_do_template_declaram(self):
        import glob
        for f in sorted(glob.glob(str(RAIZ / "profiles/*.json"))):
            d = json.loads(pathlib.Path(f).read_text(encoding="utf-8"))
            self.assertTrue(d.get("portao_por_ms"),
                            f"{d['perfil']} não declara portao_por_ms")
            self.assertTrue(str(d.get("_portao_por_ms", "")).strip(),
                            f"{d['perfil']} declara sem dizer por quê")

    def test_o_registro_do_portao_guarda_a_ms(self):
        self.archive()
        cli.main(["gate", "--portao", "P", "--ms", "ms-007",
                  "--assinar", "Diego Alvarez"])
        registros = [json.loads(l) for l in
                     (self.dir / cli.P_EXEC).read_text(encoding="utf-8").splitlines()]
        gates = [r for r in registros if r["comando"] == "gate"]
        self.assertEqual(gates[-1]["detalhes"]["ms"], "MS-007",
                         "o MS-ID tem de ser normalizado em maiúscula")

    def test_a_verificacao_vive_em_comando_colhivel(self):
        """`close-ms` não é colhido por `--de`. Detector ali seria declaração
        inerte, que é o que a DIVIDA-TCA-004 mediu em dez verbetes."""
        import re
        fonte = (RAIZ / "tca/bin/tca").read_text(encoding="utf-8")
        bruto = re.search(r"VERIFICACOES = \(([^)]*)\)", fonte).group(1)
        colhiveis = {c.strip().strip('"') for c in bruto.replace("\n", " ").split(",")}
        self.assertIn("verify", colhiveis)
        self.assertNotIn("close-ms", colhiveis)
        # `index("def cmd_verify")` casa com `cmd_verify_self` primeiro — o
        # prefixo compartilhado é armadilha, e a assinatura inteira resolve.
        i = fonte.index("def cmd_verify(args)")
        corpo = fonte[i:fonte.index("\ndef ", i + 10)]
        self.assertTrue("_ms_sem_portao_assinado" in corpo,
                        "a conferência saiu do comando que o portão colhe")


class CustoPorMs(Projeto):

    def test_consumo_declarado_vira_indicador(self):
        self.archive(tokens=120000)
        self.archive("ms008", tokens=80000)
        d = cli._token_por_ms(self.dir)
        self.assertEqual(d["token_por_ms_mediana"]["valor"], 100000)
        self.assertEqual(d["token_por_ms_mediana"]["origem"], "declarado:fechamento")
        self.assertIn("2/2", d["token_por_ms_mediana"]["cobertura"])

    def test_cobertura_parcial_e_declarada(self):
        """Metade das MS sem consumo não invalida o indicador — mas quem lê
        precisa saber sobre quantas ele foi calculado."""
        self.archive(tokens=120000)
        self.archive("ms008")
        self.assertIn("1/2", cli._token_por_ms(self.dir)["token_por_ms_mediana"]["cobertura"])

    def test_controle_negativo_nenhuma_declaracao_e_lacuna_com_contagem(self):
        self.archive()
        d = cli._token_por_ms(self.dir)
        self.assertIn("_lacuna", d)
        self.assertIn("nenhuma das 1", d["_lacuna"])

    def test_controle_negativo_sem_archive_e_lacuna(self):
        self.assertIn("_lacuna", cli._token_por_ms(self.dir))

    def test_valor_nao_inteiro_e_ignorado(self):
        """Consumo declarado como texto não é número: aceitar produziria
        mediana de string."""
        self.archive(tokens="muito")
        self.assertIn("_lacuna", cli._token_por_ms(self.dir))

    def test_close_ms_grava_o_consumo(self):
        (self.dir / cli.P_CTX).write_text(
            "**Fase atual:** COMMIT\n**MS ativa:** MS-012 — Y\n"
            "**Arquivos a criar/modificar:** —\n", encoding="utf-8")
        self.assertEqual(
            cli.main(["close-ms", "MS-012", "--testes", "9", "--tokens", "54321"]), 0)
        d = json.loads((self.dir / cli.P_ARCHIVE / "ms012.json")
                       .read_text(encoding="utf-8"))
        self.assertEqual(d["tokens"], 54321)

    def test_a_tca_nao_le_arquivo_de_harness(self):
        """A seção 0 declara independência de harness. Medidor que depende do
        formato interno de um produto específico quebra a portabilidade que o
        resto do método sustenta."""
        import re
        fonte = (RAIZ / "tca/bin/tca").read_text(encoding="utf-8")
        i = fonte.index("def _token_por_ms")
        corpo = fonte[i:fonte.index("\ndef ", i + 10)]
        self.assertTrue("P_ARCHIVE" in corpo,
                        "o consumo tem de vir do archive da própria TCA")
        proibidos = re.findall(r"\.claude|\.codex|\.cursor|anthropic|openai", corpo,
                               re.IGNORECASE)
        self.assertEqual(proibidos, [], f"leitura de harness: {proibidos}")


class OCanonDeclaraOsDois(unittest.TestCase):

    def test_o_portao_por_ms_esta_na_prosa(self):
        self.assertTrue("portao_por_ms" in METODOLOGIA)
        self.assertTrue("tca gate --portao <nome> --ms MS-NNN --assinar <nome>"
                        in METODOLOGIA)

    def test_a_nao_retroatividade_esta_justificada(self):
        i = METODOLOGIA.index("### Fechar Micro Spec exige portão assinado")
        trecho = METODOLOGIA[i:i + 2600]
        self.assertIn("não é retroativa", trecho)
        self.assertIn("MS-000", trecho)

    def test_o_contrato_de_consumo_esta_na_prosa(self):
        self.assertTrue("--tokens <N>" in METODOLOGIA)
        i = METODOLOGIA.index("### Custo por Micro Spec")
        trecho = METODOLOGIA[i:i + 1800]
        self.assertIn("independência de harness", trecho)

    def test_controle_negativo_as_secoes_nao_sao_o_documento(self):
        i = METODOLOGIA.index("### Custo por Micro Spec")
        self.assertLess(len(METODOLOGIA[i:i + 1800]), len(METODOLOGIA) / 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
