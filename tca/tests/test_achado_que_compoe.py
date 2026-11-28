#!/usr/bin/env python3
"""DIVIDA-TCA-004 — o achado passa a chegar ao portão.

Dez severidades nomeavam um comando da TCA como detector e **o achado nunca
chegava ao portão no vocabulário do registro**. Sete eram bloqueantes. Nove
nomeavam comando que `tca gate --de` não executava, então não havia código
possível que as fizesse compor.

E o canon já condenava esse estado por escrito, na seção de severidade da
`METODOLOGIA`: *"Verificação que devolve só código de saída não compõe: o
portão precisa saber o que falhou para aplicar a regra."*

Cada propriedade tem controle negativo, e aqui isso é mais que ritual: um
detector que emite sempre é tão inútil quanto um que nunca emite — o primeiro
vira ruído que se aprende a ignorar, e o próprio canon diz que portão que
atrapalha o uso comum é o portão que ninguém respeita.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import pathlib
import shutil
import subprocess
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
SEVERIDADES = json.loads((RAIZ / "tca/severidades.json").read_text(encoding="utf-8"))

AS_DEZ = ("SEV-006", "SEV-013", "SEV-026", "SEV-028", "SEV-030",
          "SEV-038", "SEV-039", "SEV-041", "SEV-042", "SEV-043")


def severidade(ident):
    return next(x for x in SEVERIDADES["registro"] if x["id"] == ident)


class ProjetoTemporario(unittest.TestCase):
    """Fixture mínima: projeto TCA de verdade, em diretório descartável."""

    def setUp(self):
        import os
        cli.ACHADOS.clear()
        self._cwd = pathlib.Path.cwd()
        self.dir = pathlib.Path(tempfile.mkdtemp())
        (self.dir / "docs/ThronusSpec/03_Desenvolvimento").mkdir(parents=True)
        (self.dir / cli.P_INDEX).write_text(json.dumps({
            "estado_da_trilha": {"perfil": "standard", "fase_atual": "SPEC",
                                 "micro_spec_ativa": None},
            "_archive": {"keys": []}}), encoding="utf-8")
        (self.dir / "tca.project.json").write_text("{}", encoding="utf-8")
        # `tca agents` gera a partir das fontes do PROJETO: um derivado carrega
        # a cópia vendorizada do canon. Sem elas o comando falha por fonte
        # ausente — erro legítimo e diferente da SEV-006, que é conteúdo
        # gerado desatualizado.
        (self.dir / "tca").mkdir(exist_ok=True)
        shutil.copy(RAIZ / "tca/METODOLOGIA.md", self.dir / "tca/METODOLOGIA.md")
        (self.dir / "PROJETO.md").write_text("# Projeto sintético\n", encoding="utf-8")
        os.chdir(self.dir)

    def tearDown(self):
        import os
        os.chdir(self._cwd)
        shutil.rmtree(self.dir, ignore_errors=True)


class ConteudoGerado(ProjetoTemporario):
    """SEV-006 — `tca manifest` e `tca agents`."""

    def test_agents_ausente_emite_o_achado(self):
        cli.main(["agents"])
        self.assertIn("SEV-006", cli.ACHADOS)

    def test_agents_editado_a_mao_emite_o_achado(self):
        cli.main(["agents", "--write"])
        alvo = self.dir / cli.P_AGENTS
        alvo.write_text(alvo.read_text(encoding="utf-8") + "\nmexido\n",
                        encoding="utf-8")
        cli.ACHADOS.clear()
        self.assertEqual(cli.main(["agents"]), 1)
        self.assertIn("SEV-006", cli.ACHADOS)

    def test_controle_negativo_agents_em_dia_nao_emite(self):
        cli.main(["agents", "--write"])
        cli.ACHADOS.clear()
        self.assertEqual(cli.main(["agents"]), 0)
        self.assertNotIn("SEV-006", cli.ACHADOS)

    def test_controle_negativo_manifesto_em_dia_nao_emite(self):
        """O manifesto é do pacote, não do projeto: este repositório o mantém
        em dia, e o detector não pode emitir sobre estado correto."""
        cli.ACHADOS.clear()
        self.assertEqual(cli.main(["manifest"]), 0)
        self.assertNotIn("SEV-006", cli.ACHADOS)


class CoerenciaDeEstado(ProjetoTemporario):
    """SEV-013 — `tca verify`."""

    def test_indice_divergente_do_archive_emite_o_achado(self):
        idx = json.loads((self.dir / cli.P_INDEX).read_text(encoding="utf-8"))
        idx["_archive"]["keys"] = ["ms999"]
        (self.dir / cli.P_INDEX).write_text(json.dumps(idx), encoding="utf-8")
        cli.ACHADOS.clear()
        self.assertEqual(cli.main(["verify"]), 1)
        self.assertIn("SEV-013", cli.ACHADOS)

    def test_controle_negativo_estado_coerente_nao_emite(self):
        cli.main(["agents", "--write"])          # AGENTS.md é outra condição
        cli.ACHADOS.clear()
        self.assertEqual(cli.main(["verify"]), 0)
        self.assertNotIn("SEV-013", cli.ACHADOS)

    def test_agents_ausente_no_verify_e_sev006_nao_sev013(self):
        """Precisão importa mais que cobertura. A primeira versão emitia
        SEV-013 para QUALQUER falha do verify, e AGENTS.md ausente é conteúdo
        gerado desatualizado — SEV-006. Atribuir a severidade errada é pior que
        não atribuir nenhuma: o portão aplica a regra de outra violação."""
        cli.ACHADOS.clear()
        self.assertEqual(cli.main(["verify"]), 1)
        self.assertIn("SEV-006", cli.ACHADOS)
        self.assertNotIn("SEV-013", cli.ACHADOS)

    def test_toda_falha_do_verify_emite_alguma_severidade(self):
        """A generalização, que é o que impede a próxima condição de nascer
        muda: cada `falhas.append` do cmd_verify precisa ter um `_achado`
        acima dele, no mesmo bloco."""
        import re
        fonte = (RAIZ / "tca/bin/tca").read_text(encoding="utf-8")
        i = fonte.index("def cmd_verify(args)")
        corpo = fonte[i:fonte.index("\ndef ", i + 10)]
        linhas = corpo.splitlines()
        appends = [k for k, l in enumerate(linhas) if "falhas.append(" in l
                   or "(falhas if args.strict else avisos).append(" in l]
        self.assertGreaterEqual(len(appends), 5, f"só {len(appends)} condições?")
        sem_severidade = []
        for k in appends:
            janela = "\n".join(linhas[max(0, k - 6):k + 1])
            if not re.search(r'_achado\("SEV-\d+"\)', janela):
                sem_severidade.append(linhas[k].strip()[:60])
        self.assertEqual(sem_severidade, [],
                         f"falha do verify sem severidade: {sem_severidade}")


class Identidade(unittest.TestCase):
    """SEV-038 e SEV-039 — `tca identidade`.

    A SEV-039 era **AVISO com saída zero** enquanto o registro a declara
    bloqueante: o comando dizia "atenção" onde o registro diz "não fecha".
    """

    def setUp(self):
        cli.ACHADOS.clear()

    def test_o_repositorio_real_esta_atestado_e_nao_emite(self):
        """Controle negativo primeiro, porque é o estado normal."""
        self.assertEqual(cli.main(["identidade"]), 0)
        self.assertNotIn("SEV-038", cli.ACHADOS)
        self.assertNotIn("SEV-039", cli.ACHADOS)

    def test_canon_sem_atestado_emite_sev038(self):
        original = cli.sha256
        try:
            cli.sha256 = lambda caminho: "0" * 64
            cli.ACHADOS.clear()
            self.assertEqual(cli.main(["identidade"]), 1)
            self.assertIn("SEV-038", cli.ACHADOS)
        finally:
            cli.sha256 = original

    def test_obrigacao_inalcancavel_emite_sev039_e_reprova(self):
        """`_nucleo()` recarrega o módulo a cada chamada, então trocar atributo
        no objeto devolvido não vale para a chamada seguinte: a troca é na
        função que entrega o módulo."""
        original = cli._nucleo

        class Falso:
            def __getattr__(self, nome):
                return getattr(original(), nome)

            @staticmethod
            def cobertura_do_catalogo(**_k):
                return {"obrigacoes_declaradas": 1, "obrigacoes_derivaveis": 0,
                        "inalcancaveis": ["dominio.regra_morta"],
                        "capabilities_sem_arquitetura_de_referencia": 0}

        try:
            cli._nucleo = lambda: Falso()
            cli.ACHADOS.clear()
            self.assertEqual(cli.main(["identidade"]), 1,
                             "era AVISO com saída zero e o registro diz bloqueante")
            self.assertIn("SEV-039", cli.ACHADOS)
        finally:
            cli._nucleo = original

    def test_controle_negativo_cobertura_cheia_nao_emite_sev039(self):
        self.assertEqual(n.cobertura_do_catalogo()["inalcancaveis"], [])
        cli.ACHADOS.clear()
        cli.main(["identidade"])
        self.assertNotIn("SEV-039", cli.ACHADOS)


class Vacuidade(unittest.TestCase):
    """SEV-041 — a chave `vacuo`, declarada para o achado chegar ao portão."""

    CAPS = ("relational_database", "identity", "observability", "frontend_runtime")

    def entrada(self, *, com_transicao):
        uc = {"id": "UC-A", "atores": ["humano_interno"], "canais": ["web"],
              "muta_estado": True, "persiste": True, "protegido": True,
              "source_ref": "REF"}
        jornada = {"id": "J1", "entrada": "INICIO", "terminal": "FIM",
                   "transicoes": [{"de": "INICIO", "ator": "humano_interno",
                                   "ato": "abrir", "canal": "web", "uc": "UC-A",
                                   "para": "FIM", "source_ref": "REF"}]}
        return {"schema": "tca/architecture-input/1", "projeto": "SINT",
                "perfil": "standard",
                "capabilities": [{"capability": c, "source_ref": "REF"}
                                 for c in self.CAPS],
                "bindings": [], "constraints": [], "requisitos": [],
                "casos_de_uso": [uc],
                "release_target": {"id": "RT-1", "atores": ["humano_interno"],
                                   "entry_point": {"canal": "web", "ref": "REF"},
                                   "jornadas": ["J1"], "fronteiras_externas": []},
                "jornadas": [jornada] if com_transicao else [],
                "fixtures": []}

    def entrada_vacua(self):
        """Release humano declarado **sem jornada nenhuma**: há o que afirmar e
        nada a provar. Declarar jornada que não existe é outro erro, que o
        validador do release já recusa antes de chegar aqui."""
        e = self.entrada(com_transicao=True)
        e["release_target"] = {**e["release_target"], "jornadas": []}
        e["jornadas"] = []
        return e

    def test_release_humano_sem_transicao_e_vacuo(self):
        r = n.avaliar_release(self.entrada_vacua(), estado={})
        self.assertTrue(r["vacuo"],
                        "conjunção sobre conjunto vazio aprovaria por vacuidade")

    def test_controle_negativo_release_com_transicao_nao_e_vacuo(self):
        r = n.avaliar_release(self.entrada(com_transicao=True), estado={})
        self.assertFalse(r["vacuo"])

    def test_controle_negativo_sem_release_declarado_nao_e_vacuo(self):
        """Ausência de declaração não é prontidão afirmada. Se fosse vácuo,
        todo projeto antes do release reprovaria por SEV-041."""
        e = self.entrada(com_transicao=True)
        del e["release_target"]
        r = n.avaliar_release(e, estado={})
        self.assertFalse(r["vacuo"])

    def test_toda_saida_de_avaliar_release_declara_a_chave(self):
        """Chave ausente num caminho faria `r.get("vacuo")` devolver None, e o
        detector passaria calado por ali."""
        for caso in (self.entrada_vacua(), self.entrada(com_transicao=True)):
            self.assertIn("vacuo", n.avaliar_release(caso, estado={}))
        e = self.entrada(com_transicao=True)
        del e["release_target"]
        self.assertIn("vacuo", n.avaliar_release(e, estado={}))


class ClasseFeatExigeRequisito(unittest.TestCase):
    """SEV-030 — `_classes.feat.exige`, que também nunca era lido."""

    def setUp(self):
        import os
        cli.ACHADOS.clear()
        self._cwd = pathlib.Path.cwd()
        self.dir = pathlib.Path(tempfile.mkdtemp())
        for arg in (["init", "-q"], ["config", "user.email", "t@t"],
                    ["config", "user.name", "t"]):
            subprocess.run(["git", *arg], cwd=self.dir, check=True)
        (self.dir / "src").mkdir()
        (self.dir / "src/x.py").write_text("x = 1\n", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=self.dir, check=True)
        subprocess.run(["git", "commit", "-qm", "base"], cwd=self.dir, check=True)
        os.chdir(self.dir)

    def tearDown(self):
        import os
        os.chdir(self._cwd)
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_capacidade_nova_sem_marcador_e_pendencia(self):
        (self.dir / "src/novo.py").write_text("def f(): pass\n", encoding="utf-8")
        cli.ACHADOS.clear()
        self.assertEqual(cli.main(["gate", "--classe", "feat"]), 1,
                         "residual sem responsável nomeado bloqueia")
        self.assertIn("SEV-030", cli.ACHADOS)

    def test_com_responsavel_nomeado_fica_condicionado(self):
        """É o desenho do residual: refinamento não bloqueia em documentação,
        mas alguém assume a emenda."""
        (self.dir / "src/novo.py").write_text("def f(): pass\n", encoding="utf-8")
        cli.ACHADOS.clear()
        self.assertEqual(
            cli.main(["gate", "--classe", "feat",
                      "--pendencia", "SEV-030=Diego Alvarez"]), 0)

    def test_controle_positivo_um_marcador_basta(self):
        """Exigir marcador em todo arquivo tocado seria burocracia por
        arquivo, e burocracia por arquivo é o portão que ninguém respeita."""
        (self.dir / "src/novo.py").write_text(
            "# @tca RF-014\ndef f(): pass\n", encoding="utf-8")
        (self.dir / "src/x.py").write_text("x = 2\n", encoding="utf-8")
        cli.ACHADOS.clear()
        self.assertEqual(cli.main(["gate", "--classe", "feat"]), 0)
        self.assertNotIn("SEV-030", cli.ACHADOS)

    def test_controle_negativo_classe_tecnica_nao_cobra(self):
        (self.dir / "src/novo.py").write_text("def f(): pass\n", encoding="utf-8")
        cli.ACHADOS.clear()
        self.assertEqual(cli.main(["gate", "--classe", "tecnico"]), 0)
        self.assertNotIn("SEV-030", cli.ACHADOS)

    def test_sem_mudanca_e_indeterminado_nao_aprovacao(self):
        self.assertIsNone(cli._mudanca_sem_requisito(self.dir))


class ORegistroEOPortaoCoincidem(unittest.TestCase):

    def test_as_dez_declaram_detector_e_escopo(self):
        for ident in AS_DEZ:
            s = severidade(ident)
            self.assertTrue(s["detectado_por"], ident)
            self.assertTrue(s.get("_escopo_do_detector", "").strip(),
                            f"{ident} sem escopo declarado")

    def test_os_niveis_nao_mudaram(self):
        """Dar detector não é afrouxar nem apertar: a linha foi declarada
        antes, por escrito, e o pagamento não a renegocia."""
        esperado = {"SEV-006": "bloqueante", "SEV-013": "bloqueante",
                    "SEV-026": "informativo", "SEV-028": "residual",
                    "SEV-030": "residual", "SEV-038": "bloqueante",
                    "SEV-039": "bloqueante", "SEV-041": "bloqueante",
                    "SEV-042": "bloqueante", "SEV-043": "bloqueante"}
        for ident, nivel in esperado.items():
            self.assertEqual(severidade(ident)["severidade"], nivel, ident)

    def test_o_limite_dos_tipos_de_lacuna_de_release_esta_escrito(self):
        """O comando reporta cinco tipos e só três têm severidade. Silenciar
        isso daria a impressão de cobertura completa do release."""
        escopo = severidade("SEV-043")["_escopo_do_detector"]
        self.assertIn("COMPONENTE", escopo)
        self.assertIn("ALCANCE", escopo)


class ATabelaDaMetodologiaConfereComOCodigo(unittest.TestCase):
    """A seção de severidade passou a listar o que cada comando colhe.

    Tabela escrita à mão sobre comportamento de código é a `§11` esperando
    acontecer de novo — e, ao redigir esta, a conferência pegou um erro na
    primeira versão: faltava a `SEV-036` na linha do `produto`. A trava varre o
    código e cobra a tabela.
    """

    FONTE = (RAIZ / "tca/bin/tca").read_text(encoding="utf-8")
    METODOLOGIA = (RAIZ / "tca/METODOLOGIA.md").read_text(encoding="utf-8")

    def corpo(self, nome):
        i = self.FONTE.index(f"def {nome}(")
        j = self.FONTE.find("\ndef ", i + 1)
        return self.FONTE[i:j if j > 0 else len(self.FONTE)]

    def emissoes_por_comando(self):
        import re
        helpers = {}
        for m in re.finditer(r"^def (_conferir_\w+)\(", self.FONTE, re.M):
            helpers[m.group(1)] = set(re.findall(r'"(SEV-\d+)"',
                                                 self.corpo(m.group(1))))
        fora = {}
        for m in re.finditer(r"^def cmd_(\w+)\(", self.FONTE, re.M):
            nome = m.group(1)
            c = self.corpo("cmd_" + nome)
            sevs = set(re.findall(r'_achado\(\s*"(SEV-\d+)"', c))
            for h, ids in helpers.items():
                if h + "(" in c:
                    sevs |= ids
            if sevs:
                fora[nome.replace("_", "-")] = sevs
        return fora

    def tabela(self):
        i = self.METODOLOGIA.index("O conjunto colhível é declarado e fechado")
        return self.METODOLOGIA[i:self.METODOLOGIA.index("Entrar nesse conjunto", i)]

    def test_toda_severidade_emitida_aparece_na_linha_do_seu_comando(self):
        import re
        tabela = self.tabela()
        linhas = {}
        for linha in tabela.splitlines():
            if not linha.startswith("| `"):
                continue
            cols = [c.strip() for c in linha.strip("|").split("|")]
            cmds = re.findall(r"`([\w-]+)`", cols[0])
            for c in cmds:
                linhas.setdefault(c, set()).update(re.findall(r"`(SEV-\d+)`", cols[1]))
        faltando = []
        for cmd, sevs in self.emissoes_por_comando().items():
            if cmd == "gate":
                continue          # é o portão, não entra no conjunto colhível
            declaradas = linhas.get(cmd)
            self.assertIsNotNone(declaradas, f"{cmd} emite achado e não está na tabela")
            for s in sorted(sevs - declaradas):
                faltando.append(f"{cmd}:{s}")
        self.assertEqual(faltando, [],
                         f"emitido no código e ausente da tabela: {faltando}")

    def test_controle_negativo_a_varredura_ve_emissao(self):
        """Se devolvesse vazio, a trava aprovaria qualquer tabela."""
        fora = self.emissoes_por_comando()
        self.assertGreaterEqual(len(fora), 10, f"só {sorted(fora)}")
        self.assertIn("SEV-039", fora.get("identidade", set()))

    def test_controle_negativo_a_tabela_nao_e_o_documento_inteiro(self):
        self.assertLess(len(self.tabela()), len(self.METODOLOGIA) / 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
