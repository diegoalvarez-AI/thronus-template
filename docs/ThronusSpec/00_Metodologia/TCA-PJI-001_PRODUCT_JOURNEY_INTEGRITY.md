# TCA-PJI-001 — Product Journey Integrity / Release Readiness

**Canon:** `2.18.0` (`21593d0`) · **Fases:** 1–5 · **Implementação:** não iniciada
**Revalidação:** refeita sob `2.18.0`. Não reaproveitada.
**RC-8 encerrada** por MS-PJI-0 e não carregada como causa aberta.

---

## 1. Root cause final

Sete causas confirmadas por inspeção do motor. **Uma delas ganhou instância mais forte**, e
a formulação anterior de RC-0 estava errada — corrigida abaixo.

| # | Causa | Estado | Prova |
|---|---|---|---|
| RC-1 | Readiness é dobra bottom-up por UC | **aberta** | `avaliar_homologacao` itera UCs isolados; nada olha relação entre dois |
| RC-2 | Sem Release Target canônico | **aberta** | nenhum símbolo de release no núcleo |
| RC-3 | Sem Product Journey computável | **aberta** | zero símbolos de jornada ou transição |
| RC-4 | Readiness local não prova executabilidade | **aberta** | ver RC-0 abaixo |
| RC-5 | Backend/API satisfaz capacidade sem completar jornada humana | **aberta** | `_necessidades(caso, capabilities)` — sem argumento de jornada |
| RC-6 | Sem propriedade global que impeça declarar prontidão externa | **aberta** | `avaliar_homologacao` não recebe escopo de release |
| RC-7 | Dependência externa sem isolamento no release | **aberta** | `boundary_externo` é flag de UC; o gate não conhece fronteira |
| RC-8 | Entrega fora da assinatura | **fechada** | `assinatura_de_obrigacoes` carrega o eixo `superficies` |

### RC-0 corrigida — não é "motor desligado", é **verdade vacuosa**

A derivação anterior afirmou que o motor não estava ligado ao projeto derivado. **Estava
errado.** Medido agora: o projeto derivado alimenta `architecture_input.json` com 16
capabilities e 29 requisitos, e o motor deriva **81 obrigações**. O motor de obrigações está
conectado.

O que está vazio é `casos_de_uso`. E aí aparece o defeito na forma mais pura possível:

```
casos de uso declarados : 0
gaps                    : 0
estado                  : OK
```

`avaliar_homologacao` **aprova** com zero casos de uso. A conjunção `∀ UC : ¬gap(UC)` é
verdadeira por vacuidade sobre conjunto vazio. Um projeto que não declara caso de uso nenhum
passa no portão de homologação.

Não é que a prova global seja fraca. É que **a ausência de prova é indistinguível da prova**.
Esta é a instância mais forte de RC-4 e a razão pela qual "faltou E2E" nunca descreveu o
defeito: nenhum E2E teria sido cobrado, porque não havia nada declarado a cobrar.

**Checkpoint obrigatório de executabilidade antes da homologação: ausente.**

---

## 2. Sources

| Fonte | Papel sob `2.18.0` | Efeito da PJI |
|---|---|---|
| `nucleo.py` §Superfície | 14 dimensões, necessidade por ator+canal | **consumida**, não replicada |
| `nucleo.py` §Identidade | assina obrigações **e** superfícies | mede o efeito da própria PJI |
| `nucleo.py` `avaliar_homologacao` | conjunção sobre UCs, vacuosa em vazio | substituída por três camadas |
| `_politicas_aplicaveis` | conhece `sempre` e `capability` | ganha condição de release humano |
| `politicas.json` | 12 políticas | recebe a política de jornada |
| `profiles/*.json` | cada perfil lista as políticas que adota | **precisa adotar** — ver §19 |
| `lifecycle.json` | 6 gates progressivos | inalterado |
| `tests/arquiteturas/*.json` | 5 cenários, agora no canon | `epsilon` ganha release target e jornada |

---

## 3. Delta

**Consome sem alterar:** `_necessidades`, `derivar_superficies`, `assinatura_de_superficie`.
A PJI não cria um segundo motor de superfície.

**Acrescenta:** `ReleaseTarget`, `Journey`, estados de transição, avaliação em três camadas,
`delta_de_jornadas`, detectores de integridade.

**Corrige:** a vacuidade — release sem jornada declarada passa a ser `UNKNOWN`, nunca `OK`.

**Não renomeia nada.** Ver §19.

---

## 4. Modelo final Component × Journey × Release

