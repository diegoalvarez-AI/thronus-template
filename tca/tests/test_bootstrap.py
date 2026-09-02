#!/usr/bin/env python3
"""Testes de bootstrap e de registro de executores.

Biblioteca padrão apenas. Executar: python3 tca/tests/test_bootstrap.py

Duas teses:

**Projeto novo não nasce com stack.** `project init` cria a estrutura mínima e
para. Enquanto a arquitetura não for declarada, não há capability, não há
binding e o gate de arquitetura fica aguardando — não se inventa ambiente.

**O núcleo não conhece tecnologia.** Executores se declaram por manifesto e são
descobertos por varredura. Sem executor compatível o item exige ação humana, e
ação humana não é capability satisfeita.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent


def _carregar(nome, arquivo):
    spec = importlib.util.spec_from_loader(
        nome, importlib.machinery.SourceFileLoader(nome, str(PKG / arquivo)))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


nucleo = _carregar("tca_nucleo", "nucleo.py")
executores = _carregar("tca_executores", "executores.py")

ARQS = Path(__file__).resolve().parent / "arquiteturas"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def manifesto(self, *, arquivo=None, **campos) -> Path:
        base = {"executor_id": "exec-teste", "tipo": "SetupExecutor",
                "supported_capabilities": ["*"], "supported_binding_types": ["*"],
                "supported_control_types": [], "can_plan": True,
                "can_apply": True, "can_verify": False,
                "can_collect_evidence": False}
        base.update(campos)
        destino = self.tmp / "executores"
        destino.mkdir(exist_ok=True)
        caminho = destino / (arquivo or f"{base['executor_id']}.executor.json")
        caminho.write_text(json.dumps(base), encoding="utf-8")
        return caminho


# ── §E1, §E2, §E12 — bootstrap ───────────────────────────────────────────────
class TestProjectInit(Base):
    def test_cria_a_estrutura_minima(self):
        plano = nucleo.plano_de_bootstrap(self.tmp, projeto="P", perfil="nano")
        nucleo.aplicar_bootstrap(plano)
        for relativo in nucleo.ARTEFATOS_DE_BOOTSTRAP:
            self.assertTrue((self.tmp / relativo).exists(), relativo)

    def test_segunda_execucao_nao_duplica(self):
        p1 = nucleo.plano_de_bootstrap(self.tmp, projeto="P", perfil="nano")
        nucleo.aplicar_bootstrap(p1)
        conteudo = {r: (self.tmp / r).read_text(encoding="utf-8")
                    for r in nucleo.ARTEFATOS_DE_BOOTSTRAP}

        p2 = nucleo.plano_de_bootstrap(self.tmp, projeto="P", perfil="nano")
        self.assertEqual({i["acao"] for i in p2["itens"]}, {"NO_CHANGE"},
                         f"segunda execução mexeu: {p2['itens']}")
        nucleo.aplicar_bootstrap(p2)
        for relativo, antes in conteudo.items():
            self.assertEqual((self.tmp / relativo).read_text(encoding="utf-8"),
                             antes, f"{relativo} foi reescrito")

    def test_nao_infere_stack_nenhuma(self):
        nucleo.aplicar_bootstrap(
            nucleo.plano_de_bootstrap(self.tmp, projeto="P", perfil="enterprise"))
        entrada = json.loads(
            (self.tmp / nucleo.P_ARCH_IN).read_text(encoding="utf-8"))
        self.assertEqual(entrada["capabilities"], [])
        self.assertEqual(entrada["bindings"], [])
        self.assertEqual(entrada["constraints"], [])
        self.assertEqual(entrada["requisitos"], [])

    def test_gate_de_arquitetura_fica_aguardando(self):
        nucleo.aplicar_bootstrap(
            nucleo.plano_de_bootstrap(self.tmp, projeto="P", perfil="standard"))
        estado = json.loads(
            (self.tmp / nucleo.P_GATE_STATE).read_text(encoding="utf-8"))
        self.assertEqual(estado["gates"]["ARCHITECTURE_READY"], "AGUARDANDO")
        self.assertEqual(estado["gates"]["DEVELOPMENT_READY"], "AGUARDANDO")

    def test_sem_arquitetura_nenhuma_obrigacao_de_capability(self):
        nucleo.aplicar_bootstrap(
            nucleo.plano_de_bootstrap(self.tmp, projeto="P", perfil="enterprise"))
        entrada = json.loads(
            (self.tmp / nucleo.P_ARCH_IN).read_text(encoding="utf-8"))
        obrigacoes = nucleo.derivar_obrigacoes(
            entrada, catalogo=nucleo.catalogo(), politicas=nucleo.politicas(),
            perfil_cfg=nucleo.perfil("enterprise"))
        de_capability = [o for o in obrigacoes
                         if o["origin"] == "CAPABILITY_DERIVED"]
        self.assertEqual(de_capability, [],
                         "projeto sem arquitetura recebeu obrigação de stack")

    def test_configuracao_de_evidencia_nasce_sem_artifact_store(self):
        nucleo.aplicar_bootstrap(
            nucleo.plano_de_bootstrap(self.tmp, projeto="P", perfil="standard"))
        cfg = json.loads(
            (self.tmp / nucleo.P_EVIDENCIA_CFG).read_text(encoding="utf-8"))
        self.assertIsNone(cfg["artifact_store"],
                          "escolher provider de artefato é decisão do projeto")

    def test_metadata_preserva_projeto_existente(self):
        nucleo.aplicar_bootstrap(
            nucleo.plano_de_bootstrap(self.tmp, projeto="P", perfil="nano"))
        alvo = self.tmp / nucleo.P_PROJETO_META
        d = json.loads(alvo.read_text(encoding="utf-8"))
        d["campo_do_projeto"] = "valor que o template não pode remover"
        alvo.write_text(json.dumps(d), encoding="utf-8")

        p = nucleo.plano_de_bootstrap(self.tmp, projeto="P", perfil="nano")
        nucleo.aplicar_bootstrap(p)
        self.assertEqual(
            json.loads(alvo.read_text(encoding="utf-8"))["campo_do_projeto"],
            "valor que o template não pode remover")

    def test_status_do_bootstrap_e_consultavel(self):
        antes = nucleo.status_de_bootstrap(self.tmp)
        self.assertFalse(antes["completo"])
        nucleo.aplicar_bootstrap(
            nucleo.plano_de_bootstrap(self.tmp, projeto="P", perfil="nano"))
        depois = nucleo.status_de_bootstrap(self.tmp)
        self.assertTrue(depois["completo"])
        self.assertFalse(depois["arquitetura_declarada"])


# ── §E3 — arquitetura entra depois ───────────────────────────────────────────
class TestIngestPosterior(Base):
    def test_payload_deriva_da_arquitetura_declarada_depois(self):
        nucleo.aplicar_bootstrap(
            nucleo.plano_de_bootstrap(self.tmp, projeto="P", perfil="standard"))
        arquitetura = json.loads((ARQS / "gamma.json").read_text(encoding="utf-8"))
        (self.tmp / nucleo.P_ARCH_IN).write_text(
            json.dumps(arquitetura), encoding="utf-8")

        obrigacoes = nucleo.derivar_obrigacoes(
            arquitetura, catalogo=nucleo.catalogo(),
            politicas=nucleo.politicas(), perfil_cfg=nucleo.perfil("standard"))
        capabilities = {c for o in obrigacoes for c in o["capabilities"]}
        self.assertIn("object_storage", capabilities)
        self.assertTrue(nucleo.status_de_bootstrap(self.tmp)["arquitetura_declarada"])

    def test_projeto_simples_nao_recebe_capability_inexistente(self):
        arquitetura = json.loads((ARQS / "alpha.json").read_text(encoding="utf-8"))
        obrigacoes = nucleo.derivar_obrigacoes(
            arquitetura, catalogo=nucleo.catalogo(),
            politicas=nucleo.politicas(), perfil_cfg=nucleo.perfil("enterprise"))
        capabilities = {c for o in obrigacoes for c in o["capabilities"]}
        self.assertEqual(capabilities, {"frontend_runtime"})


# ── §E4, §E5, §E8, §E9 — registro e resolução ────────────────────────────────
class TestRegistro(Base):
    def test_descobre_manifesto_por_varredura(self):
        self.manifesto(executor_id="exec-a")
        self.manifesto(executor_id="exec-b")
        registro = executores.descobrir([self.tmp / "executores"])
        self.assertEqual(sorted(registro), ["exec-a", "exec-b"])

    def test_manifesto_incompleto_e_recusado(self):
        destino = self.tmp / "executores"
        destino.mkdir(exist_ok=True)
        (destino / "quebrado.executor.json").write_text(
            json.dumps({"executor_id": "x"}), encoding="utf-8")
        with self.assertRaises(executores.ManifestoInvalido):
            executores.descobrir([destino])

    def test_executor_compativel_e_selecionado(self):
        self.manifesto(executor_id="exec-db",
                       supported_capabilities=["relational_database"])
        registro = executores.descobrir([self.tmp / "executores"])
        achado = executores.resolver(registro, tipo="SetupExecutor",
                                     capability="relational_database",
                                     binding_type="qualquer",
                                     habilidade="can_apply")
        self.assertEqual(achado["executor_id"], "exec-db")

    def test_executor_incompativel_nao_e_selecionado(self):
        self.manifesto(executor_id="exec-db",
                       supported_capabilities=["relational_database"])
        registro = executores.descobrir([self.tmp / "executores"])
        self.assertIsNone(executores.resolver(
            registro, tipo="SetupExecutor", capability="queue_or_broker",
            binding_type="qualquer", habilidade="can_apply"))

    def test_habilidade_ausente_nao_e_selecionada(self):
        self.manifesto(executor_id="exec-so-plano", can_apply=False)
        registro = executores.descobrir([self.tmp / "executores"])
        self.assertIsNone(executores.resolver(
            registro, tipo="SetupExecutor", capability="cache",
            binding_type="qualquer", habilidade="can_apply"))

    def test_tipo_errado_nao_e_selecionado(self):
        self.manifesto(executor_id="exec-verif", tipo="VerificationExecutor")
        registro = executores.descobrir([self.tmp / "executores"])
        self.assertIsNone(executores.resolver(
            registro, tipo="SetupExecutor", capability="cache",
            binding_type="qualquer", habilidade="can_apply"))

    def test_dois_compativeis_resolvem_deterministicamente(self):
        self.manifesto(executor_id="exec-generico")
        self.manifesto(executor_id="exec-especifico",
                       supported_capabilities=["cache"])
        registro = executores.descobrir([self.tmp / "executores"])
        escolhas = {executores.resolver(
            registro, tipo="SetupExecutor", capability="cache",
            binding_type="qualquer", habilidade="can_apply")["executor_id"]
            for _ in range(5)}
        self.assertEqual(escolhas, {"exec-especifico"},
                         "o mais específico vence, sempre o mesmo")

    def test_ordem_de_varredura_nao_decide(self):
        """O específico vence mesmo varrido depois do genérico.

        Sem esta trava, `achados[0]` passa por coincidência: nos casos em que a
        ordem alfabética já coincide com a resposta certa, devolver o primeiro
        parece resolução determinística e não é.
        """
        self.manifesto(arquivo="001-primeiro.executor.json",
                       executor_id="exec-generico")
        self.manifesto(arquivo="999-ultimo.executor.json",
                       executor_id="exec-especifico",
                       supported_capabilities=["cache"])
        registro = executores.descobrir([self.tmp / "executores"])
        self.assertEqual(list(registro), ["exec-generico", "exec-especifico"],
                         "a varredura precisa entregar o genérico primeiro")
        self.assertEqual(executores.resolver(
            registro, tipo="SetupExecutor", capability="cache",
            binding_type="qualquer", habilidade="can_apply")["executor_id"],
            "exec-especifico")

    def test_empate_resolve_por_identificador_e_nao_por_varredura(self):
        self.manifesto(arquivo="001-primeiro.executor.json",
                       executor_id="exec-zz", supported_capabilities=["cache"])
        self.manifesto(arquivo="999-ultimo.executor.json",
                       executor_id="exec-aa", supported_capabilities=["cache"])
        registro = executores.descobrir([self.tmp / "executores"])
        self.assertEqual(list(registro), ["exec-zz", "exec-aa"])
        self.assertEqual(executores.resolver(
            registro, tipo="SetupExecutor", capability="cache",
            binding_type="qualquer", habilidade="can_apply")["executor_id"],
            "exec-aa")

    def test_empate_resolve_por_identificador(self):
        self.manifesto(executor_id="exec-zz", supported_capabilities=["cache"])
        self.manifesto(executor_id="exec-aa", supported_capabilities=["cache"])
        registro = executores.descobrir([self.tmp / "executores"])
        self.assertEqual(executores.resolver(
            registro, tipo="SetupExecutor", capability="cache",
            binding_type="qualquer", habilidade="can_apply")["executor_id"],
            "exec-aa")

    def test_registro_nao_conhece_tecnologia_concreta(self):
        fonte = (PKG / "executores.py").read_text(encoding="utf-8").lower()
        proibidos = ("postgres", "mysql", "redis", "celery", "django", "kafka",
                     "rabbitmq", "mongo", "s3", "minio", "kubernetes", "docker",
                     "terraform", "ansible", "aws", "gcp", "azure")
        self.assertEqual(sorted(t for t in proibidos if t in fonte), [])


# ── §E6, §E7, §E11 — ausência de executor ────────────────────────────────────
class TestAusenciaDeExecutor(Base):
    def arquitetura(self, capability):
        return {"schema": "tca/architecture-input/1", "projeto": "T",
                "perfil": "standard",
                "capabilities": [{"capability": capability,
                                  "source_ref": "ADR-T"}],
                "bindings": [{"capability": capability,
                              "implementacao": "implementacao-do-projeto",
                              "config": {}, "source_ref": "ADR-T"}],
                "constraints": [], "requisitos": []}

    def _plano(self, capability, registro):
        entrada = self.arquitetura(capability)
        obrigacoes = nucleo.derivar_obrigacoes(
            entrada, catalogo=nucleo.catalogo(), politicas=nucleo.politicas(),
            perfil_cfg=nucleo.perfil("standard"))
        return nucleo.planejar_setup(obrigacoes, entrada, {},
                                     executores=registro)

    def test_sem_executor_exige_acao_manual(self):
        plano = self._plano("object_storage", {})
        item = next(i for i in plano["itens"]
                    if i["id"] == "binding:object_storage")
        self.assertEqual(item["acao"], "MANUAL_ACTION_REQUIRED")
        self.assertFalse(item["satisfeito"])

    def test_acao_manual_nao_satisfaz_gate_critico(self):
        entrada = self.arquitetura("artifact_storage")
        obrigacoes = nucleo.derivar_obrigacoes(
            entrada, catalogo=nucleo.catalogo(), politicas=nucleo.politicas(),
            perfil_cfg=nucleo.perfil("standard"))
        plano = nucleo.planejar_setup(obrigacoes, entrada, {}, executores={})
        avaliacao = nucleo.avaliar_gate_com_setup(
            obrigacoes, plano, gate="ENVIRONMENT_BASELINE_READY",
            controles={}, evidencias={})
        self.assertEqual(avaliacao["estado"], "BLOCKED")
        motivos = {i["motivo"] for i in avaliacao["itens"]}
        self.assertIn("ação manual pendente", motivos)

    def test_artifact_store_sem_adapter_nao_cai_para_o_versionamento(self):
        plano = self._plano("artifact_storage", {})
        item = next(i for i in plano["itens"]
                    if i["id"] == "binding:artifact_storage")
        self.assertEqual(item["acao"], "MANUAL_ACTION_REQUIRED")
        self.assertNotIn("destino_no_versionamento", item)
        self.assertFalse(item["satisfeito"])

    def test_com_adapter_o_setup_e_automatizavel(self):
        self.manifesto(executor_id="adapter-de-artefato",
                       tipo="ArtifactStoreAdapter",
                       supported_capabilities=["artifact_storage"])
        registro = executores.descobrir([self.tmp / "executores"])
        plano = self._plano("artifact_storage", registro)
        item = next(i for i in plano["itens"]
                    if i["id"] == "binding:artifact_storage")
        self.assertEqual(item["acao"], "CREATE")
        self.assertEqual(item["executor"], "adapter-de-artefato")

    def test_segunda_execucao_do_setup_com_executor_converge(self):
        self.manifesto(executor_id="exec-tudo")
        registro = executores.descobrir([self.tmp / "executores"])
        entrada = self.arquitetura("cache")
        obrigacoes = nucleo.derivar_obrigacoes(
            entrada, catalogo=nucleo.catalogo(), politicas=nucleo.politicas(),
            perfil_cfg=nucleo.perfil("standard"))
        p1 = nucleo.planejar_setup(obrigacoes, entrada, {}, registro)
        estado = nucleo.aplicar_setup(p1, {"cache": lambda i: {"ok": True}})
        p2 = nucleo.planejar_setup(obrigacoes, entrada, estado, registro)
        self.assertEqual({i["acao"] for i in p2["itens"]}, {"NO_CHANGE"})


if __name__ == "__main__":
    unittest.main(verbosity=1)
