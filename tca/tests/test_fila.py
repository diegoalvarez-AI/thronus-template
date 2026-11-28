#!/usr/bin/env python3
"""Tempo de fila e MS estacionada — e o zero falso que eles expuseram.

Os dois indicadores estavam listados como **não instrumentáveis**, com a
justificativa de que "exige a triagem em classes, que ainda não existe". A
triagem é necessária para dizer **por que** a espera aconteceu. Não para medir
**que** ela aconteceu — e confundir as duas coisas deixou o indicador fora do
painel por versões.

Ao derivar contra o histórico real do `careflow`, três meses de trilha, apareceu
que o `custo por fase` publicado era falso:

- a versão anterior ordenava **todas** as marcações globalmente e tomava pares
  consecutivos, de modo que com duas Micro Specs intercaladas a "duração da
  fase" era o intervalo entre marcações de especificações diferentes;
- marcação feita em rajada no fechamento produzia intervalos de segundos, e a
  mediana saía `0.0` — **zero publicado é pior que lacuna declarada**, porque
  lacuna se lê e zero se cita;
- e um intervalo que atravessava o fechamento da MS era contado como fase: foi
  o que produziu uma "fase COMMIT de 80,5 h" quando a Micro Spec fechou em
  agosto e voltou a ser marcada em setembro.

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


class Trilha(unittest.TestCase):
    """Fixture: uma trilha de execução escrita à mão, instante por instante."""

    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        (self.dir / cli.P_EXEC).parent.mkdir(parents=True, exist_ok=True)
        self.linhas = []

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def reg(self, ts, comando, **detalhes):
        self.linhas.append(json.dumps(
            {"ts": f"2026-11-{ts}+00:00", "comando": comando,
             "resultado": "ok", "detalhes": detalhes}))
        (self.dir / cli.P_EXEC).write_text("\n".join(self.linhas) + "\n",
                                           encoding="utf-8")

    def portao(self, ts, nome, estado):
        self.reg(ts, "gate", portao=nome, estado=estado)


class TempoDeFilaDePortao(Trilha):

    def test_espera_do_nao_atendido_ao_atendido(self):
        self.portao("01T10:00:00", "COMMIT", "NAO_ATENDIDO")
        self.portao("01T13:00:00", "COMMIT", "ATENDIDO")
        d = cli._tempo_de_fila(self.dir)
        self.assertEqual(d["fila_portao_horas_mediana"]["valor"], 3.0)
        self.assertEqual(d["portoes_sem_reconciliacao"]["valor"], 0)

    def test_condicionado_tambem_abre_espera(self):
        """CONDICIONADO não é fechado: é pendência acompanhada, e o portão
        segue esperando o que a resolve."""
        self.portao("01T10:00:00", "PLAN", "CONDICIONADO")
        self.portao("01T11:30:00", "PLAN", "ATENDIDO")
        self.assertEqual(
            cli._tempo_de_fila(self.dir)["fila_portao_horas_mediana"]["valor"], 1.5)

    def test_portao_nunca_fechado_nao_entra_na_mediana(self):
        """A propriedade central. Somá-lo produziria fila fictícia maior que o
        projeto: no histórico real são 23 portões nesse estado, alguns de
        agosto, e a mediana viraria meses."""
        self.portao("01T10:00:00", "ms007", "NAO_ATENDIDO")
        self.portao("02T10:00:00", "COMMIT", "NAO_ATENDIDO")
        self.portao("02T11:00:00", "COMMIT", "ATENDIDO")
        d = cli._tempo_de_fila(self.dir)
        self.assertEqual(d["fila_portao_horas_mediana"]["valor"], 1.0)
        self.assertEqual(d["portoes_sem_reconciliacao"]["valor"], 1)
        self.assertIn("ms007", d["portoes_sem_reconciliacao"]["cobertura"])

    def test_portoes_diferentes_nao_se_cruzam(self):
        """Fechar PLAN não encerra a espera de COMMIT."""
        self.portao("01T10:00:00", "COMMIT", "NAO_ATENDIDO")
        self.portao("01T11:00:00", "PLAN", "ATENDIDO")
        d = cli._tempo_de_fila(self.dir)
        self.assertNotIn("fila_portao_horas_mediana", d)
        self.assertEqual(d["portoes_sem_reconciliacao"]["valor"], 1)

    def test_controle_negativo_sem_trilha_e_lacuna(self):
        vazio = pathlib.Path(tempfile.mkdtemp())
        try:
            self.assertIn("_lacuna", cli._tempo_de_fila(vazio))
        finally:
            shutil.rmtree(vazio, ignore_errors=True)

    def test_controle_negativo_sem_portao_nomeado_e_lacuna(self):
        """`tca gate` sem `--portao` é avaliação, não fechamento: não produz
        espera, e inventar uma seria medir o que não aconteceu."""
        self.reg("01T10:00:00", "gate", estado="ATENDIDO")
        self.assertIn("_lacuna", cli._tempo_de_fila(self.dir))

    def test_controle_negativo_apenas_atendidos_nao_inventa_espera(self):
        self.portao("01T10:00:00", "COMMIT", "ATENDIDO")
        self.portao("01T12:00:00", "COMMIT", "ATENDIDO")
        d = cli._tempo_de_fila(self.dir)
        self.assertNotIn("fila_portao_horas_mediana", d)
        self.assertEqual(d["portoes_sem_reconciliacao"]["valor"], 0)


class MsEstacionada(Trilha):

    def test_ms_com_marcacao_e_sem_fechamento_conta_como_aberta(self):
        self.reg("01T10:00:00", "fase", fase="SPEC", ms="MS-001")
        self.reg("05T10:00:00", "fase", fase="RED", ms="MS-002")
        self.reg("05T11:00:00", "close-ms", ms="MS-002")
        d = cli._ms_estacionadas(self.dir)
        self.assertEqual(d["ms_abertas"]["valor"], 1)
        self.assertIn("MS-001", d["ms_estacionada_horas_max"]["cobertura"])
        self.assertEqual(d["ms_estacionada_horas_max"]["valor"], 96.0)

    def test_controle_negativo_tudo_fechado_nao_reporta_estacionada(self):
        """No histórico real é exatamente este o caso — 22 de 22 fechadas —, e
        o indicador precisa dizer zero em vez de não dizer nada."""
        self.reg("01T10:00:00", "fase", fase="SPEC", ms="MS-001")
        self.reg("01T11:00:00", "close-ms", ms="MS-001")
        d = cli._ms_estacionadas(self.dir)
        self.assertEqual(d["ms_abertas"]["valor"], 0)
        self.assertNotIn("ms_estacionada_horas_max", d)

    def test_nao_inventa_limiar_de_estacionada(self):
        """Limiar é política e se declara. O medidor reporta contagem e idade;
        chamar de 'estacionada' a partir de N horas é decisão de quem conduz."""
        import re
        fonte = (RAIZ / "tca/bin/tca").read_text(encoding="utf-8")
        i = fonte.index("def _ms_estacionadas")
        corpo = fonte[i:fonte.index("\ndef ", i + 10)]
        self.assertIn("Limiar", corpo)
        # Limiar se reconhece por COMPARAÇÃO contra literal, não por qualquer
        # número no corpo: a primeira versão desta trava reprovava o 3600 da
        # conversão de segundos para horas, que não é limiar de nada.
        comparacoes = re.findall(r"[<>]=?\s*\d+(?:\.\d+)?", corpo)
        self.assertEqual(comparacoes, [],
                         f"comparação contra limiar embutido: {comparacoes}")

    def test_controle_negativo_a_trava_do_limiar_pega_comparacao(self):
        """Semeia o defeito: se a varredura não pegasse uma comparação, ela
        aprovaria qualquer limiar embutido."""
        import re
        amostra = "    if horas > 48:\n        pass\n"
        self.assertTrue(re.findall(r"[<>]=?\s*\d+(?:\.\d+)?", amostra))

    def test_controle_negativo_sem_marcacao_e_lacuna(self):
        self.reg("01T10:00:00", "verify")
        self.assertIn("_lacuna", cli._ms_estacionadas(self.dir))


class CustoPorFaseNaoPublicaZeroFalso(Trilha):

    def test_marcacao_em_rajada_nao_mede_duracao(self):
        """Cinco fases anotadas no mesmo minuto, sem um comando entre elas.
        A versão anterior publicava mediana 0.0 como se especificar não
        custasse nada."""
        for i, fase in enumerate(("SPEC", "PLAN", "RED", "GREEN", "COMMIT")):
            self.reg(f"01T17:35:0{i}", "fase", fase=fase, ms="MS-001")
        d = cli._custo_por_fase(self.dir)
        self.assertIn("_lacuna", d)
        self.assertIn("rajada", d["_lacuna"])

    def test_controle_positivo_fase_com_atividade_e_medida(self):
        """Senão a trava acima provaria apenas que nada é medido."""
        self.reg("01T10:00:00", "fase", fase="RED", ms="MS-001")
        self.reg("01T11:00:00", "verify")
        self.reg("01T12:00:00", "fase", fase="GREEN", ms="MS-001")
        d = cli._custo_por_fase(self.dir)
        self.assertEqual(d["fase_red_horas_mediana"]["valor"], 2.0)

    def test_intervalo_que_atravessa_o_fechamento_nao_e_fase(self):
        """Produziu uma 'fase COMMIT de 80,5 h' no histórico real: a MS fechou
        em agosto e voltou a ser marcada em setembro."""
        self.reg("01T10:00:00", "fase", fase="COMMIT", ms="MS-001")
        self.reg("01T10:30:00", "close-ms", ms="MS-001")
        self.reg("08T10:00:00", "verify")
        self.reg("08T11:00:00", "fase", fase="RED", ms="MS-001")
        d = cli._custo_por_fase(self.dir)
        self.assertIn("_lacuna", d)
        self.assertIn("atravessando", d["_lacuna"])

    def test_marcacoes_de_ms_diferentes_nao_formam_par(self):
        """A versão anterior ordenava tudo globalmente: a 'duração de SPEC da
        MS-001' era o intervalo até a marcação da MS-002."""
        self.reg("01T10:00:00", "fase", fase="SPEC", ms="MS-001")
        self.reg("01T11:00:00", "verify")
        self.reg("01T12:00:00", "fase", fase="SPEC", ms="MS-002")
        d = cli._custo_por_fase(self.dir)
        self.assertIn("_lacuna", d,
                      "par entre MS distintas voltou a contar como fase")

    def test_amostra_pequena_e_rotulada(self):
        self.reg("01T10:00:00", "fase", fase="RED", ms="MS-001")
        self.reg("01T11:00:00", "verify")
        self.reg("01T12:00:00", "fase", fase="GREEN", ms="MS-001")
        cob = cli._custo_por_fase(self.dir)["fase_red_horas_mediana"]["cobertura"]
        self.assertIn("amostra insuficiente", cob)