```
RELEASE TARGET     fronteira: atores, entry point, jornadas, fronteiras externas
     ▲  composto por
PRODUCT JOURNEY    de → ator → ato → canal → capability → para → … → terminal
     ▲  consome (não modifica)
COMPONENT (UC)     14 dimensões; superfície derivada de ator + canal — já assinada
```

```
COMPONENT_READY ≠ RELEASE_READY
(∀ c ∈ release : component_ready(c))  ⇏  release_ready(release)
∅ ⇏ release_ready                     ← a correção da vacuidade
```

Três camadas, nenhuma a mais. A camada Component permanece exatamente como está.

---

## 5. Release Target

Um artefato declarativo, cinco campos. Nada aqui duplica informação existente:

```
release_target:
  id
  atores                 [ator]        decide se o release é humano
  entry_point            {canal, ref}
  jornadas               [journey_id]
  fronteiras_externas    [{ref, terminal_honesto, fallback, source_ref}]
```

**Deriváveis, portanto ausentes:** objetivo (do `source_ref`), capabilities e UCs alcançadas
(fecho das jornadas), terminal state (última transição), exclusões (complemento do fecho).
Declarar qualquer um deles seria mapa paralelo — defeito de desenho por §16.

---

## 6. Product Journey

```
transicao:  de · ator · ato · canal · uc · para   [+ fronteira_externa]
```

`ator`, `canal` e `uc` são **referências** ao caso de uso, não cópias. O dado irredutível —
que não existe em nenhuma fonte canônica — é a **ordem entre atos** e o encadeamento
`para → de`. Sem os dois, `BROKEN_NAVIGATION` é indecidível.

---

## 7. Invariantes

**`TCA_PRODUCT_INTEGRITY_INVARIANT`**
> Evidência local, isolada ou agregada, não prova executabilidade do release. Conjunto vazio
> de evidência local prova menos ainda.

**`TCA_RELEASE_EXECUTABILITY_INVARIANT`**
> Release destinado a humanos só pode ser considerado pronto para homologação quando a
> jornada declarada dentro de sua fronteira puder ser executada pelas superfícies reais do
> produto, no ambiente de homologação, sem intervenção técnica intermediária.

**`TCA_EXTERNAL_BOUNDARY_INVARIANT`**
> Dependência externa não pode ser simulada como concluída nem bloquear automaticamente
> capacidades internas cuja fronteira de release seja independentemente executável.

---

## 8. Ladder global

```
COMPONENTE   SPECIFIED → IMPLEMENTED → VERIFIED → ACCEPTED
RELEASE      NOT_INTEGRATED → INTEGRATED → DEPLOYABLE → HOMOLOGATION_READY → HOMOLOGATED
```

Nenhum estado global é inferível por contagem ou status de UCs. Release sem jornada declarada
é `UNKNOWN` — não é o primeiro degrau, é ausência de medição.

---

## 9. Surface Completeness integrada ao `2.18.0`

A PJI **consome** a derivação já assinada. Não há segundo motor.

A regra de jornada é de **composição**, não de necessidade: a transição declara `canal`, e a
integridade verifica que a UC responsável entrega a dimensão que aquele canal exige. A
necessidade continua saindo de `_necessidades`, intocada.

**Prova de que a garantia do §5 vale por construção** — medido na simulação: o eixo
`superficies` da assinatura **não se moveu**. Consequências:

| Caso | Resultado |
|---|---|
| humano_interno · web | `UI` REQUIRED, como já era |
| humano_externo · api (não interativo) | **não recebe UI artificial** — `UC-V01` inalterado |
| worker, job, M2M | sem UI, inalterados |

Se a jornada promovesse superfície, o eixo teria se movido. Não moveu.

---

## 10. External Boundary

Transição `EXTERNAL_DEPENDENCY` não é lacuna quando, simultaneamente:

1. a fronteira está declarada em `fronteiras_externas`, com proveniência;
2. a jornada interna é executável até um terminal honesto anterior;
3. o fallback interno pertence ao escopo declarado;
4. nenhuma capacidade externa é simulada como evidência;
5. a limitação permanece observável no release.

Valendo as cinco, `release HOMOLOGATION_READY` coexiste com `capability externa PARTIAL`.
Simetria obrigatória: fronteira declarada não pode excluir transição **interna**.

---

## 11. Homologation Readiness

Propriedade de `ReleaseTarget`, derivada, anterior ao aceite. `HOMOLOGATION_READY` significa
*o cliente pode começar a validar*; `HOMOLOGATED` é o aceite e não entra aqui.

**Alcance** — ambiente implantado; entry point responde; autenticação funciona; cada ator
alcança suas capacidades. *Reaproveita evidência de ambiente existente.*

