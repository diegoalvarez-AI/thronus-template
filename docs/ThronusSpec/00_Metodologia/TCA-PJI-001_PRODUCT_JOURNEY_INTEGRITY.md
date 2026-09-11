# TCA-PJI-001 — Product Journey Integrity / Release Readiness

**Canon:** `2.17.2` · **Fases:** 1–5 (Sources → Delta → MicroSpec → Gates → Evidence Plan)
**Implementação:** não iniciada. Canon não alterado. Versão não movida.
**Revalidação:** esta derivação foi refeita contra `2.17.2`, não reaproveitada.

---

## 1. Root cause revisado

As oito causas foram reverificadas no motor, por inspeção do código e não do nome dos
artefatos. **Sete permanecem verdadeiras. Uma nova apareceu**, e só era detectável depois de
`2.17.2` existir.

| # | Causa | Sob `2.17.2` | Prova |
|---|---|---|---|
| RC-0 | Motor de superfície não ligado ao projeto | **permanece** | nenhum comando `tca` expõe `derivar_superficies`/`avaliar_homologacao`; manifesto do derivado não tem campo para `casos_de_uso` |
| RC-1 | Readiness é dobra bottom-up | **permanece** | `avaliar_homologacao` itera UCs isolados; nada olha relação entre dois |
| RC-2 | Composição não exige prova global | **permanece** | `estado = BLOCKED se houver gap` — a conjunção **é** a definição |
| RC-3 | `READY_FOR_UAT` alcançável sem produto executável | **permanece** | o estado não existe na TCA; nasce em prosa do projeto, fora do motor |
| RC-4 | Superfície avaliada localmente | **permanece** | `_necessidades(caso, capabilities)` — nenhum argumento de jornada |
| RC-5 | Sem Release Target canônico | **permanece** | nenhum símbolo de release no núcleo; `avaliar_homologacao` avalia todos os UCs da arquitetura |
| RC-6 | Sem Product Journey computável | **permanece** | zero símbolos de jornada ou transição no núcleo |
| RC-7 | Fronteira externa sem isolamento no release | **permanece** | `boundary_externo` é flag de UC; `avaliar_homologacao` não conhece fronteira |
| **RC-8** | **O motor de superfície está fora da superfície assinada do canon** | **nova** | ver abaixo |

### RC-8 — a identidade não assina o que a PJI vai mexer

Testado empiricamente: mutei `_necessidades` para que `UI` **nunca** fosse exigida — quebra
real para qualquer projeto derivado com ator humano. O portão de identidade respondeu:

```
FALHA  CANON_SEM_ATESTADO
FALHA  identidade do canon — efeito NEUTRA
```

O hash acusa que *algo* mudou. O **efeito é medido como `NEUTRA`** — e portanto um patch
bastaria para atestar a quebra.

Causa exata: `derivar_obrigacoes` não consulta `casos_de_uso`, `derivar_superficies` nem
`DIMENSOES`. A assinatura de obrigações — a superfície observável do canon — **não cobre o
subsistema de entrega**. `_necessidades`, `derivar_superficies`, `coberturas` e
`avaliar_homologacao` são código canônico não assinado.

Isto não invalida `2.17.2`: o mecanismo faz o que promete para as obrigações que assina. Mas
**a PJI altera precisamente as funções não assinadas.** Sem estender a assinatura antes, a
mudança da PJI seria classificada `NEUTRA` e passaria com bump de patch — repetindo, um nível
acima, a deriva silenciosa que `2.17.2` foi criada para impedir.

**Consequência de desenho:** estender a assinatura é pré-condição interna da PJI, não item
opcional. Entra como primeira MicroSpec.

---

## 2. Sources reconciliadas

