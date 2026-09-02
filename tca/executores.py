#!/usr/bin/env python3
"""Registro e resolução de executores — TCA.

Biblioteca padrão apenas.

A TCA não implementa tecnologia. Ela não sabe provisionar banco, fila, storage
ou coletor de telemetria, e fingir que sabe seria inventar comando para stack
desconhecida — o oposto do que o método existe para impedir.

O que ela sabe é **procurar quem saiba**. Executor se declara num manifesto
`*.executor.json`, diz que capabilities atende e o que consegue fazer, e é
descoberto por varredura de diretório. Nada aqui importa implementação
concreta: o núcleo carrega manifesto, não módulo de tecnologia.

Sem executor compatível o item exige ação humana. Ação humana **não é**
capability satisfeita, e continua bloqueando o gate que exigir aquele binding.
"""
from __future__ import annotations

import json
from pathlib import Path

TIPOS = ("SetupExecutor", "VerificationExecutor", "EvidenceCollector",
         "ArtifactStoreAdapter")

HABILIDADES = ("can_plan", "can_apply", "can_verify", "can_collect_evidence")

CAMPOS_OBRIGATORIOS = ("executor_id", "tipo", "supported_capabilities",
                       "supported_binding_types", "supported_control_types")

#: Curinga. Executor que atende qualquer capability é sempre menos específico
#: que um que nomeia a sua.
QUALQUER = "*"

SUFIXO = ".executor.json"


class ManifestoInvalido(Exception):
    """Manifesto de executor incompleto ou malformado."""


def _validar(manifesto: dict, origem: Path) -> dict:
    for campo in CAMPOS_OBRIGATORIOS:
        if campo not in manifesto:
            raise ManifestoInvalido(f"{origem.name}: falta {campo}")
    if manifesto["tipo"] not in TIPOS:
        raise ManifestoInvalido(
            f"{origem.name}: tipo desconhecido {manifesto['tipo']}")
    for campo in ("supported_capabilities", "supported_binding_types",
                  "supported_control_types"):
        if not isinstance(manifesto[campo], list):
            raise ManifestoInvalido(f"{origem.name}: {campo} não é lista")
    if not any(manifesto.get(h) for h in HABILIDADES):
        raise ManifestoInvalido(
            f"{origem.name}: executor que não faz nada não é executor")
    return {**{h: bool(manifesto.get(h)) for h in HABILIDADES},
            **{k: manifesto[k] for k in CAMPOS_OBRIGATORIOS},
            "origem": str(origem)}


def descobrir(raizes) -> dict[str, dict]:
    """Varre diretórios em busca de manifesto. Ordem de varredura não decide nada."""
    registro: dict[str, dict] = {}
    for raiz in raizes:
        raiz = Path(raiz)
        if not raiz.is_dir():
            continue
        for caminho in sorted(raiz.rglob(f"*{SUFIXO}")):
            manifesto = _validar(
                json.loads(caminho.read_text(encoding="utf-8")), caminho)
            anterior = registro.get(manifesto["executor_id"])
            if anterior and anterior["origem"] != manifesto["origem"]:
                raise ManifestoInvalido(
                    f"executor_id duplicado: {manifesto['executor_id']} em "
                    f"{anterior['origem']} e {manifesto['origem']}")
            registro[manifesto["executor_id"]] = manifesto
    return registro


def _atende(declarado: list, alvo: str | None) -> bool:
    if QUALQUER in declarado:
        return True
    return alvo is not None and alvo in declarado


def _especificidade(manifesto: dict) -> tuple[int, int, int]:
    """Quem nomeia vence quem generaliza."""
    return (0 if QUALQUER in manifesto["supported_capabilities"] else 1,
            0 if QUALQUER in manifesto["supported_binding_types"] else 1,
            0 if QUALQUER in manifesto["supported_control_types"] else 1)


def compativeis(registro: dict, *, tipo: str, habilidade: str,
                capability: str | None = None, binding_type: str | None = None,
                control_type: str | None = None) -> list[dict]:
    if habilidade not in HABILIDADES:
        raise ManifestoInvalido(f"habilidade desconhecida: {habilidade}")
    achados = []
    for manifesto in registro.values():
        if manifesto["tipo"] != tipo or not manifesto[habilidade]:
            continue
        if capability is not None and not _atende(
                manifesto["supported_capabilities"], capability):
            continue
        if binding_type is not None and not _atende(
                manifesto["supported_binding_types"], binding_type):
            continue
        if control_type is not None and not _atende(
                manifesto["supported_control_types"], control_type):
            continue
        achados.append(manifesto)
    return achados


def resolver(registro: dict, *, tipo: str, habilidade: str,
             capability: str | None = None, binding_type: str | None = None,
             control_type: str | None = None) -> dict | None:
    """Executor escolhido, ou `None`.

    Determinística: o mais específico vence; empate resolve pelo identificador.
    Resolução que dependesse da ordem de varredura faria o mesmo projeto
    planejar coisas diferentes em máquinas diferentes.
    """
    achados = compativeis(registro, tipo=tipo, habilidade=habilidade,
                          capability=capability, binding_type=binding_type,
                          control_type=control_type)
    if not achados:
        return None
    return sorted(achados,
                  key=lambda m: (tuple(-x for x in _especificidade(m)),
                                 m["executor_id"]))[0]