**Jornada** — toda transição `COMPLETE` ou `EXTERNAL_DEPENDENCY` legítima; nenhuma
`REQUIRES_TECHNICAL_INTERVENTION`; jornada inicia pela superfície real; estado persiste e é
retomável; terminal alcançável desde o entry point.

**Componente** — UCs no fecho das jornadas `VERIFIED` nas dimensões com lifecycle ≤
`HOMOLOGATION_READY`. É o que o motor já faz; vira **uma das três** e deixa de ser a
definição.

**Fixture** — só pré-condição institucional. Se o estado que a fixture cria é o `para` de
alguma transição, é fabricação de resultado. A distinção é derivável, não declarada.

**Vacuidade** — release sem jornada, ou jornada sem transição, é `UNKNOWN`. Nunca `OK`.

---

## 12. Journey Regression

MicroSpec toca UC → derivar transições que a referenciam → recalcular só elas → reaproveitar
evidência válida → atualizar estado da jornada.

Delta vazio de transições ⇒ jornada não reavaliada, nada executa. A seleção é estrutural e
não exige execução. Complexidade proporcional ao delta, preservada.

**Checkpoints globais** — conexão de trecho novo crítico; jornada principal teoricamente
completa; antes de `DEPLOYABLE`; **obrigatoriamente** antes de `HOMOLOGATION_READY`;
regressão em trecho crítico já integrado.

---

## 13. Migração

| Situação | Tratamento |
|---|---|
| Evidência local válida | preservada; alimenta a camada Component |
| Release nunca provado | `UNKNOWN` |
| Prontidão declarada em prosa | não promovida |
| Histórico de MicroSpec | intocado |
| Lock legado | segue `INDETERMINADO`, comportamento já correto |

`sem evidência global ≠ FAIL` **e** `sem evidência global ≠ READY`.

---

## 14. MicroSpec final

**Um** MicroSpec, `MS-PJI-1`, com cinco entregas indivisíveis — separá-las deixaria um gate
afirmando o que não prova, que é o defeito original:

1. `ReleaseTarget` e `Journey` como entrada declarativa; universo do gate vira o fecho das jornadas
2. estados de transição derivados, consumindo a superfície já assinada
3. `HOMOLOGATION_READY` nas três camadas, com correção da vacuidade
4. isolamento de fronteira externa
5. `delta_de_jornadas` e detectores de integridade

Não entram: documento por UC, aprovação nova, checklist, mapa paralelo, renomeação.

---

## 15. Gates positivos

- **G1** jornada completa + ambiente alcançável → `HOMOLOGATION_READY`
- **G2** fronteira externa declarada com terminal honesto → `HOMOLOGATION_READY` com externa `PARTIAL`
- **G3** MicroSpec que não toca transição → jornada não reavaliada
- **G4** uma superfície satisfaz várias transições
- **G5** release sem ator humano → nem `UI` nem jornada cobradas
- **G6** release sem jornada declarada → `UNKNOWN`, nunca `OK`

---

## 16. Negativos

| Caso | Esperado |
|---|---|
| **A** componentes prontos, ato humano sem superfície | não pronto · `MISSING_SURFACE` |
| **B** APIs completas, navegação quebrada | não pronto · `BROKEN_NAVIGATION` |
| **C** jornada exige fixture intermediária | não pronto · `REQUIRES_TECHNICAL_INTERVENTION` |
| **D** externa parcial, fronteira interna válida | **pode** estar pronto; externa `PARTIAL` |
| **E** capability fora do Release Target falha | não bloqueia |
| **F** backend pronto, ato humano só por canal inadequado | componente pronto; jornada incompleta |
| **G** 100% dos componentes prontos | não prova release readiness |
| **H** transição declarada e inalcançável | detectada |
| **I** terminal sem caminho desde o entry point | detectado |
| **J** detector sempre devolve jornada completa | **controle positivo mata o mutante** |
| **K** zero jornadas declaradas | `UNKNOWN` — a vacuidade |

---

## 17. Mutation plan

| # | Mutação | Mata |
|---|---|---|
| P01 | transição sem superfície humana vira completa | A |
| P02 | encadeamento `para → de` deixa de ser conferido | B |
| P03 | fixture que produz `para` deixa de ser fabricação | C |
| P04 | fronteira externa passa a bloquear | D |
| P05 | universo do gate volta a ser todos os UCs | E |
| P06 | `HOMOLOGATION_READY` volta a ser conjunção de componentes | G |
| P07 | jornada ausente passa a valer como completa | **K** |
| P08 | transição órfã deixa de ser detectada | H — exige controle positivo |
| P09 | terminal inalcançável deixa de ser detectado | I — exige controle positivo |
| P10 | `delta_de_jornadas` recalcula tudo | G3 |
| P11 | jornada promove `UI` para humano em canal não interativo | §9 |