| Fonte | O que define hoje | Estado |
|---|---|---|
| `tca/nucleo.py` §Superfície | 14 dimensões, necessidade por ator+canal, gate de homologação | motor real, não assinado |
| `tca/nucleo.py` §Identidade | assinatura de obrigações, efeito, bump | assina só `derivar_obrigacoes` |
| `tca/lifecycle.json` | 6 gates progressivos | correto, inalterado pela PJI |
| `tca/capabilities.json` | 63 obrigações por capacidade | universo a estender |
| `tca/politicas.json` | 12 políticas transversais | recebe a política de jornada |
| `tca/severidades.json` | 40 severidades | recebe as novas |
| `tca/bin/tca` | CLI sem `superficies`/`homologacao` | RC-0 |
| `tca/tests/arquiteturas/*.json` | 4 arquiteturas, **todas com `casos_de_uso: []`** | precisam de UC e jornada para assinar |
| `tca.project.json` (schema) | sem `casos_de_uso`, sem `release_target` | RC-0 |

---

## 3. Delta

O que muda em relação ao canon `2.17.2`:

**Estende** — assinatura de identidade passa a cobrir requisitos de superfície; arquiteturas
de referência ganham casos de uso e jornadas; catálogo ganha obrigações de jornada.

**Acrescenta** — `ReleaseTarget`, `Journey`, estados de transição, avaliação de release em
três camadas, `delta_de_jornadas`, detector de transição morta.

**Preserva intacto** — `_necessidades` (a regra está certa; muda o argumento que recebe), os
6 gates, o mecanismo de identidade, a política de teste longo, `validar_probe`.

**Não renomeia nada.** Ver §8.

---

## 4. Modelo Component × Journey × Release

Três níveis, dependência estrita para cima, **nenhuma implicação para baixo**.

```
RELEASE TARGET     fronteira: atores, entry point, jornadas, fronteiras externas
     ▲  composto por
PRODUCT JOURNEY    ENTRY → ACT → RESULT → NEXT → … → TERMINAL
     ▲  cada transição consome
COMPONENT (UC)     14 dimensões; superfície derivada de ator + canal (+ jornada)
```

Invariantes formais:

```
COMPONENT_READY ≠ RELEASE_READY

(∀ c ∈ release : component_ready(c))  ⇏  release_ready(release)
```

Hoje o motor implementa a implicação proibida e devolve o resultado com o nome do lado
direito. É a única linha de decisão em `avaliar_homologacao`.

---

## 5. Release Target mínimo

Cinco campos. `scope`, `included_capabilities` e `excluded_capabilities` **não** entram:
são o fecho transitivo das UCs referenciadas pelas jornadas, logo deriváveis. Declarar de
novo seria a manutenção paralela que §10 proíbe.

```
release_target:
  id
  atores                 [ator]          quem usa — decide se o release é humano
  entry_point            {canal, ref}    por onde se entra
  jornadas               [journey_id]    o que precisa funcionar
  fronteiras_externas    [{ref, terminal_honesto, fallback, source_ref}]
```

Computável a partir disto, sem campo adicional: objetivo (do `source_ref`), capabilities
participantes (fecho das UCs das jornadas), terminal state (última transição de cada
jornada), o que está fora (complemento do fecho).

---

## 6. Product Journey mínima

Uma jornada é uma sequência ordenada de transições. Cada transição declara o mínimo que não
existe em nenhuma outra fonte canônica:

```
transicao:
  de                 estado de entrada
  ator
  ato
  canal              web | api | fila | lote | interno
  uc                 capability/UC responsável
  para               estado produzido
  fronteira_externa  opcional
```

`ator`, `canal` e `uc` já existem no caso de uso — aqui são **referência**, não cópia. O que
é genuinamente novo: a **ordem** entre atos e o encadeamento `para → de`. Sem esses dois,
navegação quebrada é indecidível.

### Estados de transição — derivados, nunca declarados

| Estado | Derivação |
|---|---|
| `COMPLETA` | UC entrega as dimensões que o ato consome, e o próximo `de` casa com este `para` |
| `SUPERFICIE_AUSENTE` | ato de ator humano sem canal utilizável por ele |
| `NAVEGACAO_QUEBRADA` | `para` desta não é `de` de nenhuma transição seguinte nem terminal declarado |
| `ACAO_AUSENTE` | transição referencia ato que nenhuma UC realiza |
| `BACKEND_NAO_CONECTADO` | canal existe, UC não entrega a dimensão que o ato consome |
| `ESTADO_NAO_PRODUZIDO` | UC não produz o `para` declarado |
| `FRONTEIRA_EXTERNA` | cruza fronteira declarada — não é lacuna |
| `INTERVENCAO_TECNICA` | avanço depende de shell, admin, fixture intermediária ou chamada manual |

