#!/usr/bin/env python3
"""Marcação de fase em tempo real, e o caminho de volta que o método não tinha.

A instrumentação de tempo de fila mostrou que as marcações eram feitas em
rajada no fechamento. Olhando por que, apareceu o encadeamento:

- `tca fase` validava o **nome** da fase e nunca a transição. `COMMIT → GREEN`
  passava, `MONITOR → DISCOVERY` também, e `PLAN → MONITOR` passava como avanço
  normal — sete fases de uma vez, em silêncio;
- o canon declarava os rollbacks e **não declarava `COMMIT→GREEN`**, apesar de
  `close-ms --refazer` existir exatamente para ele, com esse nome no comentário
  do código;
- `ABORT` era destino de rollback e não constava das fases, de modo que
  `tca fase ABORT` seria recusada como desconhecida;
- e `--refazer`, que é o caminho de *"entreguei, foi usado, não atendeu"*, não
  aparecia em uma linha do canon. A reabertura acontecia sem motivo registrado,
  e a mesma Micro Spec fechava quatro vezes sem que nada dissesse por quê.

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

GRAFO = json.loads((RAIZ / "tca/lifecycle.json").read_text(encoding="utf-8"))["fases"]
METODOLOGIA = (RAIZ / "tca/METODOLOGIA.md").read_text(encoding="utf-8")


def perfil(nome):
    return json.loads((RAIZ / f"profiles/{nome}.json").read_text(encoding="utf-8"))


class OGrafoVemDoCanon(unittest.TestCase):

    def test_o_codigo_nao_duplica_a_lista_de_fases(self):
        """Lista no código e tabela no canon divergem na terceira edição — foi
        o que o Contrato de Harness já ensinou com `HARNESS_OBRIGATORIAS`."""
        fonte = (RAIZ / "tca/bin/tca").read_text(encoding="utf-8")
        self.assertNotIn('FASES = (', fonte,
                         "a lista de fases voltou a ser escrita no código")
        self.assertIn("lifecycle.json", fonte)

    def test_as_fases_do_comando_sao_as_do_canon(self):
        self.assertEqual(set(cli._fases()),
                         set(GRAFO["ordem"]) | set(GRAFO["terminais"]))

    def test_abort_existe_como_fase(self):
        """Era destino de rollback e não constava: `tca fase ABORT` seria
        recusada como desconhecida."""
        self.assertIn("ABORT", cli._fases())
        self.assertIn("ABORT", GRAFO["rollbacks"]["COMMIT"])

    def test_todo_destino_de_rollback_e_uma_fase_conhecida(self):
        """A trava que generaliza o defeito do ABORT."""
        conhecidas = set(cli._fases())
        for de, destinos in GRAFO["rollbacks"].items():
            self.assertIn(de, conhecidas, f"origem {de} não é fase")
            for para in destinos:
                self.assertIn(para, conhecidas, f"{de}→{para} aponta fase inexistente")

    def test_commit_para_green_esta_declarado(self):
        """O caminho de volta que existia na ferramenta e não no método."""
        self.assertIn("GREEN", GRAFO["rollbacks"]["COMMIT"])

    def test_a_correcao_esta_registrada_por_escrito(self):
        self.assertIn("COMMIT->GREEN", GRAFO["_correcoes"])
        self.assertIn("ABORT", GRAFO["_correcoes"])

    def test_o_canon_e_o_grafo_declaram_os_mesmos_rollbacks(self):
        """Prosa e grafo divergindo é o defeito da §11 outra vez."""
        faltando = [f"{de}→{para}"
                    for de, destinos in GRAFO["rollbacks"].items()
                    for para in destinos
                    if f"{de}→{para}" not in METODOLOGIA]
        # `assertIn` sobre o documento despeja o arquivo inteiro na falha, e
        # mensagem de falha ilegível é defeito de teste — a lição já custou uma
        # correção em `test_agente.py`.
        self.assertEqual(faltando, [],
                         f"no grafo e não na prosa: {faltando}")

    def test_controle_negativo_a_busca_na_prosa_discrimina(self):
        """Se qualquer string passasse, o teste acima não provaria nada."""
        self.assertTrue("MONITOR→DISCOVERY" not in METODOLOGIA)


class ClassesDeTransicao(unittest.TestCase):

    def classe(self, de, para, p="standard"):
        return cli._classe_da_transicao(de, para, perfil(p))

    def test_avanco_adjacente(self):
        self.assertEqual(self.classe("SPEC", "PLAN")[0], "AVANCO")

    def test_primeira_marcacao_e_avanco(self):
        self.assertEqual(self.classe(None, "SPEC")[0], "AVANCO")

    def test_rollback_declarado(self):
        self.assertEqual(self.classe("COMMIT", "GREEN")[0], "ROLLBACK")
        self.assertEqual(self.classe("EDGE", "PLAN")[0], "ROLLBACK")

    def test_remarcacao(self):
        self.assertEqual(self.classe("GREEN", "GREEN")[0], "REMARCACAO")

    def test_salto_nomeia_as_fases_puladas(self):
        classe, puladas = self.classe("SPEC", "MONITOR")
        self.assertEqual(classe, "SALTO")
        self.assertIn("COMMIT", puladas)
        self.assertIn("RED", puladas)

    def test_o_perfil_e_quem_discrimina_o_salto(self):
        """`nano` declara `plan` como opcional: pular PLAN ali é o pipeline
        funcionando, e em `standard` é salto. A mesma transição, duas leituras,
        e nenhuma delas embutida no comando."""
        self.assertEqual(self.classe("SPEC", "RED", "nano")[0], "AVANCO")
        self.assertEqual(self.classe("SPEC", "RED", "standard")[0], "SALTO")

    def test_transicao_para_tras_nao_declarada(self):
        self.assertEqual(self.classe("MONITOR", "DISCOVERY")[0], "NAO_DECLARADA")

    def test_controle_negativo_sem_perfil_o_salto_nao_vira_falso_avanco(self):
        """Sem perfil não há como saber se a fase pulada era exigida. O
        resultado é AVANCO, e isso fica dito: ausência de declaração não
        inventa obrigação — mas também não pode mascarar o aviso quando o
        perfil existe."""
        self.assertEqual(cli._classe_da_transicao("SPEC", "MONITOR", None)[0], "AVANCO")
        self.assertEqual(cli._classe_da_transicao("SPEC", "MONITOR", perfil("standard"))[0],
                         "SALTO")


class Projeto(unittest.TestCase):
    def setUp(self):
        import os
        self._cwd = pathlib.Path.cwd()
        self.dir = pathlib.Path(tempfile.mkdtemp())
        (self.dir / "docs/ThronusSpec/03_Desenvolvimento").mkdir(parents=True)
        (self.dir / cli.P_INDEX).write_text(json.dumps({
            "estado_da_trilha": {"perfil": "standard", "micro_spec_ativa": "MS-007",
                                 "fase_atual": None},
            "_archive": {"keys": []}}), encoding="utf-8")
        (self.dir / "tca.project.json").write_text("{}", encoding="utf-8")
        os.chdir(self.dir)

    def tearDown(self):
        import os
        os.chdir(self._cwd)
        shutil.rmtree(self.dir, ignore_errors=True)

    def fase(self, *args):
        return cli.main(["fase", *args])

    def registros(self):
        return cli._registros_de_fase(self.dir, None)


class RollbackExigeMotivo(Projeto):

    def test_rollback_sem_porque_recusa(self):
        """`cli.main` traduz TcaError em código de saída — a recusa se mede no
        código e no estado, não numa exceção que nunca escapa."""
        self.fase("COMMIT")
        self.assertNotEqual(self.fase("GREEN"), 0, "o rollback passou sem motivo")
        classes = [r.get("classe") for r in self.registros()]
        self.assertNotIn("ROLLBACK", classes,
                         "a transição recusada não pode ter sido registrada")

    def test_rollback_com_porque_registra_o_motivo(self):
        self.fase("COMMIT")
        self.assertEqual(self.fase("GREEN", "--porque", "não atendeu ao RF-014"), 0)
        ultimo = self.registros()[-1]
        self.assertEqual(ultimo["classe"], "ROLLBACK")
        self.assertEqual(ultimo["porque"], "não atendeu ao RF-014")

    def test_controle_negativo_avanco_nao_exige_motivo(self):
        """Se exigisse em toda transição, a regra viraria incômodo de rotina —
        que é o começo do portão que ninguém respeita."""
        self.assertEqual(self.fase("SPEC"), 0)
        self.assertEqual(self.fase("PLAN"), 0)

    def test_a_duracao_da_fase_anterior_e_registrada(self):
        """É o que torna a marcação em tempo real útil: ela devolve algo."""
        self.fase("SPEC")
        self.fase("PLAN")
        self.assertIn("horas_na_fase_anterior", self.registros()[-1])

    def test_a_classe_entra_no_registro(self):
        self.fase("SPEC")
        self.fase("MONITOR")
        ultimo = self.registros()[-1]
        self.assertEqual(ultimo["classe"], "SALTO")
        self.assertIn("COMMIT", ultimo["fases_puladas"])


class RefazerExigeReaberturaDeclarada(Projeto):
    """A descontinuidade: MS entregue, usada, e que não atendeu."""

    CTX = ("**Fase atual:** COMMIT\n"
           "**MS ativa:** MS-007 — Cadastro de pagador\n"
           "**Arquivos a criar/modificar:** —\n")

    def escrever_contexto(self):
        ctx = self.dir / cli.P_CTX
        ctx.parent.mkdir(parents=True, exist_ok=True)
        ctx.write_text(self.CTX, encoding="utf-8")

    def preparar_fechada(self):
        self.escrever_contexto()
        self.assertEqual(cli.main(["close-ms", "MS-007", "--testes", "3"]), 0)

    def test_refazer_sem_reabertura_declarada_recusa(self):
        self.preparar_fechada()
        self.assertNotEqual(
            cli.main(["close-ms", "MS-007", "--testes", "4", "--refazer"]), 0,
            "refazer passou sem a reabertura declarada")

    def test_com_a_reabertura_declarada_refazer_passa(self):
        self.preparar_fechada()
        self.fase("COMMIT", "--ms", "MS-007")
        self.fase("GREEN", "--ms", "MS-007", "--porque", "RF-014 não atendido em uso")
        self.escrever_contexto()
        self.assertEqual(
            cli.main(["close-ms", "MS-007", "--testes", "4", "--refazer"]), 0)

    def test_controle_negativo_fechamento_normal_nao_exige_nada(self):
        """A exigência é de reabrir o que já fechou. Se valesse para o
        fechamento normal, todo ciclo pediria motivo."""
        self.preparar_fechada()

    def test_controle_negativo_rollback_sem_motivo_nao_libera_refazer(self):
        """Marcar o rollback não basta: o que libera é o MOTIVO. Sem ele a
        reabertura segue indistinguível de marcação errada."""
        self.preparar_fechada()
        self.fase("COMMIT", "--ms", "MS-007")
        self.assertNotEqual(self.fase("GREEN", "--ms", "MS-007"), 0)
        self.assertNotEqual(
            cli.main(["close-ms", "MS-007", "--testes", "4", "--refazer"]), 0)


class RetornoPosEntrega(Projeto):

    def test_conta_rollback_a_partir_de_commit(self):
        self.fase("COMMIT")
        self.fase("GREEN", "--porque", "RF-014 não atendido em uso")
        d = cli._retorno_pos_entrega(self.dir)
        self.assertEqual(d["retorno_pos_entrega"]["valor"], 1)
        self.assertEqual(d["retorno_pos_entrega_ms_max"]["valor"], 1)

    def test_controle_negativo_rollback_antes_da_entrega_nao_conta(self):
        """`EDGE → PLAN` é retrabalho de ciclo, não retorno pós-entrega.
        Somar os dois apagaria a distinção que o indicador existe para fazer."""
        self.fase("EDGE")
        self.fase("PLAN", "--porque", "estratégia técnica mudou")
        self.assertEqual(
            cli._retorno_pos_entrega(self.dir)["retorno_pos_entrega"]["valor"], 0)

    def test_controle_negativo_avanco_nao_conta(self):
        self.fase("SPEC")
        self.fase("PLAN")
        self.assertEqual(
            cli._retorno_pos_entrega(self.dir)["retorno_pos_entrega"]["valor"], 0)

    def test_sem_marcacao_e_lacuna(self):
        vazio = pathlib.Path(tempfile.mkdtemp())
        try:
            self.assertIn("_lacuna", cli._retorno_pos_entrega(vazio))
        finally:
            shutil.rmtree(vazio, ignore_errors=True)

    def test_o_proxy_do_git_continua_existindo(self):
        """Os dois convivem de propósito: o proxy responde quantas vezes
        mexemos depois, o declarado responde se o entregue atendeu. A distância
        entre eles é o tamanho da descontinuidade."""
        fonte = (RAIZ / "tca/bin/tca").read_text(encoding="utf-8")
        self.assertIn("correcoes_apos_entrega", fonte)
        self.assertIn("retorno_pos_entrega", fonte)


class ORegistroDoCaminhoDeVolta(unittest.TestCase):

    def test_o_canon_documenta_o_refazer(self):
        """A flag existia na ferramenta e não aparecia em uma linha do canon."""
        self.assertTrue("--refazer" in METODOLOGIA)
        self.assertTrue("close-ms MS-NNN --testes <N> --refazer" in METODOLOGIA)

    def test_o_canon_declara_as_classes_de_transicao(self):
        ausentes = [c for c in ("AVANCO", "SALTO", "ROLLBACK", "REMARCACAO",
                                "NAO_DECLARADA") if c not in METODOLOGIA]
        self.assertEqual(ausentes, [], f"classe não declarada na prosa: {ausentes}")

    def test_o_canon_explica_por_que_so_o_rollback_exige(self):
        i = METODOLOGIA.index("### Marcação em tempo real")
        trecho = METODOLOGIA[i:i + 3000]
        self.assertIn("exigência, e é de motivo, não de permissão", trecho)


if __name__ == "__main__":
    unittest.main(verbosity=2)