class ONaoInstrumentadoEncolheu(unittest.TestCase):

    def test_os_dois_sairam_da_lista(self):
        fonte = (RAIZ / "tca/bin/tca").read_text(encoding="utf-8")
        self.assertNotIn("ms_estacionadas e tempo_de_fila", fonte,
                         "a nota de não instrumentado voltou")

    def test_controle_negativo_a_honestidade_nao_foi_removida(self):
        """Se a lista tivesse sido esvaziada, o teste acima passaria por
        remoção da honestidade e não por instrumentação.

        Realvejado quando a lista estática ficou vazia de propósito: as lacunas
        passaram a ser **derivadas**, cada uma pelo seu medidor, com a contagem
        que a entrada fixa não tinha. O que se cobra agora é que a derivação
        produza lacuna quando ela existe — presença de item numa lista escrita
        à mão não prova nada, como a DIVIDA-TCA-004 mediu em `detectado_por`.
        """
        fonte = (RAIZ / "tca/bin/tca").read_text(encoding="utf-8")
        self.assertIn('"nao_instrumentado"', fonte)
        self.assertIn("_aplicar(", fonte)
        vazio = pathlib.Path(tempfile.mkdtemp())
        try:
            lacunas = [cli._tempo_de_fila(vazio), cli._ms_estacionadas(vazio),
                       cli._token_por_ms(vazio)]
            self.assertTrue(all("_lacuna" in d for d in lacunas),
                            "medidor sem dado tem de devolver lacuna, não vazio")
        finally:
            shutil.rmtree(vazio, ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