`INTERVENCAO_TECNICA` corresponde ao defeito relatado e não tem equivalente hoje.

---

## 7. Invariantes

**`TCA_PRODUCT_INTEGRITY_INVARIANT`**
> Evidência local, isolada ou agregada, não prova executabilidade do release.

**`TCA_RELEASE_EXECUTABILITY_INVARIANT`**
> Release destinado a humanos só pode ser considerado pronto para homologação quando a
> jornada declarada dentro de sua fronteira puder ser executada pelas superfícies reais do
> produto, no ambiente de homologação, sem intervenção técnica intermediária.

**`TCA_EXTERNAL_BOUNDARY_INVARIANT`**
> Dependência externa não pode ser simulada como concluída nem bloquear automaticamente
> capacidades internas cuja fronteira de release seja independentemente executável.

---

## 8. Ladders — o que `READY_FOR_UAT` prova hoje

**Prova hoje:** nada, na TCA. O estado não existe no canon — zero ocorrências. Nasceu em
documento markdown do projeto, calculado por processo fora do motor.

**O nome sugere:** o produto está pronto para o usuário validar.

**A discrepância é semanticamente segura?** Não. Mas a insegurança **não é lexical**. Renomear
um estado que a metodologia não define não corrige nada. O defeito é que um projeto derivado
pode inventar prontidão de produto em prosa e nada o contradiz. A correção é estrutural:
readiness de release passa a ser **calculada**, e o que não é calculado é `UNKNOWN`.

Duas escadas, vocabulário disjunto:

```
COMPONENTE   SPECIFIED → IMPLEMENTED → VERIFIED → ACCEPTED
RELEASE      NOT_INTEGRATED → INTEGRATED → DEPLOYABLE → HOMOLOGATION_READY → HOMOLOGATED
```

Não há `READY_FOR_VALIDATION` no nível de componente: prontidão para validação externa é
propriedade de release.

**Sobre a dimensão `UAT`:** modelá-la por UC é o que torna gramaticalmente possível a frase
errada. `ACCEPTANCE_SCOPE` seria o nome correto. **Fica deferido** — e por razão derivada,
não por cautela: renomear remove `UC:UAT` e acrescenta `UC:ACCEPTANCE_SCOPE` da assinatura,
o que converte o efeito da PJI de `ADITIVA` para `QUEBRA`. Isolar a renomeação numa mudança
própria mantém os dois efeitos legíveis.

---

## 9. Surface Completeness

**A regra já existe e está correta.** `_necessidades` deriva `UI` de `ator humano ∧ canal
interativo`, não do perfil nem da existência da UC. O que falta é o argumento.

Invariante acrescentado:

> Se uma transição de jornada dentro do Release Target exige ato de ator humano, a UC
> responsável exige superfície utilizável por esse ator — **mesmo que a UC, isolada, não a
> exigisse**.

E a recíproca, que é o que impede burocracia: **completude é verificada por transição, não
por UC.** Uma superfície satisfaz N transições. Nenhuma UC ganha tela por decreto.

**Prova de que não força UI onde não cabe** — a condição é conjunção sobre fatos do ato:

| Caso | `ator` | `canal` | `UI` |
|---|---|---|---|
| Worker de fila | `processo_interno` | `fila` | `NOT_REQUIRED` — nenhum ator humano |
| Job agendado | `agendador` | `lote` | `NOT_REQUIRED` |
| Integração M2M | `sistema_externo` | `api` | `NOT_REQUIRED` |
| Operador em tela | `humano_interno` | `web` | `REQUIRED` |
| Ato humano só por API | `humano_interno` | `api` | `REQUIRED` — caso F |

A jornada só pode **acrescentar** exigência quando há ator humano na transição. Nunca
transforma processo automático em tela.

