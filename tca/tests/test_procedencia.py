#!/usr/bin/env python3
"""SEV-002 — a última linha da DIVIDA-TCA-002.

*Conteúdo metodológico sem âncora em fonte canônica* era bloqueante que nada
colhia. A medição foi dura: **28 de 34 entradas do catálogo não declaravam
proveniência nenhuma**. Capability e política são o que produz obrigação para o
projeto, e obrigação sem proveniência é regra que ninguém pode contestar nem
conferir — o ADR responde a ela de memória.

O detector faz duas conferências, e a segunda é a que dá dente à primeira: a
entrada declara `_fonte`, e toda âncora **interna** que ela cita resolve numa
seção que existe. Sem a segunda, `_fonte` seria campo de texto livre — que é o
defeito medido em `detectado_por` e registrado na `DIVIDA-TCA-004`.

Cada propriedade tem controle negativo.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import pathlib
import re
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parents[2]


def _mod(nome, caminho):
    spec = importlib.util.spec_from_loader(
        nome, importlib.machinery.SourceFileLoader(nome, str(RAIZ / caminho)))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cli = _mod("tcacli", "tca/bin/tca")
n = _mod("n", "tca/nucleo.py")

CAPABILITIES = json.loads((RAIZ / "tca/capabilities.json").read_text(encoding="utf-8"))
POLITICAS = json.loads((RAIZ / "tca/politicas.json").read_text(encoding="utf-8"))
SEVERIDADES = json.loads((RAIZ / "tca/severidades.json").read_text(encoding="utf-8"))


def entradas():
    for rotulo, src in (("capability", CAPABILITIES), ("política", POLITICAS)):
        for k, v in src.items():
            if not k.startswith("_"):
                yield rotulo, k, v


class TodaEntradaDeclaraProcedencia(unittest.TestCase):

    def test_nenhuma_entrada_do_catalogo_fica_sem_fonte(self):
        sem = [f"{r} {k}" for r, k, v in entradas()
               if not str(v.get("_fonte") or "").strip()]
        self.assertEqual(sem, [], f"sem âncora em fonte canônica: {sem}")

    def test_o_corpus_e_o_universo_inteiro_nao_uma_amostra(self):
        """Regra validada em parte do universo não é geral. O corpus do
        detector tem de ser o catálogo todo, e aqui se confere o tamanho."""
        total = len(list(entradas()))
        self.assertEqual(total, 35, f"o catálogo tem {total} entradas, não 35 — "
                                    "a contagem mudou e a trava precisa saber")

    def test_o_detector_aprova_este_repositorio(self):
        self.assertEqual(cli._conferir_procedencia(), [])

    def test_projeto_derivado_sem_copia_do_canon_nao_recebe_achado(self):
        """A trava do erro que este detector cometeu na primeira versão.

        A resolução olhava a raiz do PROJETO. Projeto derivado não carrega
        cópia de `ARQUITETURA.md` nem de `METODOLOGIA.md` — eles vivem no
        pacote — e recebia **33 bloqueantes falsos**. Proveniência do canon é
        propriedade do canon, e se resolve onde o canon vive.
        """
        import os
        anterior = pathlib.Path.cwd()
        vazio = pathlib.Path(tempfile.mkdtemp())
        try:
            os.chdir(vazio)
            self.assertEqual(cli._conferir_procedencia(), [],
                             "a resolução voltou a depender da raiz do projeto")
        finally:
            os.chdir(anterior)
            import shutil
            shutil.rmtree(vazio, ignore_errors=True)

    def test_os_documentos_sao_nomeados_relativos_ao_pacote(self):
        """Caminho com `tca/` na frente é o sintoma do erro anterior."""
        for doc, caminho in cli.DOCS_CANONICOS.items():
            self.assertNotIn("/", caminho, f"{doc} aponta fora do pacote")
            self.assertTrue((RAIZ / "tca" / caminho).exists(), caminho)


class AncoraInternaResolve(unittest.TestCase):
    """A conferência que impede `_fonte` de ser texto livre."""

    def test_a_varredura_encontra_as_ancoras_que_existem(self):
        """Se não encontrasse nenhuma, a resolução não mediria nada e o teste
        acima aprovaria por omissão."""
        total = sum(len(cli._ancoras_internas(str(v.get("_fonte") or "")))
                    for _r, _k, v in entradas())
        self.assertGreaterEqual(total, 25, f"varredura frouxa: {total} âncoras")

    def test_reconhece_as_formas_que_o_canon_usa(self):
        self.assertEqual(cli._ancoras_internas("ARQUITETURA.md secao 1-bis"),
                         [("ARQUITETURA.md", "1-bis")])
        self.assertEqual(cli._ancoras_internas("METODOLOGIA secao 7"),
                         [("METODOLOGIA", "7")])
        self.assertEqual(cli._ancoras_internas("ARQUITETURA.md seção 3-ter"),
                         [("ARQUITETURA.md", "3-ter")])

    def test_controle_negativo_norma_externa_nao_e_ancora_interna(self):
        """Norma externa fica declaradamente fora: validar nome de norma por
        varredura daria a impressão de conferir o que não se confere."""
        for texto in ("OWASP ASI07 — orçamento de consumo",
                      "MITRE ATLAS 2026.11, AML.T0024",
                      "SLSA v1.0, níveis de procedência",
                      "NIST SP 800-218A PS.3.2"):
            self.assertEqual(cli._ancoras_internas(texto), [], texto)

    def test_controle_negativo_secao_inexistente_reprova(self):
        """A propriedade central: âncora que não resolve é pior que ausência de
        fonte, porque dá a impressão de proveniência conferível.

        A troca é no PACOTE, não na raiz do projeto, porque é de lá que a
        resolução lê — e um teste que trocasse a raiz do projeto passaria sem
        exercer nada.
        """
        original = cli.DOCS_CANONICOS["ARQUITETURA.md"]
        try:
            cli.DOCS_CANONICOS["ARQUITETURA.md"] = "severidades.json"
            achados = cli._conferir_procedencia()
            self.assertTrue(achados, "âncora para seção inexistente passou")
            self.assertTrue(all(s == "SEV-002" for s, _ in achados))
            self.assertIn("não existe", achados[0][1])
        finally:
            cli.DOCS_CANONICOS["ARQUITETURA.md"] = original

    def test_controle_positivo_a_mesma_chamada_aprova_com_o_canon_real(self):
        """Senão o teste acima provaria apenas que a função sempre reprova."""
        self.assertEqual(cli._conferir_procedencia(), [])

    def test_entrada_sem_fonte_reprova(self):
        """O primeiro dos dois lados: ausência de campo."""
        catalogo = n.catalogo()
        original = cli._nucleo
        try:
            class Falso:
                PKG_DIR = n.PKG_DIR
                @staticmethod
                def catalogo():
                    d = dict(catalogo)
                    d["cache"] = dict(d["cache"], _fonte="   ")
                    return d
                politicas = staticmethod(n.politicas)
            cli._nucleo = lambda: Falso
            achados = cli._conferir_procedencia()
            self.assertIn(("SEV-002",
                           "capability cache não declara âncora em fonte canônica"),
                          achados)
        finally:
            cli._nucleo = original


class NumeroDeSecaoEIdentificador(unittest.TestCase):
    """Resolver âncora por número exige que o número seja único.

    Encontrado ao exercitar o detector: o `ARQUITETURA.md` tinha **duas seções
    numeradas 13**. Âncora ambígua resolve para a primeira e cita a outra sem
    que ninguém perceba.
    """

    def documentos(self):
        for doc, caminho in cli.DOCS_CANONICOS.items():
            yield doc, (RAIZ / "tca" / caminho).read_text(encoding="utf-8")

    def test_nenhum_documento_canonico_repete_numero_de_secao(self):
        for doc, texto in self.documentos():
            numeros = re.findall(r"^##\s+([0-9]+(?:-bis|-ter)?)[.\s]",
                                 texto, re.MULTILINE)
            repetidos = sorted({x for x in numeros if numeros.count(x) > 1})
            self.assertEqual(repetidos, [],
                             f"{doc} repete a numeração {repetidos}")

    def test_controle_negativo_a_varredura_enxerga_numeracao(self):
        for doc, texto in self.documentos():
            numeros = re.findall(r"^##\s+([0-9]+(?:-bis|-ter)?)[.\s]",
                                 texto, re.MULTILINE)
            self.assertGreaterEqual(len(numeros), 5, f"{doc}: {numeros}")


class ADividaFecha(unittest.TestCase):

    def test_a_sev002_tem_detector_e_escopo_declarado(self):
        s = next(x for x in SEVERIDADES["registro"] if x["id"] == "SEV-002")
        self.assertEqual(s["detectado_por"], "tca selfcheck")
        self.assertEqual(s["deteccao"], "automatica")
        self.assertEqual(s["severidade"], "bloqueante")
        self.assertTrue(s.get("_escopo_do_detector", "").strip())

    def test_nenhum_bloqueante_fica_sem_detector(self):
        """O fecho da DIVIDA-TCA-002. Dez em 2.20.0, zero agora."""
        orfas = sorted(x["id"] for x in SEVERIDADES["registro"]
                       if x["severidade"] == "bloqueante" and not x.get("detectado_por"))
        self.assertEqual(orfas, [], f"bloqueante sem detector: {orfas}")

    def test_controle_negativo_a_varredura_enxerga_bloqueantes(self):
        """Se o filtro não encontrasse bloqueante nenhum, o teste acima
        aprovaria um registro vazio."""
        bloqueantes = [x for x in SEVERIDADES["registro"]
                       if x["severidade"] == "bloqueante"]
        self.assertGreaterEqual(len(bloqueantes), 30, len(bloqueantes))

    def test_nenhuma_deteccao_segue_pendente(self):
        pendentes = sorted(x["id"] for x in SEVERIDADES["registro"]
                           if x.get("deteccao") == "automatica_pendente")
        self.assertEqual(pendentes, [], f"ainda pendente: {pendentes}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
