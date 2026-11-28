#!/usr/bin/env python3
"""SEV-001 e SEV-029 — os dois detectores que a TCA devia a si mesma.

Os dois casos tinham material pronto e nunca confrontado:

- `_classes.fix.exige: ["SEV-029"]` estava no registro desde que a classe da
  mudança foi declarada, e `cmd_gate` **só consultava `dispensa`**. A exigência
  existia como texto: toda correção devia trazer teste, e nada cobrava.
- o registro de execução grava toda invocação de `tca gate` com o nome do
  portão, e `gates_exigidos` declara quais o perfil exige. As duas listas nunca
  foram cruzadas.

E há um achado de vocabulário que explica por que a SEV-001 ficou sem detector
tanto tempo: **"portão" significa três coisas no canon** — gate de ciclo de vida
(`ARCHITECTURE_READY`), portão de processo (`PLAN`, `COMMIT`, em
`tca.signatarios.json`) e nome livre de `--portao` (`governance`). Não se
confronta declaração com registro quando os nomes vivem em dicionários
distintos. O detector trabalha dentro de um só, e diz qual.

Cada propriedade tem controle negativo.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import pathlib
import subprocess
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_loader(
    "tcacli", importlib.machinery.SourceFileLoader("tcacli", str(RAIZ / "tca/bin/tca")))
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)

SEVERIDADES = json.loads(
    (RAIZ / "tca/severidades.json").read_text(encoding="utf-8"))


def severidade(ident):
    for x in SEVERIDADES["registro"]:
        if x.get("id") == ident:
            return x
    return None


class ReconhecimentoDeTeste(unittest.TestCase):
    """A convenção é declarada, não adivinhada."""

    def test_reconhece_as_convencoes_das_stacks_que_a_tca_governa(self):
        for caminho in ("tests/domain/test_turma.py",
                        "tca/tests/test_tca.py",
                        "internal/turma/turma_test.go",
                        "src/components/Form.test.tsx",
                        "src/components/Form.spec.ts",
                        "spec/models/turma_spec.rb",
                        "__tests__/app.js",
                        "src/Domain/TurmaTests.cs"):
            self.assertTrue(cli._arquivo_de_teste(caminho), caminho)

    def test_controle_negativo_nao_aprova_caminho_que_so_contem_a_palavra(self):
        """Heurística ampla — 'qualquer caminho com test dentro' — aprovaria
        estes como teste, e verificação que aprova por omissão é a SEV-040."""
        for caminho in ("src/latest/contexto.py",
                        "src/protest/handler.py",
                        "src/dominio/attestation.py",
                        "docs/contest.md",
                        "src/dominio/turma.py"):
            self.assertFalse(cli._arquivo_de_teste(caminho), caminho)

    def test_controle_negativo_caminho_vazio_nao_e_teste(self):
        self.assertFalse(cli._arquivo_de_teste(""))


class MudancaSemTeste(unittest.TestCase):
    """Distinguir *não encontrei* de *não procurei*."""

    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        subprocess.run(["git", "init", "-q"], cwd=self.dir, check=True)
        subprocess.run(["git", "config", "user.email", "t@t"], cwd=self.dir, check=True)
        subprocess.run(["git", "config", "user.name", "t"], cwd=self.dir, check=True)
        (self.dir / "src").mkdir()
        (self.dir / "src/turma.py").write_text("x = 1\n")
        subprocess.run(["git", "add", "-A"], cwd=self.dir, check=True)
        subprocess.run(["git", "commit", "-qm", "base"], cwd=self.dir, check=True)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_sem_mudanca_e_indeterminado_nao_aprovacao(self):
        self.assertIsNone(cli._mudanca_sem_teste(self.dir))

    def test_produto_sem_teste_devolve_a_lista(self):
        (self.dir / "src/turma.py").write_text("x = 2\n")
        self.assertEqual(cli._mudanca_sem_teste(self.dir), ["src/turma.py"])

    def test_controle_positivo_teste_tocado_devolve_vazio(self):
        """Se devolvesse lista sempre, toda correção reprovaria e a regra
        viraria o portão que ninguém respeita."""
        (self.dir / "src/turma.py").write_text("x = 2\n")
        (self.dir / "tests").mkdir()
        (self.dir / "tests/test_turma.py").write_text("def test_x(): pass\n")
        subprocess.run(["git", "add", "-A"], cwd=self.dir, check=True)
        self.assertEqual(cli._mudanca_sem_teste(self.dir, cached=True), [])

    def test_teste_novo_ainda_nao_rastreado_conta(self):
        """O caso comum de uma correção: o teste que reproduz o defeito é
        arquivo que não existia, e `git diff HEAD` não o lista. A primeira
        versão do detector reprovava justo o fluxo que a regra premia."""
        (self.dir / "src/turma.py").write_text("x = 2\n")
        (self.dir / "tests").mkdir()
        (self.dir / "tests/test_turma.py").write_text("def test_x(): pass\n")
        self.assertEqual(cli._mudanca_sem_teste(self.dir), [])

    def test_controle_negativo_arquivo_novo_de_produto_nao_conta_como_teste(self):
        """Senão qualquer arquivo novo satisfaria a exigência."""
        (self.dir / "src/turma.py").write_text("x = 2\n")
        (self.dir / "src/sala.py").write_text("y = 1\n")
        fora = cli._mudanca_sem_teste(self.dir)
        self.assertEqual(fora, ["src/sala.py", "src/turma.py"])

    def test_fora_de_repositorio_e_indeterminado(self):
        fora = pathlib.Path(tempfile.mkdtemp())
        try:
            self.assertIsNone(cli._mudanca_sem_teste(fora))
        finally:
            import shutil
            shutil.rmtree(fora, ignore_errors=True)


class PortaoForaDeOrdem(unittest.TestCase):

    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        self.log = self.dir / cli.P_EXEC
        self.log.parent.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.dir, ignore_errors=True)

    PERFIL = {"gates_exigidos": ["ARCHITECTURE_READY", "ENVIRONMENT_BASELINE_READY",
                                 "DEVELOPMENT_READY", "PRE_DEPLOY_READY"]}

    def gravar(self, *portoes):
        with self.log.open("a", encoding="utf-8") as fh:
            for p in portoes:
                fh.write(json.dumps({"comando": "gate", "detalhes": {"portao": p}}) + "\n")

    def test_projeto_que_nao_fechou_portao_nenhum_nao_produz_achado(self):
        """A propriedade que impede o alarme falso em todo projeto novo."""
        self.assertEqual(cli._portoes_fora_de_ordem(self.dir, self.PERFIL), [])

    def test_sem_log_nenhum_nao_produz_achado(self):
        vazio = pathlib.Path(tempfile.mkdtemp())
        try:
            self.assertEqual(cli._portoes_fora_de_ordem(vazio, self.PERFIL), [])
        finally:
            import shutil
            shutil.rmtree(vazio, ignore_errors=True)

    def test_portao_anterior_sem_registro_e_achado(self):
        """Fechou PRE_DEPLOY sem nunca ter fechado os três anteriores."""
        self.gravar("PRE_DEPLOY_READY")
        achados = cli._portoes_fora_de_ordem(self.dir, self.PERFIL)
        self.assertEqual(achados, ["ARCHITECTURE_READY",
                                   "ENVIRONMENT_BASELINE_READY",
                                   "DEVELOPMENT_READY"])

    def test_controle_positivo_ordem_completa_nao_produz_achado(self):
        self.gravar("ARCHITECTURE_READY", "ENVIRONMENT_BASELINE_READY",
                    "DEVELOPMENT_READY", "PRE_DEPLOY_READY")
        self.assertEqual(cli._portoes_fora_de_ordem(self.dir, self.PERFIL), [])

    def test_portao_posterior_ao_teto_nao_e_cobrado(self):
        """PRE_DEPLOY ainda não é devido se o teto atingido é DEVELOPMENT."""
        self.gravar("ARCHITECTURE_READY", "ENVIRONMENT_BASELINE_READY",
                    "DEVELOPMENT_READY")
        self.assertEqual(cli._portoes_fora_de_ordem(self.dir, self.PERFIL), [])

    def test_nome_livre_de_portao_nao_entra_no_ciclo_de_vida(self):
        """`governance` e `ms000` não pertencem ao vocabulário do ciclo. Se
        entrassem, qualquer invocação de CI viraria teto e o detector cobraria
        todo portão do perfil."""
        self.gravar("governance", "ms000", "PLAN", "COMMIT")
        self.assertEqual(cli._portoes_fora_de_ordem(self.dir, self.PERFIL), [])

    def test_perfil_sem_gates_exigidos_nao_produz_achado(self):
        self.gravar("PRE_DEPLOY_READY")
        self.assertEqual(cli._portoes_fora_de_ordem(self.dir, {}), [])

    def test_linha_corrompida_no_log_nao_derruba_o_detector(self):
        self.log.write_text("isto nao e json\n", encoding="utf-8")
        self.gravar("PRE_DEPLOY_READY")
        self.assertEqual(len(cli._portoes_fora_de_ordem(self.dir, self.PERFIL)), 3)


class ProsaDoSelfcheckNaoEnvelhece(unittest.TestCase):
    """A §11 do ARQUITETURA afirmou por versões um gate de CI que não existia,
    e a seção do selfcheck descrevia três checagens onde o código fazia seis.

    O defeito é o mesmo e a correção não pode ser "reescrevi o texto": texto
    reescrito envelhece na próxima. A trava varre o código e cobra a prosa.
    """

    FONTE = (RAIZ / "tca/bin/tca").read_text(encoding="utf-8")
    METODOLOGIA = (RAIZ / "tca/METODOLOGIA.md").read_text(encoding="utf-8")

    def corpo_do_selfcheck(self):
        i = self.FONTE.index("def cmd_selfcheck")
        j = self.FONTE.index("\ndef ", i + 10)
        return self.FONTE[i:j]

    def severidades_emitidas(self):
        import re
        corpo = self.corpo_do_selfcheck()
        emitidas = set(re.findall(r'_achado\(\s*"(SEV-\d+)"', corpo))
        # A fronteira do harness emite por variável, vinda de _conferir_fronteira.
        if "_conferir_fronteira" in corpo:
            i = self.FONTE.index("def _conferir_fronteira")
            j = self.FONTE.index("\ndef ", i + 10)
            emitidas |= set(re.findall(r'"(SEV-\d+)"', self.FONTE[i:j]))
        return emitidas

    def secao(self):
        i = self.METODOLOGIA.index("### Auto-verificação do pipeline")
        return self.METODOLOGIA[i:self.METODOLOGIA.index("## 6.", i)]

    def test_toda_severidade_que_o_selfcheck_emite_e_nomeada_na_prosa(self):
        faltando = sorted(s for s in self.severidades_emitidas()
                          if s not in self.secao())
        self.assertEqual(faltando, [],
                         f"o selfcheck emite {faltando} e a seção não nomeia")

    def test_controle_negativo_a_varredura_encontra_severidade(self):
        """Se devolvesse conjunto vazio, a trava aprovaria qualquer prosa."""
        emitidas = self.severidades_emitidas()
        self.assertGreaterEqual(len(emitidas), 5, f"varredura frouxa: {emitidas}")
        self.assertIn("SEV-001", emitidas)

    def test_controle_negativo_a_secao_nao_e_o_documento_inteiro(self):
        """Recortar mal a seção faria a trava passar lendo o arquivo todo."""
        self.assertLess(len(self.secao()), len(self.METODOLOGIA) / 3)


class ORegistroConfere(unittest.TestCase):

    def test_as_duas_saem_da_divida(self):
        for ident, detector in (("SEV-001", "tca selfcheck"),
                                ("SEV-029", "tca gate --classe fix")):
            s = severidade(ident)
            self.assertEqual(s["detectado_por"], detector, ident)
            self.assertEqual(s["deteccao"], "automatica", ident)
            self.assertEqual(s["severidade"], "bloqueante", ident)

    def test_as_duas_declaram_o_escopo_do_detector(self):
        """Detector sem escopo escrito é detector que alguém vai supor mais
        amplo do que é — e supor cobertura é o defeito desta campanha."""
        for ident in ("SEV-001", "SEV-029"):
            self.assertTrue(
                severidade(ident).get("_escopo_do_detector", "").strip(), ident)

    def test_a_exigencia_da_classe_fix_aponta_a_sev029(self):
        classes = SEVERIDADES["_classes"]
        self.assertIn("SEV-029", classes["fix"]["exige"])

    def test_controle_negativo_tecnico_dispensa_e_feat_nao_exige(self):
        classes = SEVERIDADES["_classes"]
        self.assertIn("SEV-029", classes["tecnico"]["dispensa"])
        self.assertNotIn("SEV-029", classes["feat"].get("exige", []))

    def test_nenhum_bloqueante_segue_sem_detector(self):
        """Realvejado em 2.23.2, quando a SEV-002 fechou a DIVIDA-TCA-002.

        Em 2.23.1 este teste afirmava `== {"SEV-002"}`, e estava certo então.
        Manter o número congelado faria dele um teste da história, não do
        estado — e teste da história passa a reprovar quando a dívida é paga.
        """
        orfas = {x["id"] for x in SEVERIDADES["registro"]
                 if x["severidade"] == "bloqueante" and not x.get("detectado_por")}
        self.assertEqual(orfas, set())


class DetectorDeclaradoQueNaoCompoe(unittest.TestCase):
    """O achado que esta MicroSpec encontrou sem procurar — e a catraca dele.

    A catraca da `DIVIDA-TCA-002` confere que `detectado_por` **está
    preenchido**. Não confere que o detector existe. Ao preencher os campos da
    SEV-001 e da SEV-029 ficou a pergunta óbvia: e os que já estavam
    preenchidos?

    Dez severidades nomeiam um comando da TCA cujo achado **nunca chega ao
    portão no vocabulário do registro**. Nove nomeiam comando que
    `tca gate --de` nem executa. E o próprio canon diz, na seção de severidade:
    *"Verificação que devolve só código de saída não compõe: o portão precisa
    saber o que falhou para aplicar a regra."*

    Ver `DIVIDA-TCA-004`. Aqui fica a medida, travada.
    """

    #: Severidades cujo `detectado_por` nomeia comando da TCA e cujo id nunca
    #: alcança ACHADOS.
    #:   2.23.1  10 — medido: SEV-006 013 026 028 030 038 039 041 042 043
    #:   2.23.3   0 — paga. Os dez emitem, e os cinco comandos que o portão não
    #:                executava entraram no conjunto colhível.
    #:
    #: Base vazia: qualquer declaração inerte reprova, sem exceção herdada.
    BASE_NAO_COMPOE: set[str] = set()

    #: Severidades emitidas por caminho de **variável**: o `selfcheck` chama
    #: `_achado(sev)` sobre o que os helpers `_conferir_*` devolvem. A primeira
    #: versão desta varredura mantinha a lista à mão — e no pagamento seguinte,
    #: quando a SEV-002 ganhou detector por esse mesmo caminho, a catraca a
    #: acusou de inerte. Lista à mão envelhece; a convenção se lê do código.
    CONVENCAO_HELPER = "_conferir_"

    #: O campo registra o mecanismo, não um emissor — decidido em 2.20.1.
    #: Julgamento não produz achado: produz exigência de assinatura (SEV-032).
    JULGAMENTO = {"SEV-021", "SEV-022", "SEV-031"}

    def emitidas(self):
        """Toda severidade que o código realmente põe em ACHADOS.

        Dois caminhos, e a varredura tem de conhecer os dois ou acusa detector
        que existe: o literal `_achado("SEV-0NN")`, e o de variável, em que o
        `selfcheck` repassa o que um helper `_conferir_*` devolveu.
        """
        import re
        fonte = (RAIZ / "tca/bin/tca").read_text(encoding="utf-8")
        achadas = set(re.findall(r'_achado\(\s*"(SEV-\d+)"', fonte))
        for m in re.finditer(rf"^def ({self.CONVENCAO_HELPER}\w+)\(", fonte, re.M):
            i = m.start()
            j = fonte.find("\ndef ", i + 1)
            corpo = fonte[i:j if j > 0 else len(fonte)]
            achadas |= set(re.findall(r'"(SEV-\d+)"', corpo))
        return achadas

    def nao_compoem(self):
        emitidas = self.emitidas()
        fora = set()
        for x in SEVERIDADES["registro"]:
            d = x.get("detectado_por") or ""
            if (not d or x["id"] in self.JULGAMENTO or x["id"] in emitidas
                    or not d.startswith("tca ")):
                continue
            fora.add(x["id"])
        return fora

    def test_a_lista_nao_cresce(self):
        novas = self.nao_compoem() - self.BASE_NAO_COMPOE
        self.assertEqual(novas, set(),
                         f"detector declarado que não compõe: {sorted(novas)}. "
                         "Severidade nova declara detector que emite achado.")

    def test_controle_negativo_a_varredura_pega_declaracao_inerte_semeada(self):
        """Realvejado em 2.23.3, e a mudança é obrigatória.

        Com a dívida paga, a varredura devolve vazio no registro real — e
        "devolveu vazio" passaria a ser indistinguível de "não procurou". O
        controle passa a **semear o defeito**: uma severidade que declara
        comando colhível e cujo id não existe no código tem de ser pega.
        """
        semeada = {"id": "SEV-999", "severidade": "bloqueante",
                   "criterio": "x", "origem": "x",
                   "detectado_por": "tca doctor"}
        original = SEVERIDADES["registro"]
        try:
            SEVERIDADES["registro"] = original + [semeada]
            self.assertIn("SEV-999", self.nao_compoem(),
                          "a varredura não pega declaração inerte semeada")
        finally:
            SEVERIDADES["registro"] = original

    def test_o_registro_real_nao_tem_declaracao_inerte(self):
        self.assertEqual(self.nao_compoem(), set())

    def test_todo_comando_declarado_e_colhivel_pelo_portao(self):
        """A outra metade da dívida: nove das dez nomeavam comando que
        `tca gate --de` não executava, e declaração assim não compõe portão
        qualquer que seja o código escrito."""
        import re
        fonte = (RAIZ / "tca/bin/tca").read_text(encoding="utf-8")
        bruto = re.search(r"VERIFICACOES = \(([^)]*)\)", fonte).group(1)
        colhiveis = {c.strip().strip('"') for c in bruto.replace("\n", " ").split(",")}
        colhiveis = {c for c in colhiveis if c and not c.startswith("#")}
        self.assertGreaterEqual(len(colhiveis), 10, f"só {colhiveis}?")
        # `gate` não está na lista porque É o portão: detector que vive em
        # cmd_gate chega ao estado sem precisar ser invocado por --de. É o caso
        # da SEV-029 e da SEV-030, que leem a classe da mudança.
        colhiveis |= {"gate"}
        fora = []
        for x in SEVERIDADES["registro"]:
            d = x.get("detectado_por") or ""
            if not d.startswith("tca ") or x["id"] in self.JULGAMENTO:
                continue
            cmds = set(re.findall(r"tca ([\w-]+)", d))
            if cmds and not (cmds & colhiveis):
                fora.append((x["id"], sorted(cmds)))
        self.assertEqual(fora, [],
                         f"detector que o portão não executa por --de: {fora}")

    def test_controle_negativo_nao_acusa_detector_que_existe(self):
        """Fronteira do harness e procedência do catálogo emitem por variável.
        Se a varredura as acusasse, a base cresceria por defeito dela mesma."""
        por_variavel = {"SEV-044", "SEV-045", "SEV-002"}
        self.assertEqual(self.nao_compoem() & por_variavel, set())
        self.assertTrue(por_variavel <= self.emitidas(),
                        "a varredura perdeu o caminho de variável")

    def test_as_duas_desta_microspec_nao_estao_na_lista(self):
        fora = self.nao_compoem()
        self.assertNotIn("SEV-001", fora)
        self.assertNotIn("SEV-029", fora)

    def test_a_cadeia_de_obrigacao_se_escreve_por_extenso(self):
        """Declaração terse — só `tca produto --verificar` — se lê como
        'produto emite esta severidade', e produto emite SEV-035 pela obrigação
        que carrega a regra. Era o caso da SEV-018, a que abriu a dívida."""
        for ident in ("SEV-015", "SEV-016", "SEV-017", "SEV-018", "SEV-019"):
            s = severidade(ident)
            self.assertIn("obrigacao", s, f"{ident} não nomeia a obrigação")
            self.assertIn(s["obrigacao"], s["detectado_por"],
                          f"{ident}: o detector não nomeia a própria cadeia")


if __name__ == "__main__":
    unittest.main(verbosity=2)
