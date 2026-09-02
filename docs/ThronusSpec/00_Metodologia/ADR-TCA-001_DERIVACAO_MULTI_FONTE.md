# ADR-TCA-001 — Derivação multi-fonte de obrigações

**Status:** ACCEPTED
**Data:** 2026-09-02
**Escopo:** núcleo metodológico da TCA. Não descreve projeto nenhum.

---

## Contexto

A TCA derivava obrigação de produto do **perfil**. O perfil `enterprise`
declarava quarenta e cinco obrigações numa lista plana — entre elas
`escalabilidade.trabalho_pesado_em_fila`, `desempenho.cache_com_invalidacao_declarada`
e `modelo_de_linguagem.teto_diario` — e `tca produto` as aplicava a qualquer
projeto que escolhesse aquele perfil.

O efeito prático: um site institucional estático classificado como crítico
recebia obrigação de teto de token e de invalidação de cache. Nenhuma das duas
tinha o que verificar, e as duas apareciam como pendência.

O defeito não era a lista. Era a premissa: **perfil não sabe que capabilities o
projeto tem.**

Uma primeira correção proposta trocava perfil por capability:

    obrigações = capabilities(arquitetura) × catálogo × rigor(perfil)

Ela estava errada por outro motivo. Aplicada às quarenta e cinco obrigações de
um projeto real, produzia vinte e três. As outras vinte e duas não teriam de
onde nascer: um requisito de acessibilidade vale mesmo sem existir capability
alguma chamada `accessibility`, e uma política de segredo vale sem depender de
tecnologia.

## Decisão

Obrigação nasce de **quatro** fontes, e cada obrigação registra de qual:

    requisitos (PRD/RNF)  +  arquitetura (ADR/capabilities)
      +  políticas (segurança/governança/compliance)  +  perfil (rigor)
                              ↓
                          obrigações

`origin ∈ {CAPABILITY_DERIVED, REQUIREMENT_DERIVED, POLICY_DERIVED,
PROFILE_DERIVED, COMPOSITE}` — **derivada das fontes, nunca declarada**. Uma
fonte de um tipo produz aquele tipo; mais de um tipo produz `COMPOSITE`.

### Binding só onde há capability

`ImplementationBinding` é exigido apenas quando existe fonte do tipo
`CAPABILITY`. `REQUIREMENT_DERIVED` e `POLICY_DERIVED` valem sem binding.

### COMPOSITE guarda as fontes separadas

Um `source_ref` agregado esconde qual metade da obrigação depende de tecnologia.
Sem essa separação não há como invalidar a evidência certa quando o binding
troca: `controle_de_acesso.rbac` que vem de capability `identity` **e** de um RNF
perde só a parte de capability quando a implementação de identidade muda.

### PROFILE_DERIVED é excepcional e transversal

Perfil declara rigor, profundidade de verificação, exigência de evidência,
políticas aplicáveis e expectativa de gate. Pode originar obrigação própria
quando ela for **genuinamente transversal**, e nesse caso precisa declarar
`transversal_porque` em texto. Obrigação de perfil que referencie `capability`
é erro de carregamento, não aviso.

### Capability excluída é declaração, não omissão

`ArchitectureConstraint`, com `kind ∈ {EXPLICIT_NON_REQUIREMENT,
PROHIBITED_BINDING, OUT_OF_SCOPE}` e `source_ref` obrigatório. Declarar e
restringir a mesma capability é contradição e para o carregamento. Isso impede
que catálogo ou perfil reintroduzam depois o que a arquitetura excluiu.

### Gates progressivos

`ARCHITECTURE_READY → ENVIRONMENT_BASELINE_READY → DEVELOPMENT_READY →
PRE_DEPLOY_READY → PRODUCTION_READY`. Cada gate avalia apenas obrigação cujo
lifecycle é ele ou anterior. Obrigação exigida por duas fontes vale a partir do
gate mais cedo.

### SEV é exceção

Controle de gate posterior ainda não executado não abre SEV — ele nem é exigido
ainda. Foi essa confusão que transformou pendência de produção em campanha de
auditoria durante desenvolvimento.

## Consequências

**Quebrante.** `requisitos_do_produto` sai dos cinco perfis. Projeto derivado
precisa de `architecture_input.json` e de migração — não de cópia do template.

**O CLI ganha** `tca arch` e `tca setup`, e `tca produto` passa a derivar da
arquitetura, com `--gate` para avaliar só o que já é exigido.

**A TCA não embarca executor de tecnologia nenhuma.** Sem executor compatível, o
item é `MANUAL_ACTION_REQUIRED` — que **não** é capability satisfeita e continua
bloqueando o gate que exigir aquele binding.

## Alternativas descartadas

*Manter o perfil como fonte e filtrar por capability depois.* Filtrar não
resolve as vinte e duas obrigações que não vêm de capability, e mantém a lista
de tecnologia no canon.

*Inferir capability do código do projeto.* Inferência é o que o método proíbe:
um import de biblioteca de cache não é decisão arquitetural de ter cache.
