#!/usr/bin/env python3
"""Núcleo de derivação da TCA — metodologia × arquitetura do projeto.

Biblioteca padrão apenas. A TCA governa projetos de stacks que ela não conhece
e não pode impor runtime a nenhum deles.

**A tese.** Obrigação não nasce de perfil. Nasce de fonte normativa declarada
pelo projeto, e são quatro:

    requisitos (PRD/RNF)  +  arquitetura (ADR/capabilities)
      +  políticas (segurança/governança/compliance)  +  perfil (rigor)
                              ↓
                    obrigações, cada uma com origem

Derivar só por capability produziria metade das obrigações e perderia a outra
metade: um requisito de acessibilidade vale sem que exista capability alguma
chamada `accessibility`. Por isso `REQUIREMENT_DERIVED` não exige binding, e
por isso `COMPOSITE` guarda as fontes **separadas** — saber qual metade depende
de tecnologia é o que permite invalidar a evidência certa quando a tecnologia
troca.

O que este módulo nunca faz: nomear tecnologia, presumir capability que a
arquitetura não declarou, ou tratar ausência de executor como capability
satisfeita.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parent
RAIZ = PKG_DIR.parent

#: Origem de uma obrigação. Derivada das fontes, nunca declarada à mão.
ORIGENS = ("CAPABILITY_DERIVED", "REQUIREMENT_DERIVED", "POLICY_DERIVED",
           "PROFILE_DERIVED", "COMPOSITE")

TIPOS_DE_FONTE = ("CAPABILITY", "REQUIREMENT", "POLICY", "PROFILE")

#: Formas de dizer "esta capability não entra". Todas exigem proveniência.
TIPOS_DE_CONSTRAINT = ("EXPLICIT_NON_REQUIREMENT", "PROHIBITED_BINDING",
                       "OUT_OF_SCOPE")

#: Artefatos que `project init` cria. Nenhum deles declara tecnologia.
P_PROJETO_META = "tca.project.json"
P_ARCH_IN = "docs/ThronusSpec/01_Planejamento/architecture_input.json"
P_EVIDENCIA_CFG = "docs/ThronusSpec/02_Setup/evidence_config.json"
P_GATE_STATE = "docs/ThronusSpec/02_Setup/gate_state.json"
P_SETUP_STATE = "docs/ThronusSpec/02_Setup/setup_state.json"
P_ENTREGA_ESTADO = "docs/ThronusSpec/02_Setup/delivery_state.json"
P_INDEX = "docs/ThronusSpec/03_Desenvolvimento/payload_index.json"

#: `payload_index.json` entra porque é o marcador de raiz que os demais comandos
#: procuram: sem ele o projeto recém-criado não é reconhecido como projeto TCA.
ARTEFATOS_DE_BOOTSTRAP = (P_PROJETO_META, P_ARCH_IN, P_EVIDENCIA_CFG,
                          P_GATE_STATE, P_SETUP_STATE, P_ENTREGA_ESTADO,
                          P_INDEX)

#: Acima disto, teste não começa sozinho (política de teste longo).
LIMITE_DE_EXECUCAO_AUTOMATICA_S = 300


class ArquiteturaInconsistente(Exception):
    """A entrada arquitetural se contradiz ou omite proveniência."""


class ProbeInvalido(Exception):
    """Probe sem contrato: não declara o que mede nem o que considera sucesso."""


# ── Carga do canon ───────────────────────────────────────────────────────────
def _json(caminho: Path) -> dict:
    return json.loads(caminho.read_text(encoding="utf-8"))


def _sem_notas(d: dict) -> dict:
    return {k: v for k, v in d.items() if not k.startswith("_")}


def catalogo() -> dict:
    return _sem_notas(_json(PKG_DIR / "capabilities.json"))


def politicas() -> dict:
    return _sem_notas(_json(PKG_DIR / "politicas.json"))


def _lifecycle() -> dict:
    return _json(PKG_DIR / "lifecycle.json")


GATES = tuple(g["id"] for g in _lifecycle()["gates"])


def perfil(nome: str) -> dict:
    caminho = RAIZ / "profiles" / f"{nome}.json"
    if not caminho.exists():
        raise ArquiteturaInconsistente(f"perfil desconhecido: {nome}")
    return _json(caminho)


def _indice_de_gate(gate: str) -> int:
    if gate not in GATES:
        raise ArquiteturaInconsistente(f"gate desconhecido: {gate}")
    return GATES.index(gate)


def _mais_cedo(a: str, b: str) -> str:
    """Obrigação exigida por duas fontes vale a partir do gate mais cedo."""
    return a if _indice_de_gate(a) <= _indice_de_gate(b) else b


# ── Derivação ────────────────────────────────────────────────────────────────
def _validar_constraints(entrada: dict) -> set[str]:
    proibidas: set[str] = set()
    for c in entrada.get("constraints", []):
        if not c.get("source_ref"):
            raise ArquiteturaInconsistente(
                f"constraint sobre {c.get('capability')} sem source_ref: "
                "restrição sem proveniência não é decisão arquitetural")
        if c.get("kind") not in TIPOS_DE_CONSTRAINT:
            raise ArquiteturaInconsistente(
                f"constraint com kind inválido: {c.get('kind')}")
        proibidas.add(c["capability"])
    return proibidas


def _capabilities_declaradas(entrada: dict, proibidas: set[str]) -> dict[str, str]:
    declaradas: dict[str, str] = {}
    for c in entrada.get("capabilities", []):
        nome = c["capability"]
        if nome in proibidas:
            raise ArquiteturaInconsistente(
                f"{nome} é declarada e restringida ao mesmo tempo: a arquitetura "
                "precisa decidir antes que a metodologia derive")
        if not c.get("source_ref"):
            raise ArquiteturaInconsistente(f"capability {nome} sem source_ref")
        declaradas[nome] = c["source_ref"]
    return declaradas


def _politicas_aplicaveis(perfil_cfg: dict, todas: dict, declaradas: dict,
                          release_humano: bool = False) -> list[str]:
    escolhidas = perfil_cfg.get("politicas", list(todas))
    aplicaveis = []
    for nome in escolhidas:
        p = todas.get(nome)
        if not p:
            raise ArquiteturaInconsistente(f"política desconhecida: {nome}")
        cond = p.get("aplica_se", {})
        if (cond.get("sempre") or cond.get("capability") in declaradas
                or (cond.get("release_humano") and release_humano)):
            aplicaveis.append(nome)
    return aplicaveis


def derivar_obrigacoes(entrada: dict, *, catalogo: dict, politicas: dict,
                       perfil_cfg: dict) -> list[dict]:
    """Obrigações do projeto, com origem e proveniência por fonte.

    Determinística: mesma entrada, mesma saída, na mesma ordem.
    """
    proibidas = _validar_constraints(entrada)
    declaradas = _capabilities_declaradas(entrada, proibidas)
    vinculadas = {b["capability"] for b in entrada.get("bindings", [])}

    # id da obrigação → {"fontes": [...], "lifecycle": str}
    acumulado: dict[str, dict] = {}

    def somar(obrigacao: str, tipo: str, ref: str, source_ref: str,
              lifecycle: str) -> None:
        registro = acumulado.setdefault(
            obrigacao, {"fontes": [], "lifecycle": lifecycle})
        registro["lifecycle"] = _mais_cedo(registro["lifecycle"], lifecycle)
        fonte = {"tipo": tipo, "ref": ref, "source_ref": source_ref}
        if fonte not in registro["fontes"]:
            registro["fontes"].append(fonte)

    # 1. arquitetura
    for nome, source_ref in declaradas.items():
        definicao = catalogo.get(nome)
        if definicao is None:
            raise ArquiteturaInconsistente(
                f"capability fora do catálogo: {nome}")
        for obrigacao, lifecycle in definicao["obrigacoes"].items():
            somar(obrigacao, "CAPABILITY", nome, source_ref, lifecycle)

    # 2. requisitos — valem sem capability e sem binding
    for requisito in entrada.get("requisitos", []):
        if not requisito.get("source_ref"):
            raise ArquiteturaInconsistente(
                f"requisito {requisito.get('id')} sem source_ref")
        for obrigacao in requisito.get("obrigacoes", []):
            somar(obrigacao, "REQUIREMENT", requisito["id"],
                  requisito["source_ref"],
                  requisito.get("lifecycle", "DEVELOPMENT_READY"))

    # 3. políticas
    for nome in _politicas_aplicaveis(perfil_cfg, politicas, declaradas,
                                      _release_humano(entrada)):
        p = politicas[nome]
        for obrigacao, lifecycle in p["obrigacoes"].items():
            somar(obrigacao, "POLICY", nome, f"tca/politicas.json#{nome}",
                  lifecycle)

    # 4. perfil — só o que é genuinamente transversal
    for obrigacao, decl in perfil_cfg.get("obrigacoes_transversais", {}).items():
        if "capability" in decl:
            raise ArquiteturaInconsistente(
                f"obrigação de perfil {obrigacao} depende de capability: "
                "perfil declara rigor, não presume stack")
        if not decl.get("transversal_porque", "").strip():
            raise ArquiteturaInconsistente(
                f"obrigação de perfil {obrigacao} sem justificativa de "
                "transversalidade")
        somar(obrigacao, "PROFILE", perfil_cfg["perfil"],
              f"profiles/{perfil_cfg['perfil']}.json#{obrigacao}",
              decl.get("lifecycle", "DEVELOPMENT_READY"))

    saida = []
    for obrigacao in sorted(acumulado):
        registro = acumulado[obrigacao]
        fontes = sorted(registro["fontes"], key=lambda f: (f["tipo"], f["ref"]))
        tipos = {f["tipo"] for f in fontes}
        origem = "COMPOSITE" if len(tipos) > 1 else f"{next(iter(tipos))}_DERIVED"
        capabilities = sorted({f["ref"] for f in fontes
                               if f["tipo"] == "CAPABILITY"})
        saida.append({
            "id": obrigacao,
            "origin": origem,
            "fontes": fontes,
            "lifecycle": registro["lifecycle"],
            "capabilities": capabilities,
            "exige_binding": bool(capabilities),
            "bindings_ausentes": sorted(set(capabilities) - vinculadas),
        })
    return saida


# ── Versão e delta de arquitetura ────────────────────────────────────────────
def _normalizar(entrada: dict) -> dict:
    """Só o que tem efeito arquitetural. Prosa e ordem não contam."""
    return {
        "capabilities": sorted(c["capability"]
                               for c in entrada.get("capabilities", [])),
        "bindings": sorted(
            ({"capability": b["capability"],
              "implementacao": b["implementacao"],
              "config": b.get("config", {})}
             for b in entrada.get("bindings", [])),
            key=lambda b: b["capability"]),
        "constraints": sorted(
            ({"capability": c["capability"], "kind": c["kind"]}
             for c in entrada.get("constraints", [])),
            key=lambda c: c["capability"]),
        "requisitos": sorted(
            ({"id": r["id"], "obrigacoes": sorted(r.get("obrigacoes", []))}
             for r in entrada.get("requisitos", [])),
            key=lambda r: r["id"]),
        "perfil": entrada.get("perfil"),
    }


def versao_de_arquitetura(entrada: dict) -> str:
    canonico = json.dumps(_normalizar(entrada), sort_keys=True,
                          ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonico.encode("utf-8")).hexdigest()[:16]


def _por_capability(normalizado: dict) -> dict[str, dict]:
    indice = {c: {"capability": c, "binding": None}
              for c in normalizado["capabilities"]}
    for b in normalizado["bindings"]:
        indice.setdefault(b["capability"],
                          {"capability": b["capability"], "binding": None})
        indice[b["capability"]]["binding"] = b
    return indice


def delta_de_arquitetura(anterior: dict, atual: dict) -> dict:
    """Delta localizado: só o que mudou, e só a capability que mudou."""
    a, b = _normalizar(anterior), _normalizar(atual)
    ia, ib = _por_capability(a), _por_capability(b)
    fonte_atual = {c["capability"]: c.get("source_ref", "")
                   for c in atual.get("capabilities", [])}
    fonte_anterior = {c["capability"]: c.get("source_ref", "")
                      for c in anterior.get("capabilities", [])}

    delta = {"ADDED": [], "CHANGED": [], "REMOVED": [], "UNCHANGED": []}
    for nome in sorted(set(ia) | set(ib)):
        if nome not in ia:
            delta["ADDED"].append({"capability": nome, "estado": "ADDED",
                                   "source_ref": fonte_atual.get(nome, "")})
        elif nome not in ib:
            delta["REMOVED"].append({"capability": nome, "estado": "RETIRED",
                                     "source_ref": fonte_anterior.get(nome, "")})
        elif ia[nome] != ib[nome]:
            delta["CHANGED"].append({"capability": nome, "estado": "CHANGED",
                                     "de": ia[nome]["binding"],
                                     "para": ib[nome]["binding"],
                                     "source_ref": fonte_atual.get(nome, "")})
        else:
            delta["UNCHANGED"].append({"capability": nome, "estado": "UNCHANGED"})

    requisitos_mudaram = a["requisitos"] != b["requisitos"]
    delta["requisitos"] = "CHANGED" if requisitos_mudaram else "UNCHANGED"
    delta["versao_anterior"] = versao_de_arquitetura(anterior)
    delta["versao_atual"] = versao_de_arquitetura(atual)
    delta["vazio"] = (not delta["ADDED"] and not delta["CHANGED"]
                      and not delta["REMOVED"] and not requisitos_mudaram)
    return delta


def reavaliar_evidencia(delta: dict, controles: dict,
                        estados: dict) -> dict[str, str]:
    """Evidência só é invalidada pelo que ela declara depender."""
    afetadas = {i["capability"] for i in
                delta["ADDED"] + delta["CHANGED"] + delta["REMOVED"]}
    novo = dict(estados)
    for control_id, definicao in controles.items():
        depende = set(definicao.get("depends_on", []))
        if depende & afetadas:
            novo[control_id] = "REQUIRES_RECHECK"
    return novo


# ── Setup convergente ────────────────────────────────────────────────────────
def _assinatura(binding: dict) -> str:
    canonico = json.dumps({"implementacao": binding["implementacao"],
                           "config": binding.get("config", {})},
                          sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonico.encode("utf-8")).hexdigest()[:16]


def _resolver_executor(executores, capability: str,
                       implementacao: str | None) -> str | None:
    """Aceita registro de manifesto ou mapa simples de callables.

    O mapa existe para teste e para quem injeta executor em memória; o registro
    é o caminho normal, descoberto por varredura.
    """
    if not executores:
        return None
    entrada = executores.get(capability)
    if entrada is not None and not isinstance(entrada, dict):
        return capability          # mapa capability → callable
    from importlib.machinery import SourceFileLoader
    from importlib.util import module_from_spec, spec_from_loader
    spec = spec_from_loader("tca_executores",
                            SourceFileLoader("tca_executores",
                                             str(PKG_DIR / "executores.py")))
    reg = module_from_spec(spec)
    spec.loader.exec_module(reg)
    for tipo in ("ArtifactStoreAdapter", "SetupExecutor"):
        achado = reg.resolver(executores, tipo=tipo, habilidade="can_apply",
                              capability=capability,
                              binding_type=implementacao)
        if achado:
            return achado["executor_id"]
    return None


def planejar_setup(obrigacoes: list[dict], entrada: dict, estado_atual: dict,
                   executores: dict, *,
                   estado_de_entrega: dict | None = None) -> dict:
    """Estado atual + estado desejado → plano. Nada é aplicado aqui."""
    itens = []
    for binding in sorted(entrada.get("bindings", []),
                          key=lambda b: b["capability"]):
        capability = binding["capability"]
        assinatura = _assinatura(binding)
        atual = estado_atual.get(capability)
        executor = _resolver_executor(executores, capability,
                                      binding.get("implementacao"))
        if atual == assinatura:
            acao, satisfeito = "NO_CHANGE", True
        elif executor is None:
            # Sem quem saiba fazer, a TCA não inventa comando. Pede a pessoa —
            # e pedir não é ter feito.
            acao, satisfeito = "MANUAL_ACTION_REQUIRED", False
        elif atual is None:
            acao, satisfeito = "CREATE", False
        else:
            acao, satisfeito = "UPDATE", False
        item = {"id": f"binding:{capability}", "capability": capability,
                "acao": acao, "satisfeito": satisfeito,
                "assinatura": assinatura,
                "source_ref": binding.get("source_ref", "")}
        if executor is not None:
            item["executor"] = executor
        itens.append(item)

    # DeliverySurfaceRequirements entram no plano: superfície ausente é item de
    # setup, não descoberta tardia na véspera da homologação.
    for r in requisitos_de_superficie(entrada, estado=estado_de_entrega):
        if r["estado"] != "VERIFIED":
            itens.append({"id": f"entrega:{r['id']}", "capability": None,
                          "acao": "BLOCKED", "satisfeito": False,
                          "motivo": f"superfície {r['dimensao']} ausente",
                          "dimensao": r["dimensao"], "uc": r["uc"],
                          "lifecycle": r["lifecycle"]})

    for o in obrigacoes:
        if o["bindings_ausentes"]:
            itens.append({"id": f"obrigacao:{o['id']}", "capability": None,
                          "acao": "BLOCKED", "satisfeito": False,
                          "motivo": "binding ausente",
                          "bindings_ausentes": o["bindings_ausentes"],
                          "lifecycle": o["lifecycle"]})

    return {"itens": sorted(itens, key=lambda i: i["id"]),
            "estado_atual": dict(estado_atual),
            "versao_de_arquitetura": versao_de_arquitetura(entrada)}


def aplicar_setup(plano: dict, executores: dict) -> dict:
    """Aplica só o delta. Item satisfeito não é tocado."""
    estado = dict(plano["estado_atual"])
    for item in plano["itens"]:
        if item["acao"] not in ("CREATE", "UPDATE"):
            continue
        executor = executores.get(item["capability"])
        if not callable(executor):
            continue      # registro de manifesto não executa nada por si
        resultado = executor(item)
        if resultado and resultado.get("ok"):
            estado[item["capability"]] = item["assinatura"]
    return estado


# ── Gates ────────────────────────────────────────────────────────────────────
def _obrigacoes_do_gate(obrigacoes: list[dict], gate: str) -> list[dict]:
    limite = _indice_de_gate(gate)
    return [o for o in obrigacoes if _indice_de_gate(o["lifecycle"]) <= limite]


def avaliar_gate(obrigacoes: list[dict], *, gate: str, controles: dict,
                 evidencias: dict) -> dict:
    """Avalia apenas o que já é exigido neste gate. Nada de cobrar produção
    durante desenvolvimento."""
    itens = []
    for o in _obrigacoes_do_gate(obrigacoes, gate):
        if o["bindings_ausentes"]:
            estado, motivo = "BLOCKED", "binding ausente"
        elif o["id"] not in controles:
            estado, motivo = "SEM_CONTROLE", "obrigação sem verificação declarada"
        elif evidencias.get(o["id"]) == "FAIL":
            estado, motivo = "FAIL", "verificação reprovando"
        elif o["id"] not in evidencias:
            estado, motivo = "SEM_EVIDENCIA", "controle declarado sem evidência"
        else:
            estado, motivo = "OK", ""
        itens.append({"id": o["id"], "estado": estado, "motivo": motivo,
                      "lifecycle": o["lifecycle"], "origin": o["origin"]})

    estados = {i["estado"] for i in itens}
    if "BLOCKED" in estados or "FAIL" in estados:
        geral = "BLOCKED"
    elif estados - {"OK"}:
        geral = "INCOMPLETO"
    else:
        geral = "OK"
    return {"gate": gate, "estado": geral, "itens": itens}


def sevs_do_gate(obrigacoes: list[dict], *, gate: str, controles: dict,
                 evidencias: dict) -> list[dict]:
    """SEV é exceção, não backlog.

    Controle de gate posterior ainda não executado não abre SEV: ele nem é
    exigido ainda. Foi essa confusão que transformou pendência de produção em
    campanha de auditoria durante desenvolvimento.
    """
    avaliacao = avaliar_gate(obrigacoes, gate=gate, controles=controles,
                             evidencias=evidencias)
    mapa = {"BLOCKED": "SEV-036", "FAIL": "SEV-035",
            "SEM_CONTROLE": "SEV-034", "SEM_EVIDENCIA": "SEV-034"}
    return [{"sev": mapa[i["estado"]], "obrigacao": i["id"],
             "lifecycle": i["lifecycle"], "motivo": i["motivo"]}
            for i in avaliacao["itens"] if i["estado"] in mapa]


# ── Política de teste longo ──────────────────────────────────────────────────
def decidir_execucao(controle: dict, *, gate_corrente: str, autorizados=(),
                     control_id: str | None = None) -> dict:
    """Teste longo não começa sozinho, e teste de gate futuro não bloqueia hoje."""
    exigido = controle.get("gate_required", gate_corrente)
    if _indice_de_gate(exigido) > _indice_de_gate(gate_corrente):
        return {"acao": "ADIAR", "porque": f"exigido só em {exigido}"}

    duracao = int(controle.get("estimated_duration", 0))
    if duracao <= LIMITE_DE_EXECUCAO_AUTOMATICA_S or control_id in autorizados:
        return {"acao": "EXECUTAR", "duracao": duracao}

    return {"acao": "STOP_AND_ASK", "reportar": {
        "control_id": control_id,
        "duracao": duracao,
        "gate": exigido,
        "necessidade": f"obrigatório para fechar {exigido}",
        "alternativa": controle.get("alternativa_curta"),
        "impacto": {
            "pode_rodar_em_paralelo": bool(controle.get("can_run_async")),
            "bloqueia_desenvolvimento": bool(
                controle.get("can_block_development")),
        }}}


# ── Contrato de probe ────────────────────────────────────────────────────────
_STATUS_NU = re.compile(r"^\s*status\s*(==|!=|<|>|<=|>=)\s*\d+\s*$")


def validar_probe(probe: dict) -> dict:
    """Probe sem predicado explícito mede o que o autor imaginou, não o contrato.

    Comparação de status sozinha não descreve comportamento esperado: foi assim
    que uma rota que responde 422 por contrato virou 100% de erro num relatório
    de carga.
    """
    for campo in ("expected_behavior", "success_predicate", "failure_predicate",
                  "measurement_method"):
        if not str(probe.get(campo, "")).strip():
            raise ProbeInvalido(f"probe sem {campo}")
    # A trava é sobre o sucesso. Falha declarada como negação do status é
    # legítima; sucesso declarado assim é que não diz nada sobre o contrato.
    if _STATUS_NU.match(str(probe["success_predicate"])):
        raise ProbeInvalido(
            "success_predicate compara só o status: declare o que a resposta "
            "deve conter, não apenas que houve resposta")
    return probe


# ── Bootstrap de projeto ─────────────────────────────────────────────────────
def _artefato_inicial(relativo: str, projeto: str, perfil: str) -> dict:
    """Conteúdo mínimo. Nenhum deles escolhe tecnologia."""
    if relativo == P_PROJETO_META:
        return {"schema": "tca/project-metadata/1", "projeto": projeto,
                "perfil": perfil, "comandos": {}, "verificacoes": {}}
    if relativo == P_ARCH_IN:
        return {
            "schema": "tca/architecture-input/1",
            "projeto": projeto,
            "perfil": perfil,
            "status": "AGUARDANDO_ARQUITETURA",
            "_como_preencher": (
                "capabilities e bindings vêm dos ADRs deste projeto; "
                "requisitos vêm do PRD/RNF. Enquanto estiverem vazios, nenhuma "
                "obrigação de stack é derivada e o gate ARCHITECTURE_READY "
                "permanece aguardando."),
            "capabilities": [], "bindings": [], "constraints": [],
            "requisitos": [], "casos_de_uso": [],
        }
    if relativo == P_EVIDENCIA_CFG:
        return {
            "schema": "tca/evidence-config/1",
            "artifact_store": None,
            "_artifact_store": (
                "capability `artifact_storage` com binding declarado pelo "
                "projeto. Sem adapter compatível a entrega é manual — e manual "
                "não satisfaz o gate. Versionamento nunca é destino de fallback."),
            "aviso_bytes": 10485760,
            "bloqueio_bytes": 52428800,
            "excecoes": [],
        }
    if relativo == P_GATE_STATE:
        return {"schema": "tca/gate-state/1",
                "gates": {g: "AGUARDANDO" for g in GATES}}
    if relativo == P_SETUP_STATE:
        return {"schema": "tca/setup-state/1", "versao_de_arquitetura": None,
                "bindings": {}}
    if relativo == P_ENTREGA_ESTADO:
        return {
            "schema": "tca/delivery-state/1",
            "_nota": ("Estado por caso de uso e dimensão, na forma "
                      "\"UC-NNN:DIMENSAO\": VERIFIED|DECLARED|MISSING. "
                      "Dimensão exigida que não esteja VERIFIED impede o caso "
                      "de uso de ser DELIVERED."),
            "dimensoes": {},
        }
    if relativo == P_INDEX:
        return {
            "metodologia": "Thronus Context Architecture (TCA) v2",
            "projeto": projeto,
            "arquitetura_e_padroes": {
                "_nota": ("Preenchido a partir do architecture_input do projeto. "
                          "A TCA não escolhe stack: estes campos só existem "
                          "depois que os ADRs existirem."),
            },
            "estado_da_trilha": {
                "modulo": projeto, "perfil": perfil,
                "fase_atual": "DISCOVERY",
                "proximo_gate": "ARCHITECTURE_READY",
                "micro_spec_ativa": None,
                "ultima_micro_spec_concluida": None,
            },
            "payloads_arquivados": [],
        }
    raise ArquiteturaInconsistente(f"artefato de bootstrap desconhecido: {relativo}")


def plano_de_bootstrap(raiz, *, projeto: str, perfil: str) -> dict:
    """Estrutura mínima de projeto novo. Nada além dela.

    Sem arquitetura declarada não há capability, não há binding e não há
    ambiente a provisionar. O gate fica aguardando — inventar stack aqui seria
    escolher pelo cliente.
    """
    raiz = Path(raiz)
    perfil_cfg = perfil_ou_erro(perfil)
    itens = []
    for relativo in ARTEFATOS_DE_BOOTSTRAP:
        alvo = raiz / relativo
        acao = "NO_CHANGE" if alvo.exists() else "CREATE"
        itens.append({"id": relativo, "acao": acao,
                      "conteudo": None if acao == "NO_CHANGE"
                      else _artefato_inicial(relativo, projeto, perfil)})
    return {"raiz": str(raiz), "projeto": projeto, "perfil": perfil,
            "gates_exigidos": perfil_cfg["gates_exigidos"],
            "itens": itens}


def perfil_ou_erro(nome: str) -> dict:
    cfg = perfil(nome)
    if "gates_exigidos" not in cfg:
        raise ArquiteturaInconsistente(
            f"perfil {nome} não declara rigor: rode a migração do template")
    return cfg


def aplicar_bootstrap(plano: dict) -> dict:
    """Cria só o que falta. Artefato existente não é tocado."""
    raiz = Path(plano["raiz"])
    criados = []
    for item in plano["itens"]:
        if item["acao"] != "CREATE":
            continue
        alvo = raiz / item["id"]
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_text(
            json.dumps(item["conteudo"], ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
        criados.append(item["id"])
    return {"criados": criados,
            "inalterados": [i["id"] for i in plano["itens"]
                            if i["acao"] == "NO_CHANGE"]}


def status_de_bootstrap(raiz) -> dict:
    raiz = Path(raiz)
    presentes = [r for r in ARTEFATOS_DE_BOOTSTRAP if (raiz / r).exists()]
    entrada = {}
    caminho = raiz / P_ARCH_IN
    if caminho.exists():
        entrada = json.loads(caminho.read_text(encoding="utf-8"))
    declarada = bool(entrada.get("capabilities") or entrada.get("requisitos"))
    return {
        "completo": len(presentes) == len(ARTEFATOS_DE_BOOTSTRAP),
        "presentes": presentes,
        "faltando": [r for r in ARTEFATOS_DE_BOOTSTRAP if r not in presentes],
        "arquitetura_declarada": declarada,
        "proximo_passo": ("declarar capabilities, bindings e requisitos em "
                          f"{P_ARCH_IN}" if not declarada
                          else "tca arch --write"),
    }


def avaliar_gate_com_setup(obrigacoes: list[dict], plano: dict, *, gate: str,
                           controles: dict, evidencias: dict) -> dict:
    """Gate que também olha o plano de setup.

    Capability com ação manual pendente não está satisfeita: pedir para alguém
    fazer não é ter feito, e o gate que exige aquele binding continua bloqueado.
    """
    avaliacao = avaliar_gate(obrigacoes, gate=gate, controles=controles,
                             evidencias=evidencias)
    pendentes = {i["capability"] for i in plano["itens"]
                 if i.get("capability") and not i.get("satisfeito")
                 and i["acao"] in ("MANUAL_ACTION_REQUIRED", "BLOCKED")}
    if not pendentes:
        return avaliacao

    exigidas = {o["id"]: o for o in _obrigacoes_do_gate(obrigacoes, gate)}
    for item in avaliacao["itens"]:
        o = exigidas.get(item["id"])
        if o and pendentes & set(o["capabilities"]):
            item["estado"] = "BLOCKED"
            item["motivo"] = "ação manual pendente"
    if any(i["estado"] == "BLOCKED" for i in avaliacao["itens"]):
        avaliacao["estado"] = "BLOCKED"
    avaliacao["capabilities_pendentes"] = sorted(pendentes)
    return avaliacao


# ── Superfície de entrega ────────────────────────────────────────────────────
#: As catorze dimensões de um caso de uso. Regra pronta é a primeira; produto
#: entregue são todas as que o caso de uso exigir.
DIMENSOES = ("DOMAIN", "APPLICATION", "PERSISTENCE", "API", "AUTHN", "AUTHZ",
             "AUDIT", "UI", "ERROR_STATES", "IDEMPOTENCY", "INTEGRATION",
             "ENVIRONMENT", "E2E", "UAT")

#: Dimensões de entrega, distintas do miolo e do ambiente. É a cobertura que
#: fica em zero quando o projeto só construiu regra.
DIMENSOES_DE_ENTREGA = ("PERSISTENCE", "API", "AUTHN", "AUTHZ", "AUDIT", "UI",
                        "ERROR_STATES", "IDEMPOTENCY", "INTEGRATION")

ESTADOS_DE_DIMENSAO = ("NOT_REQUIRED", "MISSING", "DECLARED", "VERIFIED")

#: Quem aciona. `humano_*` é gente operando; o resto é máquina.
ATORES = ("humano_interno", "humano_externo", "sistema_externo", "agendador",
          "processo_interno")

#: Por onde chega. `web` e `api` atravessam rede; `fila`, `lote` e `interno`
#: não saem do processo ou do cluster.
CANAIS = ("web", "api", "fila", "lote", "interno")

_ATORES_HUMANOS = ("humano_interno", "humano_externo")
_CANAIS_REMOTOS = ("web", "api")
_CANAIS_INTERATIVOS = ("web",)

#: Em que gate cada dimensão passa a ser exigida.
_LIFECYCLE_DA_DIMENSAO = {
    "DOMAIN": "DEVELOPMENT_READY", "APPLICATION": "DEVELOPMENT_READY",
    "PERSISTENCE": "DEVELOPMENT_READY", "API": "DEVELOPMENT_READY",
    "AUTHN": "DEVELOPMENT_READY", "AUTHZ": "DEVELOPMENT_READY",
    "AUDIT": "DEVELOPMENT_READY", "UI": "HOMOLOGATION_READY",
    "ERROR_STATES": "HOMOLOGATION_READY", "IDEMPOTENCY": "DEVELOPMENT_READY",
    "INTEGRATION": "HOMOLOGATION_READY", "ENVIRONMENT": "ENVIRONMENT_BASELINE_READY",
    "E2E": "HOMOLOGATION_READY", "UAT": "HOMOLOGATION_READY",
}


def _validar_uc(caso: dict) -> None:
    if not caso.get("id"):
        raise ArquiteturaInconsistente("caso de uso sem id")
    if not caso.get("source_ref"):
        raise ArquiteturaInconsistente(
            f"{caso['id']} sem source_ref: caso de uso sem proveniência não é "
            "fonte normativa")
    for ator in caso.get("atores", []):
        if ator not in ATORES:
            raise ArquiteturaInconsistente(f"{caso['id']}: ator desconhecido {ator}")
    for canal in caso.get("canais", []):
        if canal not in CANAIS:
            raise ArquiteturaInconsistente(f"{caso['id']}: canal desconhecido {canal}")


def _necessidades(caso: dict, capabilities: set) -> dict:
    """Necessidade por dimensão, derivada dos fatos do caso de uso.

    Nada aqui olha o perfil. Perfil declara rigor; quem determina que existe
    tela é haver gente operando por canal interativo — um job de fila não ganha
    frontend por o projeto ser enterprise.
    """
    atores = set(caso.get("atores", []))
    canais = set(caso.get("canais", []))
    humano = bool(atores & set(_ATORES_HUMANOS))
    remoto = bool(canais & set(_CANAIS_REMOTOS))
    interativo = bool(canais & set(_CANAIS_INTERATIVOS)) and humano
    muta = bool(caso.get("muta_estado"))
    persiste = bool(caso.get("persiste"))
    protegido = bool(caso.get("protegido"))
    externo = bool(caso.get("boundary_externo"))

    regras = {
        "DOMAIN": (True, "todo caso de uso carrega regra"),
        "APPLICATION": (True, "todo caso de uso precisa de orquestração"),
        "ENVIRONMENT": (True, "sem lugar para rodar não há caso de uso"),
        "PERSISTENCE": (persiste,
                        "o caso de uso guarda estado" if persiste
                        else "não guarda estado"),
        "API": (remoto, f"alcançado por canal remoto ({', '.join(sorted(canais & set(_CANAIS_REMOTOS)))})"
                if remoto else "nenhum canal atravessa a rede"),
        "UI": (interativo, "gente opera por canal interativo" if interativo
               else ("nenhum ator humano" if not humano
                     else "ator humano, mas nenhum canal interativo")),
        "UAT": (humano, "há ator humano para aceitar" if humano
                else "nenhum ator humano: não há quem aceite"),
        "AUTHN": (protegido, "acesso protegido" if protegido
                  else "acesso não protegido"),
        "AUTHZ": (protegido and "identity" in capabilities,
                  "acesso protegido e a arquitetura declara identidade"
                  if protegido and "identity" in capabilities
                  else ("acesso não protegido" if not protegido
                        else "a arquitetura não declara capability de identidade")),
        "AUDIT": (muta and (protegido or "audit" in capabilities),
                  "muda estado sob acesso controlado" if muta and protegido
                  else ("muda estado e a arquitetura declara trilha"
                        if muta and "audit" in capabilities
                        else "não muda estado" if not muta
                        else "muda estado sem acesso controlado nem trilha declarada")),
        "IDEMPOTENCY": (muta and remoto,
                        "mutação alcançável por canal remoto pode ser reentregue"
                        if muta and remoto
                        else ("não muda estado" if not muta
                              else "mutação sem canal remoto")),
        "INTEGRATION": (externo, "atravessa fronteira de terceiro" if externo
                        else "não atravessa fronteira externa"),
        "ERROR_STATES": (remoto or interativo,
                         "há superfície que precisa dizer o que deu errado"
                         if remoto or interativo
                         else "sem superfície exposta"),
        "E2E": (remoto or interativo,
                "há caminho ponta a ponta a exercitar" if remoto or interativo
                else "sem caminho exposto a exercitar"),
    }
    # O projeto pode adiar uma dimensão para gate posterior, com proveniência.
    # É o que impede o portão de homologação de cobrar o que só é exigido em
    # produção — e sem isso o filtro do gate não teria caso nenhum a filtrar.
    adiadas = caso.get("lifecycle_por_dimensao", {})
    for dimensao, gate in adiadas.items():
        if dimensao not in DIMENSOES:
            raise ArquiteturaInconsistente(
                f"{caso['id']}: dimensão desconhecida {dimensao}")
        if gate not in GATES:
            raise ArquiteturaInconsistente(
                f"{caso['id']}/{dimensao}: gate desconhecido {gate}")

    return {d: {"necessidade": "REQUIRED" if regras[d][0] else "NOT_REQUIRED",
                "porque": regras[d][1],
                "lifecycle": adiadas.get(d, _LIFECYCLE_DA_DIMENSAO[d])}
            for d in DIMENSOES}


def derivar_superficies(entrada: dict, *, estado: dict | None = None) -> list[dict]:
    """Superfície de entrega de cada caso de uso, com o estado de cada dimensão.

    `estado` mapeia `"UC-NNN:DIMENSAO" → VERIFIED|DECLARED|MISSING`. Dimensão
    exigida que não esteja `VERIFIED` aparece em `faltando`, e caso de uso com
    qualquer lacuna não é `DELIVERED` — regra pronta não é produto entregue.
    """
    estado = estado or {}
    capabilities = {c["capability"] for c in entrada.get("capabilities", [])}
    saida = []
    for caso in sorted(entrada.get("casos_de_uso", []), key=lambda c: c.get("id", "")):
        _validar_uc(caso)
        dimensoes = _necessidades(caso, capabilities)
        faltando = []
        for nome, d in dimensoes.items():
            if d["necessidade"] == "NOT_REQUIRED":
                d["estado"] = "NOT_REQUIRED"
                continue
            atual = estado.get(f"{caso['id']}:{nome}", "MISSING")
            if atual not in ESTADOS_DE_DIMENSAO:
                raise ArquiteturaInconsistente(
                    f"{caso['id']}:{nome} com estado inválido {atual}")
            d["estado"] = atual
            if atual != "VERIFIED":
                faltando.append(nome)
        saida.append({
            "uc": caso["id"], "titulo": caso.get("titulo", ""),
            "source_ref": caso["source_ref"],
            "atores": sorted(caso.get("atores", [])),
            "canais": sorted(caso.get("canais", [])),
            "dimensoes": dimensoes,
            "faltando": sorted(faltando, key=DIMENSOES.index),
            "estado": "DELIVERED" if not faltando else "NOT_DELIVERED",
        })
    return saida


def _fracao(superficies, dimensoes) -> float | None:
    exigidas = [(s, d) for s in superficies for d in dimensoes
                if s["dimensoes"][d]["necessidade"] == "REQUIRED"]
    if not exigidas:
        return None
    verificadas = sum(1 for s, d in exigidas
                      if s["dimensoes"][d]["estado"] == "VERIFIED")
    return round(verificadas * 100.0 / len(exigidas), 1)


def coberturas(entrada: dict, *, estado: dict | None = None) -> dict:
    """Coberturas separadas.

    Separadas porque agregadas escondem exatamente o defeito que interessa:
    domínio a 100% e entrega a zero somam uma média confortável que não
    descreve produto nenhum.
    """
    superficies = derivar_superficies(entrada, estado=estado)
    produto = _fracao(superficies, DIMENSOES)
    return {
        "DOMAIN_COVERAGE": _fracao(superficies, ("DOMAIN",)),
        "APPLICATION_COVERAGE": _fracao(superficies, ("APPLICATION",)),
        "DELIVERY_SURFACE_COVERAGE": _fracao(superficies, DIMENSOES_DE_ENTREGA),
        "ENVIRONMENT_COVERAGE": _fracao(superficies, ("ENVIRONMENT",)),
        "E2E_COVERAGE": _fracao(superficies, ("E2E", "UAT")),
        "PRODUCT_COVERAGE": produto,
        "casos_de_uso": len(superficies),
        "entregues": sum(1 for s in superficies if s["estado"] == "DELIVERED"),
    }


def requisitos_de_superficie(entrada: dict, *,
                             estado: dict | None = None) -> list[dict]:
    """Um requisito por dimensão exigida. É o que entra no setup e no backlog."""
    requisitos = []
    for s in derivar_superficies(entrada, estado=estado):
        for nome in DIMENSOES:
            d = s["dimensoes"][nome]
            if d["necessidade"] != "REQUIRED":
                continue
            requisitos.append({
                "id": f"{s['uc']}:{nome}",
                "uc": s["uc"], "dimensao": nome,
                "lifecycle": d["lifecycle"],
                "estado": d["estado"],
                "porque": d["porque"],
                "source_ref": s["source_ref"],
            })
    return requisitos


def delta_de_superficies(anterior: dict, atual: dict) -> dict:
    """Delta por caso de uso. Mudar um UC não recalcula os outros."""
    def indice(entrada):
        return {s["uc"]: {d: v["necessidade"]
                          for d, v in s["dimensoes"].items()}
                for s in derivar_superficies(entrada)}

    a, b = indice(anterior), indice(atual)
    delta = {
        "ADDED": sorted(set(b) - set(a)),
        "REMOVED": sorted(set(a) - set(b)),
        "CHANGED": sorted(u for u in set(a) & set(b) if a[u] != b[u]),
        "UNCHANGED": sorted(u for u in set(a) & set(b) if a[u] == b[u]),
    }
    delta["vazio"] = not (delta["ADDED"] or delta["REMOVED"] or delta["CHANGED"])
    return delta


def avaliar_homologacao(entrada: dict, *, estado: dict | None = None) -> dict:
    """Gate `HOMOLOGATION_READY`.

    Bloqueia por dimensão exigida ausente até este gate — e só por essa. O que
    o lifecycle posterior exigir não é gap de homologação: cobrar produção para
    liberar um link ao cliente é o erro que os gates progressivos evitam.
    """
    limite = _indice_de_gate("HOMOLOGATION_READY")
    gaps = []
    for s in derivar_superficies(entrada, estado=estado):
        for nome in s["faltando"]:
            d = s["dimensoes"][nome]
            if _indice_de_gate(d["lifecycle"]) > limite:
                continue
            gaps.append({
                "uc": s["uc"], "dimensao": nome, "estado": d["estado"],
                "lifecycle": d["lifecycle"], "porque": d["porque"],
                "source_ref": s["source_ref"],
                "classificacao": "P0_HOMOLOGATION_BLOCKER",
            })
    cobertura = coberturas(entrada, estado=estado)
    return {
        "gate": "HOMOLOGATION_READY",
        "estado": "BLOCKED" if gaps else "OK",
        "gaps": gaps,
        "coberturas": cobertura,
        "casos_de_uso_nao_entregues": sorted(
            {g["uc"] for g in gaps}),
    }


# ── Identidade do canon ──────────────────────────────────────────────────────
#: Atestado sobre o canon. Fica **fora** do canon: assinatura não é parte do
#: documento que assina, senão assinar mudaria o que foi assinado.
IDENTIDADE = PKG_DIR / "IDENTIDADE.json"
ARQUITETURAS_DE_REFERENCIA = PKG_DIR / "tests" / "arquiteturas"

#: Efeito de uma mudança de canon sobre projeto já derivado.
COMPATIBILIDADES = ("NEUTRA", "ADITIVA", "QUEBRA")

#: Bump mínimo de versão que cada efeito exige. Canon que muda sem mover a
#: versão faz dois canons distintos usarem o mesmo rótulo — foi assim que
#: `2.16.1` passou a nomear dois catálogos diferentes.
_BUMP_MINIMO = {"NEUTRA": "patch", "ADITIVA": "minor", "QUEBRA": "minor"}


class IdentidadeInconsistente(Exception):
    """Canon e atestado discordam."""


def _digest(payload) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def assinatura_de_superficie(entrada: dict) -> list[str]:
    """Dimensão exigida por caso de uso, em forma comparável.

    O catálogo não é a única coisa que o projeto derivado observa: a regra que
    decide se um ato humano precisa de tela também é contrato. Sem assiná-la,
    retirar `UI` de ator humano mudava o hash do canon e era medido `NEUTRA` —
    quebra real classificada como refatoração.

    Só o que é exigido entra. Dimensão que deixa de ser exigida some da lista, e
    sumir é remoção: classificada `QUEBRA` pelo mesmo critério das obrigações.
    O `porque` fica de fora — é prosa derivada, e reescrevê-la não muda contrato.
    """
    itens = []
    for s in derivar_superficies(entrada):
        for nome, d in s["dimensoes"].items():
            if d["necessidade"] == "REQUIRED":
                itens.append((s["uc"], nome, d["lifecycle"]))
    return [f"{uc}:{dim}@{ciclo}" for uc, dim, ciclo in sorted(itens)]


def assinatura_de_obrigacoes(entrada: dict, *, catalogo_=None, politicas_=None) -> dict:
    """Comportamento observável do canon diante de uma arquitetura de referência.

    Dois canons são equivalentes para quem consome a metodologia quando derivam
    as mesmas obrigações **e** as mesmas exigências de superfície da mesma
    entrada. O lifecycle entra nas duas listas porque adiar muda o contrato
    tanto quanto remover.
    """
    obrigacoes = derivar_obrigacoes(
        entrada,
        catalogo=catalogo_ if catalogo_ is not None else catalogo(),
        politicas=politicas_ if politicas_ is not None else politicas(),
        perfil_cfg=perfil(entrada["perfil"]))
    itens = sorted((o["id"], o["lifecycle"]) for o in obrigacoes)
    superficies = assinatura_de_superficie(entrada)
    return {"obrigacoes": [f"{i}@{g}" for i, g in itens],
            "superficies": superficies,
            "digest": _digest([itens, superficies])}


def arquiteturas_de_referencia() -> dict:
    """As arquiteturas sintéticas que fixam o comportamento do canon."""
    if not ARQUITETURAS_DE_REFERENCIA.is_dir():
        return {}
    return {p.stem: _json(p)
            for p in sorted(ARQUITETURAS_DE_REFERENCIA.glob("*.json"))}


def assinaturas_de_referencia(*, catalogo_=None, politicas_=None) -> dict:
    return {nome: assinatura_de_obrigacoes(e, catalogo_=catalogo_,
                                           politicas_=politicas_)
            for nome, e in arquiteturas_de_referencia().items()}


def classificar_compatibilidade(antes: dict, depois: dict) -> dict:
    """Efeito da mudança de canon sobre quem já derivou.

    Obrigação que some ou muda de gate quebra projeto derivado: ele passa a
    declarar conformidade com contrato que não existe mais. Obrigação nova só
    acrescenta trabalho.
    """
    detalhe, houve_remocao, houve_adicao = {}, False, False
    for nome in sorted(set(antes) | set(depois)):
        entrada = {}
        for eixo in ("obrigacoes", "superficies"):
            a = set((antes.get(nome) or {}).get(eixo, []))
            b = set((depois.get(nome) or {}).get(eixo, []))
            removidas, adicionadas = sorted(a - b), sorted(b - a)
            if removidas or adicionadas:
                entrada[eixo] = {"removidas": removidas,
                                 "adicionadas": adicionadas}
            houve_remocao = houve_remocao or bool(removidas)
            houve_adicao = houve_adicao or bool(adicionadas)
        if entrada:
            # `removidas`/`adicionadas` no topo mantêm o formato que o relatório
            # e os locks de 2.17.2 já liam.
            detalhe[nome] = {
                "removidas": sorted(
                    x for e in entrada.values() for x in e["removidas"]),
                "adicionadas": sorted(
                    x for e in entrada.values() for x in e["adicionadas"]),
                "por_eixo": entrada,
            }

    efeito = ("QUEBRA" if houve_remocao else
              "ADITIVA" if houve_adicao else "NEUTRA")
    return {"efeito": efeito, "detalhe": detalhe,
            "bump_minimo": _BUMP_MINIMO[efeito]}


def _versao_em_partes(versao: str) -> tuple:
    try:
        partes = tuple(int(x) for x in str(versao).strip().split("."))
    except ValueError as erro:
        raise IdentidadeInconsistente(f"versão não semântica: {versao}") from erro
    if len(partes) != 3:
        raise IdentidadeInconsistente(f"versão não semântica: {versao}")
    return partes


def bump_suficiente(anterior: str, atual: str, minimo: str) -> bool:
    """O rótulo se moveu o bastante para o efeito declarado?"""
    a, b = _versao_em_partes(anterior), _versao_em_partes(atual)
    if b <= a:
        return False
    if minimo == "patch":
        return True
    if minimo == "minor":
        return b[:2] > a[:2]
    return b[0] > a[0]


def identidade() -> dict:
    if not IDENTIDADE.exists():
        raise IdentidadeInconsistente(
            "IDENTIDADE.json ausente: o canon não tem atestado de versão")
    return _sem_notas(_json(IDENTIDADE))


def verificar_identidade(*, canon_digest: str, versao: str,
                         atestado: dict | None = None,
                         assinaturas: dict | None = None) -> dict:
    """O atestado descreve o canon que está no disco?

    Três perguntas independentes: o canon mudou desde o atestado; as obrigações
    derivadas mudaram; e o rótulo de versão se moveu o bastante para o efeito.
    """
    atestado = atestado if atestado is not None else identidade()
    atuais = assinaturas if assinaturas is not None else assinaturas_de_referencia()
    atestadas = atestado.get("assinaturas", {})

    mudanca = classificar_compatibilidade(atestadas, atuais)
    canon_bate = atestado.get("canon_sha256") == canon_digest
    versao_bate = str(atestado.get("versao")) == str(versao)

    falhas = []
    if not canon_bate:
        falhas.append("CANON_SEM_ATESTADO")
    if not versao_bate:
        falhas.append("VERSAO_DIVERGE_DO_ATESTADO")
    if mudanca["efeito"] != "NEUTRA":
        falhas.append("OBRIGACOES_MUDARAM_SEM_ATESTADO")
    declarado = atestado.get("compatibilidade")
    if declarado not in COMPATIBILIDADES:
        falhas.append("COMPATIBILIDADE_NAO_DECLARADA")

    return {"estado": "OK" if not falhas else "DIVERGENTE",
            "falhas": falhas, "mudanca": mudanca,
            "canon_atestado": atestado.get("canon_sha256"),
            "canon_real": canon_digest,
            "versao_atestada": atestado.get("versao"), "versao_real": versao}


def cobertura_do_catalogo(*, catalogo_=None, politicas_=None) -> dict:
    """Obrigação do catálogo que nenhuma arquitetura consegue derivar.

    Regra declarada e inalcançável é regra nunca provada. Se uma capability
    entra no catálogo sem que nenhuma arquitetura a exercite, a obrigação dela
    nunca passou por prova nenhuma.
    """
    cat = catalogo_ if catalogo_ is not None else catalogo()
    pol = politicas_ if politicas_ is not None else politicas()
    todas = {c for c in cat if not c.startswith("_")}
    total = {"projeto": "COBERTURA_DO_CATALOGO", "perfil": "enterprise",
             "capabilities": [{"capability": c,
                               "source_ref": "tca/capabilities.json#" + c}
                              for c in sorted(todas)],
             "constraints": [], "bindings": [],
             "requisitos": [], "casos_de_uso": [],
             # Declara release humano para que política condicionada a ele seja
             # alcançável: entrada sintética que não atinge uma condição de
             # aplicabilidade transforma regra viva em falso positivo de regra morta.
             "release_target": {"id": "COBERTURA", "atores": ["humano_interno"],
                                "entry_point": {"canal": "web", "ref": "COBERTURA"},
                                "jornadas": [], "fronteiras_externas": []},
             "jornadas": []}
    derivadas = {o["id"] for o in derivar_obrigacoes(
        total, catalogo=cat, politicas=pol, perfil_cfg=perfil("enterprise"))}

    declaradas = set()
    for nome in todas:
        declaradas |= set((cat[nome].get("obrigacoes") or {}))
    for nome, p in pol.items():
        if nome.startswith("_"):
            continue
        declaradas |= set((p.get("obrigacoes") or {}))

    exercidas = set()
    for e in arquiteturas_de_referencia().values():
        exercidas |= {c["capability"] for c in e.get("capabilities", [])}

    return {
        "obrigacoes_declaradas": len(declaradas),
        "obrigacoes_derivaveis": len(declaradas & derivadas),
        "inalcancaveis": sorted(declaradas - derivadas),
        "capabilities_sem_arquitetura_de_referencia": sorted(todas - exercidas),
    }


def cobertura_de_superficie(*, arquiteturas=None) -> dict:
    """Regra de superfície que nenhum cenário de referência exercita.

    Cobertura aqui é semântica, não de linha: a pergunta não é se o `if` foi
    executado, é se existe entrada canônica capaz de fazer a regra mudar de
    resultado. Dimensão que nunca é exigida por cenário nenhum não tem como ser
    protegida por assinatura — uma mutação nela seria invisível.
    """
    fonte = (arquiteturas if arquiteturas is not None
             else arquiteturas_de_referencia())
    exigidas, atores, canais = set(), set(), set()
    for entrada in fonte.values():
        for caso in entrada.get("casos_de_uso", []):
            atores |= set(caso.get("atores", []))
            canais |= set(caso.get("canais", []))
        for s in derivar_superficies(entrada):
            exigidas |= {d for d, v in s["dimensoes"].items()
                         if v["necessidade"] == "REQUIRED"}
    return {
        "dimensoes_exigidas_por_cenario": sorted(exigidas),
        "dimensoes_sem_cenario": sorted(set(DIMENSOES) - exigidas),
        "atores_sem_cenario": sorted(set(ATORES) - atores),
        "canais_sem_cenario": sorted(set(CANAIS) - canais),
    }


def deriva_de_canon(lock: dict, *, canon_digest: str, versao: str,
                    assinaturas: dict | None = None) -> dict:
    """O que mudou na metodologia sob os pés de um projeto já derivado.

    Hash diferente diz que algo mudou. O projeto precisa saber **o quê**: qual
    obrigação entrou, qual saiu, e se isso quebra o que ele já declarou.
    """
    fixado = (lock or {}).get("tca", {})
    atuais = assinaturas if assinaturas is not None else assinaturas_de_referencia()
    antes = fixado.get("assinaturas")

    if antes is None:
        return {"estado": "INDETERMINADO",
                "porque": "o lock não fixou assinatura de obrigações: a deriva "
                          "é detectável, o efeito dela não",
                "canon_fixado": fixado.get("canon_sha256"),
                "canon_instalado": canon_digest,
                "canon_mudou": fixado.get("canon_sha256") != canon_digest,
                "versao_fixada": fixado.get("versao"), "versao_instalada": versao}

    mudanca = classificar_compatibilidade(antes, atuais)
    return {"estado": "OK" if mudanca["efeito"] == "NEUTRA" else mudanca["efeito"],
            "canon_fixado": fixado.get("canon_sha256"),
            "canon_instalado": canon_digest,
            "canon_mudou": fixado.get("canon_sha256") != canon_digest,
            "versao_fixada": fixado.get("versao"), "versao_instalada": versao,
            "mudanca": mudanca}


# ── Jornada e release ────────────────────────────────────────────────────────
#: Estado de uma transição. Derivado dos fatos, nunca declarado pelo projeto.
ESTADOS_DE_TRANSICAO = (
    "COMPLETE", "MISSING_ACTION", "MISSING_SURFACE",
    "MISSING_BACKEND_CONNECTION", "MISSING_STATE_TRANSITION",
    "BROKEN_NAVIGATION", "REQUIRES_TECHNICAL_INTERVENTION",
    "EXTERNAL_DEPENDENCY",
)

#: Escada do release. Vocabulário deliberadamente disjunto do de componente:
#: nenhum estado local pode ser lido como afirmação sobre o produto.
ESTADOS_DE_RELEASE = (
    "NOT_DECLARED", "UNPROVEN", "NOT_INTEGRATED", "INTEGRATED",
    "DEPLOYABLE", "HOMOLOGATION_READY", "HOMOLOGATED",
)

#: Provas de alcance, lidas de `estado` como `"<release>:<prova>"`.
PROVAS_DE_ALCANCE = ("ambiente", "entry_point", "autenticacao", "autorizacao",
                     "persistencia_retomada")

#: Dimensão que cada canal consome do caso de uso responsável.
_DIMENSAO_DO_CANAL = {"web": "UI", "api": "API"}


class JornadaInconsistente(Exception):
    """Jornada ou release target sem o irredutível para serem computáveis."""


def _release_humano(entrada: dict) -> bool:
    alvo = entrada.get("release_target") or {}
    return bool(set(alvo.get("atores", [])) & set(_ATORES_HUMANOS))


def _validar_release_target(alvo: dict, jornadas: dict) -> None:
    if not alvo.get("id"):
        raise JornadaInconsistente("release target sem id")
    for ator in alvo.get("atores", []):
        if ator not in ATORES:
            raise JornadaInconsistente(f"{alvo['id']}: ator desconhecido {ator}")
    entrada_ = alvo.get("entry_point") or {}
    if entrada_.get("canal") and entrada_["canal"] not in CANAIS:
        raise JornadaInconsistente(
            f"{alvo['id']}: canal de entrada desconhecido {entrada_['canal']}")
    for jid in alvo.get("jornadas", []):
        if jid not in jornadas:
            raise JornadaInconsistente(
                f"{alvo['id']}: jornada {jid} não declarada")


def _validar_jornada(jornada: dict) -> None:
    for campo in ("id", "entrada", "terminal"):
        if not jornada.get(campo):
            raise JornadaInconsistente(
                f"jornada sem {campo}: sem ele não há alcançabilidade a calcular")
    for t in jornada.get("transicoes", []):
        for campo in ("de", "ator", "ato", "canal", "uc", "para"):
            if not t.get(campo):
                raise JornadaInconsistente(
                    f"{jornada['id']}: transição sem {campo}")
        if t["ator"] not in ATORES:
            raise JornadaInconsistente(f"{jornada['id']}: ator {t['ator']}")
        if t["canal"] not in CANAIS:
            raise JornadaInconsistente(f"{jornada['id']}: canal {t['canal']}")


def _jornadas_declaradas(entrada: dict) -> dict:
    return {j["id"]: j for j in entrada.get("jornadas", []) if j.get("id")}


def _alcancaveis(jornada: dict) -> set:
    """Estados atingíveis pela **responsabilidade própria** do produto.

    Transição de fronteira externa não entra no grafo: ela depende de terceiro
    e nunca é validada pelo motor. Contá-la como aresta faz um terminal que só
    um sistema externo produz aparecer como alcançável — a mesma afirmação
    vacuosa que a PJI existe para matar, um nível abaixo.
    """
    saindo: dict[str, list] = {}
    for t in jornada.get("transicoes", []):
        if t.get("fronteira_externa"):
            continue
        saindo.setdefault(t["de"], []).append(t["para"])
    vistos, fila = {jornada["entrada"]}, [jornada["entrada"]]
    while fila:
        atual = fila.pop()
        for destino in saindo.get(atual, []):
            if destino not in vistos:
                vistos.add(destino)
                fila.append(destino)
    return vistos


def _estado_de_transicao(t: dict, *, superficies: dict, jornada: dict,
                         fronteiras: set, fabricados: set) -> dict:
    """Classificação de uma transição. A ordem das checagens é a precedência.

    A jornada **consome** a superfície derivada: nada aqui altera necessidade de
    dimensão. Ato humano em canal não interativo continua sem tela, como a regra
    de superfície já decide.
    """
    origem = superficies.get(t["uc"])
    if origem is None:
        return {"estado": "MISSING_ACTION",
                "porque": f"nenhum caso de uso responde por {t['uc']}"}

    if t.get("fronteira_externa"):
        legitima = t["fronteira_externa"] in fronteiras
        return {"estado": "EXTERNAL_DEPENDENCY", "legitima": legitima,
                "porque": ("fronteira declarada no release target" if legitima
                           else "fronteira externa não declarada no release target")}

    if t.get("intervencao") or t["para"] in fabricados:
        return {"estado": "REQUIRES_TECHNICAL_INTERVENTION",
                "porque": (t.get("intervencao")
                           or f"fixture fabrica o estado {t['para']}")}

    if t["canal"] not in origem["canais"]:
        return {"estado": "MISSING_SURFACE",
                "porque": f"{t['uc']} não é alcançado por canal {t['canal']}"}

    dimensao = _DIMENSAO_DO_CANAL.get(t["canal"])
    if dimensao:
        d = origem["dimensoes"][dimensao]
        if d["necessidade"] == "REQUIRED" and d["estado"] != "VERIFIED":
            humano = t["ator"] in _ATORES_HUMANOS
            return {"estado": "MISSING_SURFACE" if humano
                    else "MISSING_BACKEND_CONNECTION",
                    "porque": f"{t['uc']}:{dimensao} está {d['estado']}"}

    for nome in ("DOMAIN", "APPLICATION", "PERSISTENCE"):
        d = origem["dimensoes"][nome]
        if d["necessidade"] == "REQUIRED" and d["estado"] != "VERIFIED":
            return {"estado": "MISSING_BACKEND_CONNECTION",
                    "porque": f"{t['uc']}:{nome} está {d['estado']}"}

    seguintes = {x["de"] for x in jornada["transicoes"] if x is not t}
    if t["para"] != jornada["terminal"] and t["para"] not in seguintes:
        return {"estado": "BROKEN_NAVIGATION",
                "porque": f"{t['para']} não é entrada de nenhuma transição "
                          "seguinte nem o estado terminal"}
    if t["de"] not in _alcancaveis(jornada):
        return {"estado": "MISSING_STATE_TRANSITION",
                "porque": f"{t['de']} não é alcançável desde a entrada"}

    return {"estado": "COMPLETE", "porque": "ato conectado e superfície satisfeita"}


def derivar_jornadas(entrada: dict, *, estado: dict | None = None) -> list[dict]:
    """Estado de cada transição de cada jornada declarada."""
    jornadas = _jornadas_declaradas(entrada)
    alvo = entrada.get("release_target") or {}
    fronteiras = {f.get("ref") for f in alvo.get("fronteiras_externas", [])}
    fabricados = {f.get("estabelece") for f in entrada.get("fixtures", [])}
    superficies = {s["uc"]: s for s in derivar_superficies(entrada, estado=estado)}

    saida = []
    for jid in alvo.get("jornadas", sorted(jornadas)):
        jornada = jornadas[jid]
        _validar_jornada(jornada)
        alcancaveis = _alcancaveis(jornada)
        transicoes = []
        for t in jornada["transicoes"]:
            classificacao = _estado_de_transicao(
                t, superficies=superficies, jornada=jornada,
                fronteiras=fronteiras, fabricados=fabricados)
            transicoes.append({
                "de": t["de"], "ator": t["ator"], "ato": t["ato"],
                "canal": t["canal"], "uc": t["uc"], "para": t["para"],
                **classificacao})
        orfas = sorted({t["de"] for t in jornada["transicoes"]} - alcancaveis)
        saida.append({
            "jornada": jid,
            "entrada": jornada["entrada"], "terminal": jornada["terminal"],
            "transicoes": transicoes,
            "orfas": orfas,
            "terminal_alcancavel": jornada["terminal"] in alcancaveis,
            "ucs": sorted({t["uc"] for t in jornada["transicoes"]}),
        })
    return saida


def fecho_do_release(entrada: dict) -> list[str]:
    """Escopo do release: os casos de uso que as jornadas alcançam.

    Derivado, nunca declarado — escopo escrito à mão seria mapa paralelo.
    """
    ucs = set()
    for j in derivar_jornadas(entrada):
        ucs |= set(j["ucs"])
    return sorted(ucs)


def avaliar_release(entrada: dict, *, estado: dict | None = None) -> dict:
    """Prontidão do release — propriedade do produto, não soma de componentes.

    Três camadas simultâneas. Nenhuma delas é inferível pela contagem de casos
    de uso, e **ausência de declaração não é prova**: sem release target não há
    o que aprovar, e o motor diz `NOT_DECLARED` em vez de aprovar por vacuidade
    sobre conjunto vazio, que era o defeito que esta função corrige.
    """
    estado = estado or {}
    alvo = entrada.get("release_target") or {}
    jornadas_declaradas = _jornadas_declaradas(entrada)

    if not alvo:
        return {"estado": "NOT_DECLARED", "release": None,
                "porque": "nenhum release target declarado: sem fronteira não há "
                          "produto a avaliar, e ausência de declaração não é "
                          "prontidão",
                # Não é vácuo: nada foi afirmado. Vácuo é afirmar prontidão
                # sobre conjunto vazio, que é o caso seguinte.
                "vacuo": False,
                "camadas": {}, "gaps": [], "jornadas": [],
                "escopo": [], "capabilidades_externas": []}

    _validar_release_target(alvo, jornadas_declaradas)
    humano = _release_humano(entrada)
    jornadas = derivar_jornadas(entrada, estado=estado)
    transicoes = [t for j in jornadas for t in j["transicoes"]]

    if humano and not transicoes:
        return {"estado": "UNPROVEN", "release": alvo["id"],
                "porque": "release humano sem transição declarada: não há "
                          "jornada a provar",
                # O vácuo da SEV-041: release humano declarado, e conjunção
                # sobre conjunto vazio de transições aprovaria por vacuidade.
                # A chave existe para que o achado chegue ao portão nomeado,
                # em vez de ficar legível só na prosa do `porque`.
                "vacuo": True,
                "camadas": {}, "gaps": [], "jornadas": jornadas,
                "escopo": [], "capabilidades_externas": []}

    # ── camada de componente: só o escopo do release ────────────────────────
    escopo = fecho_do_release(entrada)
    limite = _indice_de_gate("HOMOLOGATION_READY")
    gaps = []
    for s in derivar_superficies(entrada, estado=estado):
        if s["uc"] not in escopo:
            continue                      # fora do release não bloqueia o release
        for nome in s["faltando"]:
            d = s["dimensoes"][nome]
            if _indice_de_gate(d["lifecycle"]) > limite:
                continue
            gaps.append({"tipo": "COMPONENTE", "uc": s["uc"], "dimensao": nome,
                         "estado": d["estado"], "porque": d["porque"]})
    componente_ok = not gaps

    # ── camada de jornada ───────────────────────────────────────────────────
    externas, jornada_gaps = [], []
    for j in jornadas:
        if j["orfas"]:
            jornada_gaps.append({"tipo": "JORNADA", "jornada": j["jornada"],
                                 "estado": "MISSING_STATE_TRANSITION",
                                 "porque": f"transição órfã em {j['orfas']}"})
        if not j["terminal_alcancavel"]:
            jornada_gaps.append({"tipo": "JORNADA", "jornada": j["jornada"],
                                 "estado": "BROKEN_NAVIGATION",
                                 "porque": f"terminal {j['terminal']} não é "
                                           "alcançável desde a entrada"})
        for t in j["transicoes"]:
            if t["estado"] == "COMPLETE":
                continue
            if t["estado"] == "EXTERNAL_DEPENDENCY":
                externas.append({"jornada": j["jornada"], "uc": t["uc"],
                                 "capacidade": "PARTIAL",
                                 "legitima": t.get("legitima", False)})
                if t.get("legitima"):
                    continue           # fronteira honesta não é lacuna
            jornada_gaps.append({"tipo": "JORNADA", "jornada": j["jornada"],
                                 "uc": t["uc"], "ato": t["ato"],
                                 "estado": t["estado"], "porque": t["porque"]})
    jornada_ok = (not jornada_gaps) if humano else None

    # ── camada de alcance ───────────────────────────────────────────────────
    alcance = {p: estado.get(f"{alvo['id']}:{p}", "MISSING")
               for p in PROVAS_DE_ALCANCE}
    ambiente_ok = alcance["ambiente"] == "VERIFIED"
    alcance_ok = all(v == "VERIFIED" for v in alcance.values())

    gaps += jornada_gaps
    gaps += [{"tipo": "ALCANCE", "prova": p, "estado": v}
             for p, v in sorted(alcance.items()) if v != "VERIFIED"]

    if not componente_ok or jornada_ok is False:
        final = "NOT_INTEGRATED"
    elif not ambiente_ok:
        final = "INTEGRATED"
    elif not alcance_ok:
        final = "DEPLOYABLE"
    else:
        final = "HOMOLOGATION_READY"

    return {
        "estado": final, "release": alvo["id"], "humano": humano,
        "vacuo": False,
        "camadas": {"componente": componente_ok, "jornada": jornada_ok,
                    "alcance": alcance},
        "jornadas": jornadas, "escopo": escopo, "gaps": gaps,
        "capabilidades_externas": externas,
        "porque": ("três camadas provadas" if final == "HOMOLOGATION_READY"
                   else f"{len(gaps)} lacuna(s)"),
    }


def delta_de_jornadas(anterior: dict, atual: dict) -> dict:
    """Jornadas que um delta de casos de uso alcança. Nada mais é reavaliado."""
    def indice(entrada):
        return {j["jornada"]: tuple(j["ucs"]) for j in derivar_jornadas(entrada)}

    a, b = indice(anterior), indice(atual)
    mudadas = sorted(j for j in set(a) & set(b) if a[j] != b[j])
    delta_uc = delta_de_superficies(anterior, atual)
    tocadas = {j for j, ucs in b.items()
               if set(ucs) & set(delta_uc["ADDED"] + delta_uc["CHANGED"]
                                 + delta_uc["REMOVED"])}
    return {"ADICIONADAS": sorted(set(b) - set(a)),
            "REMOVIDAS": sorted(set(a) - set(b)),
            "AFETADAS": sorted(set(mudadas) | tocadas),
            "vazio": not (set(a) ^ set(b)) and not mudadas and not tocadas}