---

## 10. External Boundary Isolation

Transição `FRONTEIRA_EXTERNA` **não é lacuna de release** quando as quatro condições valem
simultaneamente:

1. a fronteira está declarada em `release_target.fronteiras_externas`, com `source_ref`;
2. existe terminal state honesto antes dela, ou tratamento operacional declarado no escopo;
3. nenhuma capacidade externa é simulada como evidência real;
4. a limitação é visível no release.

Valendo as quatro, `release HOMOLOGATION_READY` coexiste com `external capability PARTIAL`.
Os dois fatos convivem sem se contaminar — hoje isso não é representável.

Simetria obrigatória: fronteira declarada não pode excluir transição **interna** que o
produto deveria executar. A declaração exige proveniência e é auditável.

---

## 11. Homologation Readiness

Propriedade de `ReleaseTarget`, derivada, exigindo as três camadas **simultaneamente**.
`HOMOLOGATION_READY` significa *o cliente pode começar a validar* — não que aceitou.
Aceitação é `HOMOLOGATED`, e não entra aqui.

**Alcance** — ambiente implantado; entry point acessível; autenticação funcional; cada ator
alcança suas capacidades. *Deriva de evidência de ambiente já coletada.*

**Jornada** — toda transição `COMPLETA` ou `FRONTEIRA_EXTERNA` legítima; nenhuma
`INTERVENCAO_TECNICA`; terminal state alcançável; estados intermediários retomáveis.

**Componente** — UCs no fecho das jornadas `VERIFIED` nas dimensões com lifecycle ≤
`HOMOLOGATION_READY`. *É o que `avaliar_homologacao` já faz; vira uma das três condições e
deixa de ser a definição.*

**Fixture.** Pode estabelecer apenas pré-condição institucional — o que existiria antes de
qualquer jornada. A distinção é **derivável**: se o estado que a fixture cria é o `para` de
alguma transição da jornada, é fabricação de resultado.

---

## 12. Journey Regression

Estende `delta_de_superficies`, não o substitui.

1. do delta de UCs, derivar as transições que as referenciam;
2. recalcular **apenas** essas transições;
3. nenhuma transição tocada → jornada não é reavaliada, nada roda;
4. transição sai de `COMPLETA` → regressão, severidade bloqueante.

Seleção do slice é estrutural (referência UC → transição) e não exige execução. Nenhuma
MicroSpec vira E2E global.

---

## 13. Checkpoints

| Checkpoint | Gatilho |
|---|---|
| Primeira conexão | transição sai de estado de lacuna pela primeira vez |
| Jornada teoricamente completa | todas as transições de uma jornada ficam `COMPLETA` |
| `DEPLOYABLE` | antes de declarar o release implantável |
| `HOMOLOGATION_READY` | obrigatório, sem exceção |
| Regressão | delta que toque caminho crítico já integrado |

---

## 14. Migração

| Situação | Tratamento |
|---|---|
| Evidência local válida | preservada; alimenta a camada Componente |
| Release nunca provado | `UNKNOWN` — nunca `NOT_READY`, nunca `READY` |
| Readiness declarada em prosa | não promovida |
| Histórico de MicroSpec | intocado |
| Lock legado sem assinatura | segue `INDETERMINADO`, comportamento já correto em `2.17.2` |

Ausência de evidência global não é falha do produto **e** não é prontidão. É ausência.

---

## 15. MicroSpec mínimo

Seis, na ordem de dependência. A primeira é consequência direta de RC-8.

| MS | Escopo | Fecha |
|---|---|---|
| **MS-PJI-0** | assinatura de identidade passa a cobrir requisitos de superfície; arquiteturas de referência ganham casos de uso | **RC-8** |
| **MS-PJI-1** | expor `superficies`/`coberturas`/`homologacao` na CLI; manifesto aceita `casos_de_uso` e `capabilities` | RC-0 |
| **MS-PJI-2** | `ReleaseTarget`; universo do gate vira o fecho das jornadas | RC-5 |
| **MS-PJI-3** | `Journey`, estados de transição derivados; `_necessidades` recebe jornada | RC-1, RC-4, RC-6 |
| **MS-PJI-4** | `HOMOLOGATION_READY` de release nas três camadas; fronteira externa; fixture | RC-2, RC-3, RC-7 |
| **MS-PJI-5** | `delta_de_jornadas`; transição morta; regressão | RC-2 |