---

## 18. Evidence Plan

| Propriedade | Prova | Custo |
|---|---|---|
| Estados de transição | tabela A–K sobre `epsilon`, sem I/O | segundos |
| Vacuidade | release sem jornada → `UNKNOWN` | segundos |
| Fronteira externa | caso D | segundos |
| Fixture ilegítima | comparação estrutural | segundos |
| Alcance | evidência de ambiente reaproveitada | zero |
| Não-regressão | delta estrutural | segundos |
| Discriminação | 11 mutações dirigidas | segundos |

Nada exige ambiente longo. `decidir_execucao` não é acionada.

---

## 19. Efeito medido pelo mecanismo `2.18.0`

**Simulado em cópia isolada e medido, não estimado:**

```
EFEITO: ADITIVA · bump minor
  epsilon/obrigacoes:  +6
  epsilon/superficies:  0   ← a jornada consome, não modifica
```

As seis: `jornada.declarada@DEVELOPMENT_READY`,
`jornada.transicoes_conectadas@HOMOLOGATION_READY`,
`jornada.sem_intervencao_tecnica@HOMOLOGATION_READY`,
`jornada.terminal_alcancavel@HOMOLOGATION_READY`,
`release.entry_point_acessivel@HOMOLOGATION_READY`,
`release.fronteira_externa_declarada@HOMOLOGATION_READY`.

Arquiteturas sem release target humano — `alpha`, `beta`, `delta`, `gamma` — **não são
afetadas**. Nenhuma obrigação existente muda de gate ou desaparece.

**Achado da simulação:** política nova é **invisível** até um perfil adotá-la —
`_politicas_aplicaveis` filtra por `perfil_cfg["politicas"]`. A primeira medição deu `NEUTRA`
por isso. A mudança de canon da PJI necessariamente toca `profiles/*.json`, e isso não era
óbvio antes de medir.

**Renomeação de `UAT`: fora da PJI.** Não é necessária para a propriedade global, e
converteria `ADITIVA` em `QUEBRA` sem necessidade.

A versão não é escolhida aqui. O portão mede no momento do atestado e recusa divergência.

---

## 20. Impacto no CareFlow

Estado medido, produto não alterado:

| Fato | Valor |
|---|---|
| `architecture_input.json` | existe, perfil `enterprise` |
| capabilities / requisitos | 16 / 29 |
| obrigações derivadas | **81** |
| `casos_de_uso` | **0** |
| `release_target` | ausente |
| `tca entrega` | "nenhum caso de uso declarado" |
| `avaliar_homologacao` | **`OK`** — por vacuidade |

O que a TCA corrigida **conseguiria** afirmar: que o release é `UNKNOWN`, e por quê — sem
jornada declarada não há o que provar. Hoje ela afirma `OK`.

O que **deixaria** de afirmar: `OK` sobre conjunto vazio.

| Distinção | Consegue? |
|---|---|
| 18 UCs localmente prontas | **não** — não estão declaradas ao motor; a prontidão vive em prosa |
| UC-019 parcial | **não**, pelo mesmo motivo |
| Ausência de Release Target | **sim** |
| Ausência de prova de jornada | **sim** |
| Impossibilidade de afirmar `HOMOLOGATION_READY` | **sim** — vira `UNKNOWN` |
| Isolar UC-019 sem bloquear o resto | **sim**, depois de declarados UCs e fronteira |

**Observação factual, sem ação:** o repositório do produto tem commit recente preparando ata
de UAT presencial. Preparação de validação externa está em curso enquanto a executabilidade
integrada permanece não provada — que é exatamente a sequência que os invariantes acima
proíbem. Registrado como evidência de regressão da metodologia, não como pedido de mudança no
produto.

---

## 21. Custo metodológico

| Métrica | Valor |
|---|---|
| Artefatos novos por Release Target | **1** (a declaração de jornada) |
| Artefatos novos por MicroSpec | **0** |
| Campos manuais novos | 5 no release target + 6 por transição, todos referências ou dados irredutíveis |
| Aprovações humanas novas | **0** |
| Checklists novos | **0** |
| Mapas paralelos | **0** — escopo é fecho derivado |

Único dado irredutível: ordem entre atos e encadeamento `para → de`. Todo o resto referencia
fonte existente. A correção **remove** trabalho: a declaração de prontidão em prosa deixa de
ter efeito.