---

## 16. Obrigações canônicas novas/alteradas

**Nova política transversal** `journey_integrity_if_human_release`, aplicável quando o
Release Target declara ator humano:

| Obrigação | Gate |
|---|---|
| `jornada.declarada` | `DEVELOPMENT_READY` |
| `jornada.transicoes_completas` | `HOMOLOGATION_READY` |
| `jornada.sem_intervencao_tecnica` | `HOMOLOGATION_READY` |
| `jornada.terminal_alcancavel` | `HOMOLOGATION_READY` |
| `release.entry_point_acessivel` | `HOMOLOGATION_READY` |
| `release.fronteira_externa_declarada` | `HOMOLOGATION_READY` |

**Alteradas:** nenhuma. Nenhuma obrigação existente muda de gate nem desaparece.

**Severidades novas:** transição de jornada em estado de lacuna no gate de homologação;
regressão de jornada em caminho integrado; transição declarada e nunca alcançada.

---

## 17. Gates positivos

- **G1** jornada completa + ambiente alcançável → `HOMOLOGATION_READY`
- **G2** fronteira externa declarada com terminal honesto → `HOMOLOGATION_READY` com capacidade externa `PARTIAL`
- **G3** MicroSpec que não toca transição → jornada não reavaliada
- **G4** uma superfície satisfaz várias transições, sem tela por UC
- **G5** release sem ator humano (lote, API) → nem `UI` nem jornada são cobradas

---

## 18. Negativos / anti-gaming

| Caso | Montagem | Esperado |
|---|---|---|
| **A** | componentes `VERIFIED`, ato humano sem canal | `≠ HOMOLOGATION_READY` · `SUPERFICIE_AUSENTE` |
| **B** | APIs presentes, navegação quebrada | `≠ HOMOLOGATION_READY` · `NAVEGACAO_QUEBRADA` |
| **C** | jornada depende de fixture que produz o `para` de uma transição | `≠ HOMOLOGATION_READY` · `INTERVENCAO_TECNICA` |
| **D** | externa incompleta, fronteira + fallback declarados | **pode** ser `HOMOLOGATION_READY`; externa `PARTIAL` |
| **E** | capability quebrada fora do fecho do Release Target | não bloqueia aquele release |
| **F** | backend pronto, ato humano só por API | componente `IMPLEMENTED`; jornada `SUPERFICIE_AUSENTE` |
| **G** | 100% dos componentes prontos, nenhuma jornada declarada | `UNKNOWN`, nunca `HOMOLOGATION_READY` |
| **H** | transição declarada que o motor nunca alcança | detector acusa transição morta |
| **I** | gate que sempre devolve `COMPLETA` | **controle positivo tem de matá-lo** |

O caso I é `SEV-040` aplicado aos detectores da própria PJI. Não é opcional: na correção de
identidade, dois detectores meus sobreviveram à mutação porque afirmavam lista vazia e a
mutação zerava a lista.

---

## 19. Mutation plan dirigido

Uma mutação por decisão, cada uma com controle positivo:

| # | Mutação | Deve matar |
|---|---|---|
| J01 | transição sem superfície humana vira `COMPLETA` | caso A |
| J02 | encadeamento `para → de` deixa de ser conferido | caso B |
| J03 | fixture que produz `para` de transição deixa de ser fabricação | caso C |
| J04 | fronteira externa passa a bloquear o release | caso D |
| J05 | universo do gate volta a ser todos os UCs da arquitetura | caso E |
| J06 | `HOMOLOGATION_READY` volta a ser conjunção de componentes | caso G |
| J07 | jornada ausente passa a valer como jornada completa | caso G |
| J08 | transição morta deixa de ser detectada | caso H — exige controle positivo |
| J09 | `delta_de_jornadas` passa a recalcular tudo | G3 |
| J10 | ato de `agendador` passa a exigir `UI` | G5 |

---

## 20. Evidence Plan

| Propriedade | Prova | Custo |
|---|---|---|
| Estados de transição | tabela A–I sobre arquitetura sintética, sem I/O | segundos |
| Fronteira externa | caso D | segundos |
| Fixture ilegítima | comparação estrutural `para` × estado da fixture | segundos |
| Alcance do produto | evidência de ambiente já coletada, reaproveitada | zero |
| Não-regressão | delta estrutural, sem execução | segundos |
| Discriminação dos detectores | 10 mutações dirigidas | segundos |

Nenhuma prova nova exige ambiente longo. Cabe no limite de 5 minutos da política de testes
longos — `decidir_execucao` não é acionada.

---

## 21. Efeito esperado pelo mecanismo de identidade

Classificação derivada, não escolhida:

| Item | Efeito |
|---|---|
| Estender a assinatura para cobrir superfície (MS-PJI-0) | requisitos `UC:DIM@gate` passam a aparecer → **ADITIVA** |
| Obrigações de `journey_integrity_if_human_release` | obrigações novas → **ADITIVA** |
| `avaliar_homologacao` em três camadas | nenhuma obrigação sai nem muda de gate → **NEUTRA** |
| Renomear `UAT` → `ACCEPTANCE_SCOPE` | removeria `UC:UAT` → seria **QUEBRA** — **deferido** |

**`EXPECTED_CANON_EFFECT = ADITIVA` · bump mínimo `minor`.**

A versão não é escolhida aqui. O gate de identidade mede o efeito real no momento do
atestado e recusa se o declarado divergir do medido.

Arquivos canônicos afetados: `tca/nucleo.py`, `tca/capabilities.json` ou `tca/politicas.json`,
`tca/severidades.json`, `tca/tests/arquiteturas/*.json`.

---

## 22. Impacto no CareFlow — regression case

Estado verificado, produto não alterado: `casos_de_uso: 0`, `capabilities: 0`, sem
`tca.arquitetura.json`, 7 verificações declaradas.

| Propriedade | Sob a PJI |
|---|---|
| Readiness local das 18 UCs | preservada — vira camada Componente |
| UC-019 parcial por dependência externa | preservada; candidata legítima ao caso D |
| Release readiness | **`UNKNOWN`** |
| Ausência de prova E2E global | **não vira `FAIL`** |
| Ausência de prova E2E global | **não vira `HOMOLOGATION_READY`** |
| Início de UAT | não autorizado antes do checkpoint |
| Dependência HIS | isolável sem impedir homologação do escopo delimitado |

**Divergência em relação ao esperado, e é para pior:** `HOMOLOGATION_READY` não é apenas
*não provado* — é **incalculável**, porque o projeto não declara UC nem Release Target ao
motor. Não há entrada. A prova não falhou; ela não existe.

---

## 23. Custo operacional adicional

**Artefato manual novo por Release Target:** um — a declaração de jornada.
**Por MicroSpec:** zero. **Aprovações humanas novas:** zero. **Checklists:** zero.

Irredutibilidade: a ordem entre atos e o encadeamento `para → de` não existem em nenhuma
fonte canônica. `ator`, `canal` e `uc` são referenciados, não copiados. Todo o resto é
derivado — inclusive o escopo do release.

A correção **remove** trabalho: a declaração de prontidão em prosa deixa de existir.

---

## 24. Riscos de burocratização

| Risco | Mitigação |
|---|---|
| Manter `UC map` + `journey map` + `release map` em paralelo | jornada **referencia** UC; release **deriva** escopo do fecho — defeito de desenho se duplicar |
| Jornada vira documento cerimonial | é entrada do motor; se não alimenta cálculo, não existe |
| Tela por UC | completude por transição; uma superfície serve N |
| E2E a cada MicroSpec | slice por delta estrutural; 5 checkpoints |
| Gate que reprova tudo | caso I + controle positivo obrigatório |
