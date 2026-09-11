# TCA-PJI-001 — Product Journey Integrity / Release Readiness

**Estado:** ANÁLISE — fases 1–5 (Sources → Delta → MicroSpec → Gates → Evidence Plan).
**Implementação:** não iniciada, por instrução explícita.
**Método:** TCA aplicada sobre a própria TCA, tratada como produto sob governança.
**Base verificada:** `tca/nucleo.py` (957 linhas), `tca/lifecycle.json`, `tca/capabilities.json`,
`tca/politicas.json`, `tca/severidades.json` (37), `tca/bin/tca`, os 5 perfis, e
`thronus-careflow` como caso de regressão.

---

## 1. Definição precisa do defeito metodológico

O defeito **não** é "faltou E2E" nem "faltou gate de homologação". A TCA **tem** um gate
`HOMOLOGATION_READY`, **tem** derivação de superfície por ator e canal, e **tem** 41 testes
sobre isso. O defeito é outro, e é mais grave.

### 1.1 Defeito latente — a prova global é uma dobra sobre provas locais

`nucleo.py:929` — `avaliar_homologacao()` calcula o estado do gate assim:

```
para cada caso de uso:
    para cada dimensão exigida e ainda não VERIFIED:
        se o lifecycle da dimensão ≤ HOMOLOGATION_READY: é gap
estado = BLOCKED se houver gap, senão OK
```

Isto é, literalmente:

```
RELEASE_READY  ≡  ∀ UC : UC_READY
```

A função **implementa o lado esquerdo e devolve o lado direito com outro nome**. É a
identidade que o defeito observado pede para quebrar, escrita em código, em uma única
linha de decisão.

Consequência: duas UCs podem estar `DELIVERED` com cada dimensão `VERIFIED` e **não haver
navegação entre elas**. O motor não tem como saber — ele nunca olha para a relação entre
dois casos de uso. Não existe composição. Existe soma.

### 1.2 Defeito ativo — o motor nunca foi ligado

Este é o que produziu o estado observado no CareFlow, e é pior que o anterior porque não
depende de nenhuma sutileza semântica:

| Verificação | Resultado |
|---|---|
| `casos_de_uso` em `thronus-careflow/tca.project.json` | **0** |
| `capabilities` declaradas | **0** |
| `tca.arquitetura.json` no projeto | **inexistente** |
| Comando `tca` que exponha `derivar_superficies` | **nenhum** |
| Comando `tca` que exponha `avaliar_homologacao` | **nenhum** |
| Ocorrências de `READY_FOR_UAT` no template | **0** |

O motor de superfície e homologação existe, tem 41 testes verdes, e **é inalcançável**:
nem pela CLI, nem pelo manifesto do projeto. O CareFlow declarou `READY_FOR_UAT` em
documento markdown — vocabulário que a TCA nunca definiu, nunca calculou e nunca validou.

**A metodologia cometeu sobre si mesma o defeito que está sendo pedida para impedir:**
componente especificado, implementado, verificado por teste unitário — e nunca integrado à
jornada do usuário que deveria consumi-lo. `nucleo.py` é um backend sem superfície.

### 1.3 Enunciado

> Evidência de componente foi capaz de produzir percepção de prontidão de produto, porque
> (a) a prova global é definida como conjunção de provas locais e (b) mesmo essa prova
> fraca nunca foi executada, já que o motor que a calcula não está conectado ao projeto.

---

## 2. Root causes

Ordenadas por proximidade ao estado observado.

**RC-0 — Motor não conectado ao projeto derivado.**
`derivar_superficies` e `avaliar_homologacao` não têm comando na CLI, e o schema de
`tca.project.json` não tem campo para `casos_de_uso` nem `capabilities`. Uma capacidade da
metodologia sem superfície de acionamento é indistinguível de uma capacidade inexistente.
*Esta é a causa do estado observado.*

**RC-1 — Composição definida como conjunção.**
`avaliar_homologacao` dobra UCs independentes. Não há objeto que represente a relação entre
duas UCs, logo não há o que quebrar quando a relação não existe. *Esta é a causa que
permaneceria depois de RC-0 ser corrigida.*

**RC-2 — Ausência de fronteira de release.**
`avaliar_homologacao(entrada)` avalia **todos** os casos de uso da arquitetura. Não existe
`ReleaseTarget`. Consequências simétricas: uma UC fora do escopo do release bloqueia o
release indevidamente (§14 Caso E), e não há como declarar honestamente o que está dentro.

**RC-3 — `UAT` modelada como dimensão de componente.**
`DIMENSOES` inclui `UAT` por caso de uso. Aceitação é ato sobre **produto**; modelá-la como
propriedade de UC é o que torna gramaticalmente possível dizer "esta UC está pronta para
UAT". A estrutura de dados autoriza a frase errada.

**RC-4 — Otimização bottom-up sem contraparte.**
Toda a cadeia — MicroSpec, RED/GREEN, cobertura, delta, gate — opera por unidade local. Não
há artefato cujo estado **piore** quando uma UC é concluída sem conectar-se. Sem pressão
descendente, a soma de ótimos locais é o único equilíbrio possível.

**RC-5 — Ambiente provado ≠ produto alcançável.**
`ENVIRONMENT_BASELINE_READY` pergunta "o ambiente mínimo existe e converge?". Nada pergunta
se o ator externo **alcança** o produto nesse ambiente: entry point, autenticação, sessão.
A SEV-034 demonstrou o caso extremo — a aplicação não tinha sequer módulo WSGI, e nenhum
gate anterior notou.

**RC-6 — Dependência externa sem fronteira declarada.**
`boundary_externo` é flag de UC que aciona a dimensão `INTEGRATION`. No nível de release não
há isolamento: uma UC externa incompleta vira gap e bloqueia tudo, o que cria pressão para o
anti-padrão oposto — simular o ACK para destravar.

**RC-7 — A sonda de verificação não tem controle negativo.**
*(frente incorporada — origem: campanha SEV-034)*
`validar_probe` já exige `expected_behavior`, `success_predicate`, `failure_predicate` e
`measurement_method`, e já barra predicado que compara só status. Isso nasceu do incidente
do `422`. Mas nada exige **prova de que a sonda discrimina**: que ela reprove sobre entrada
sabidamente ruim. O registro de severidades cobre dois dos três estados possíveis:

| | |
|---|---|
| `SEV-034` | obrigação **sem** verificação declarada |
| `SEV-035` | verificação declarada e **reprovando** |
| **ausente** | verificação declarada, **aprovando e sem significado** |

Duas instâncias documentadas do terceiro estado, produzidas nesta campanha: o gerador de
carga contando `422` como erro (EV-036, EV-037 reprovaram comportamento correto) e a sonda
do outbox lendo `lindex(-1)` numa lista preenchida por `LPUSH` (EV-034). Nos dois casos o
produto estava certo e o instrumento errado.

Esta causa é estrutural para a correção proposta: **os gates novos de §14 são exatamente
controles negativos.** Sem generalizar a regra, os gates de jornada nascem com a mesma
fragilidade que produziu o defeito.

---

## 3. Fontes canônicas afetadas

| Fonte | Papel hoje | Impacto |
|---|---|---|
| `tca/nucleo.py` §Superfície de entrega | derivação por UC, gate de homologação | reescrita da composição; preservar `_necessidades` |
| `tca/lifecycle.json` | 6 gates progressivos | inalterado — a ordem está certa |
| `tca/capabilities.json` | obrigação por capacidade | acrescenta obrigações de jornada |
| `tca/politicas.json` | 12 políticas transversais | acrescenta controle negativo de sonda |
| `tca/severidades.json` | 37 severidades | acrescenta o terceiro estado e a regressão de jornada |
| `tca/bin/tca` | CLI | **precisa expor o motor** — RC-0 |
| `tca.project.json` (schema) | manifesto do derivado | **precisa aceitar UCs, capabilities e release target** — RC-0 |
| `profiles/*.json` | rigor por perfil | declara se o perfil exige release humano |
| `tca/METODOLOGIA.md`, `tca/ARQUITETURA.md` | prosa normativa | reflete o modelo novo |

---

## 4. Invariantes atuais que permitiram o defeito

1. `DELIVERED(uc) ≡ ∀ dimensão exigida: VERIFIED` — verdadeiro e suficiente por UC.
2. `HOMOLOGATION_READY ≡ ∀ uc: ¬gap(uc)` — a identidade defeituosa.
3. `UAT ∈ DIMENSOES(uc)` — aceitação como propriedade local.
4. Universo do gate = todos os UCs da arquitetura — sem fronteira de release.
5. Necessidade de dimensão derivada **do UC isolado** — `_necessidades(caso, capabilities)`
   não recebe jornada, logo não pode exigir superfície por causa de uma transição.
6. Ausência de qualquer invariante que relacione dois casos de uso.

O item 5 merece registro: `_necessidades` está **correta e é boa** — deriva `UI` de ator
humano + canal interativo, exatamente como §7 pede, e recusa `NOT_REQUIRED` quando há gente
operando. O problema não é a regra; é o argumento que ela não recebe.

---

## 5. Modelo Component × Journey × Release

Três níveis, com dependência estrita para cima e **nenhuma implicação para baixo**.

```
RELEASE TARGET        fronteira declarada: escopo, atores, entrada, estado terminal
     ▲                 composto por
PRODUCT JOURNEY       ENTRY → ACT → RESULT → NEXT → … → TERMINAL
     ▲                 cada transição consome
COMPONENT (UC)        14 dimensões, superfície derivada de ator + canal
```

**Component** permanece como está. É a parte da metodologia que funciona.

**Journey** é o objeto novo, e é o mínimo necessário: uma sequência ordenada de transições.
Cada transição carrega ator, estado de entrada, ato, canal, UC responsável, estado
produzido e — quando houver — fronteira externa. O estado da transição é **derivado**, nunca
declarado:

| Estado | Derivação |
|---|---|
| `COMPLETE` | UC responsável entrega as dimensões que o ato exige, e o próximo passo é alcançável pelo mesmo canal |
| `MISSING_SURFACE` | ato humano sem canal utilizável pelo ator |
| `BROKEN_NAVIGATION` | transição existe, próximo passo não é alcançável a partir do resultado |
| `MISSING_STATE_TRANSITION` | estado produzido não é o estado de entrada do próximo passo |
| `MISSING_BACKEND` | canal existe, UC responsável não entrega a dimensão que o ato consome |
| `REQUIRES_TECHNICAL_INTERVENTION` | avanço depende de shell, admin, fixture intermediária ou chamada manual |
| `EXTERNAL_BOUNDARY` | transição cruza fronteira declarada; não é lacuna |

`REQUIRES_TECHNICAL_INTERVENTION` é o estado que corresponde ao defeito relatado e não tem
equivalente hoje.

**Release** é a fronteira. Mínimo viável — quatro campos, não nove:

```
release_target:
  id
  atores                 quem vai usar
  entry_point            por onde entra
  jornadas               lista de journey ids
  fronteiras_externas    o que fica declaradamente fora
```

`scope`/`included_capabilities`/`excluded_capabilities` são **deriváveis** das jornadas: o
escopo é o fecho transitivo das UCs referenciadas. Declarar de novo seria duplicação — §13.

---

## 6. Semântica revisada das ladders

Duas escadas, vocabulário deliberadamente disjunto para que nenhum estado de componente
possa ser lido como afirmação sobre produto.

**Componente** — sobre a UC:
`SPECIFIED → IMPLEMENTED → VERIFIED → ACCEPTED`

Note a remoção: não há `READY_FOR_VALIDATION` no nível de componente. Prontidão para
validação externa é propriedade de release. Um componente chega a `VERIFIED`; quem o aceita
é o ato de aceitação do release ao qual ele pertence.

**Release** — sobre o produto:
`NOT_INTEGRATED → INTEGRATED → DEPLOYABLE → HOMOLOGATION_READY → HOMOLOGATED`

**Sobre `READY_FOR_UAT`:** não existe no template. É vocabulário do CareFlow. Portanto não
há o que renomear na metodologia — há o que **proibir**. A correção deve tornar impossível
que um projeto derivado invente estado de prontidão de produto em prosa, fora do motor. A
medida é estrutural, não lexical: se o estado do release é calculado e o projeto não pode
declará-lo, o nome deixa de importar.

**Sobre `UAT` como dimensão (RC-3):** a dimensão permanece útil — significa "este UC tem
ator humano que precisará aceitá-lo". O que muda é o nome, para que não se confunda com o
ato de aceitação: `UAT` → `ACCEPTANCE_SCOPE`. É a única renomeação proposta, e é barata: a
dimensão é interna ao motor e não tem projeto derivado consumindo.

---

## 7. Surface Completeness

**Já implementada e correta.** `_necessidades` deriva `UI` de `ator humano ∧ canal
interativo`, e não do perfil nem da existência da UC. Um job de fila não ganha frontend por
o projeto ser enterprise; uma UC operada por gente na web não escapa de `UI` por ter API.

O que falta é o argumento: a regra decide sobre o UC isolado. A correção passa a jornada
como entrada, e acrescenta uma cláusula:

> Se uma transição de jornada dentro do Release Target exige ato de ator humano, a UC
> responsável exige superfície utilizável por esse ator — **mesmo que a UC, isolada, não a
> exigisse**.

E a recíproca, que evita burocracia: **uma superfície satisfaz N transições**. A completude
é verificada por transição, não por UC. Nenhuma UC ganha tela própria por decreto.

---

## 8. External Boundary Isolation

Regra genérica, derivada do caso CareFlow → HIS/MV sem generalizar o caso.

Uma transição marcada `EXTERNAL_BOUNDARY` **não é lacuna de release** quando as quatro
condições valem simultaneamente:

1. a fronteira está declarada em `release_target.fronteiras_externas`, com proveniência;
2. existe estado terminal honesto **antes** dela, ou tratamento operacional válido —
   fallback manual, fila de pendência, exportação estruturada;
3. nenhuma capacidade externa é simulada como evidência real;
4. a limitação é visível no release, não apenas no repositório.

Se as quatro valem, o release pode ser `HOMOLOGATION_READY` **e** a capacidade externa
permanece `INCOMPLETE`. Os dois fatos coexistem sem se contaminar — que é precisamente o que
hoje não é representável.

Simetria obrigatória: fronteira declarada não pode ser usada para **excluir** transição
interna que o produto deveria executar. A declaração exige proveniência e é auditável.

---

## 9. Homologation Readiness

`HOMOLOGATION_READY` passa a ser propriedade de `ReleaseTarget`, derivada, e exige as três
camadas simultaneamente:

**Alcance** — o produto é atingível pelo ator externo no ambiente de homologação:
entry point responde, autenticação funciona, o ator alcança suas capacidades.
*Deriva de evidência de ambiente já existente; é o que a SEV-034 mede.*

**Jornada** — toda transição de toda jornada do release está `COMPLETE` ou
`EXTERNAL_BOUNDARY` legítima; nenhuma está `REQUIRES_TECHNICAL_INTERVENTION`; o estado
terminal declarado é alcançável; estados intermediários são retomáveis.

**Componente** — as UCs no fecho das jornadas estão `VERIFIED` nas dimensões cujo lifecycle
é ≤ `HOMOLOGATION_READY`. *É o que `avaliar_homologacao` já faz — vira uma das três
condições, e deixa de ser a definição.*

**Fixture.** Pode estabelecer apenas pré-condição institucional — o que existiria antes de
qualquer jornada começar: unidade, papel, catálogo, usuário. Não pode fabricar resultado que
a própria jornada deveria produzir. A distinção é derivável: se o estado que a fixture cria é
o `estado_produzido` de alguma transição da jornada, é fabricação.

---

## 10. Journey Regression

Preserva o princípio existente — complexidade do gate proporcional ao delta. Já há
`delta_de_superficies` fazendo isso por UC; o mecanismo se estende, não se substitui.

Após MicroSpec pertencente a um Release Target:

1. do delta de UCs, derivar as transições que as referenciam — `delta_de_jornadas`;
2. recalcular **apenas** essas transições;
3. se nenhuma transição é tocada, a jornada não é reavaliada e nada roda;
4. se alguma transição sai de `COMPLETE`, é regressão: severidade nova, bloqueante.

Nenhuma MicroSpec vira E2E global. O slice é selecionado pela referência UC → transição, que
é estrutural e barata — não exige execução.

---

## 11. Release checkpoints

Prova global cara roda em quatro momentos, não a cada MicroSpec:

| Checkpoint | Gatilho |
|---|---|
| Primeira conexão | uma transição sai de `MISSING_*` pela primeira vez |
| Jornada teoricamente completa | todas as transições de uma jornada ficam `COMPLETE` |
| `DEPLOYABLE` | antes de declarar o release implantável |
| `HOMOLOGATION_READY` | obrigatório, sem exceção |

Mais o disparo por delta: alteração que toque caminho crítico já integrado.

---

## 12. Impacto nos projetos existentes

Um projeto derivado: CareFlow. Nenhum declara UCs ao motor, logo **nenhum estado calculado
existe hoje para invalidar**. O impacto é de adoção, não de migração de dados.

---

## 13. Estratégia de migração

| Situação | Tratamento |
|---|---|
| Evidência de componente existente | preservada e reaproveitada; alimenta a camada Componente |
| Estado de release nunca provado | `UNKNOWN`, nunca `NOT_READY` |
| Release declarado em prosa | não promovido; fica `UNKNOWN` até o motor rodar |
| Histórico de MicroSpec | intocado |

`UNKNOWN` é o estado que separa as duas leituras que o §15 exige não confundir: ausência de
evidência global **não é** falha do produto, e **não é** prontidão. É ausência.

---

## 14. MicroSpec mínimo da correção

Cinco, na ordem de dependência. A primeira tem valor isolado e corrige o defeito ativo.

| MS | Escopo | Fecha |
|---|---|---|
| **MS-PJI-1** | expor `superficies`, `coberturas` e `homologacao` na CLI; aceitar `casos_de_uso` e `capabilities` no manifesto do derivado | RC-0 |
| **MS-PJI-2** | `ReleaseTarget` mínimo; universo do gate passa a ser o fecho das jornadas | RC-2 |
| **MS-PJI-3** | `Journey` e estados de transição derivados; `_necessidades` recebe jornada | RC-1, RC-5 |
| **MS-PJI-4** | `HOMOLOGATION_READY` de release nas três camadas; fronteira externa; fixture | RC-3, RC-6 |
| **MS-PJI-5** | controle negativo obrigatório por sonda; `delta_de_jornadas`; regressão | RC-7, RC-4 |

---

## 15. Gates positivos

- **G1** — release com jornada completa e ambiente alcançável atinge `HOMOLOGATION_READY`.
- **G2** — release com fronteira externa declarada e terminal honesto atinge
  `HOMOLOGATION_READY` com capacidade externa `INCOMPLETE`.
- **G3** — MicroSpec que não toca transição não dispara reavaliação de jornada.
- **G4** — uma superfície satisfaz múltiplas transições sem exigir tela por UC.
- **G5** — projeto sem `ReleaseTarget` humano (lote, API) não é cobrado por `UI` nem jornada.

---

## 16. Negativos sintéticos / anti-gaming

Provam lógica sobre estruturas, não strings nem documentação.

| Caso | Montagem | Esperado |
|---|---|---|
| **A** | todas as UCs `VERIFIED`; ato humano sem canal utilizável | `≠ HOMOLOGATION_READY`, transição `MISSING_SURFACE` |
| **B** | todas as APIs presentes; navegação entre duas etapas quebrada | `≠ HOMOLOGATION_READY`, `BROKEN_NAVIGATION` |
| **C** | jornada depende de fixture que produz `estado_produzido` de transição | `≠ HOMOLOGATION_READY`, `REQUIRES_TECHNICAL_INTERVENTION` |
| **D** | integração externa sem ACK, terminal honesto anterior, fallback declarado | **pode** ser `HOMOLOGATION_READY`; capacidade externa `INCOMPLETE` |
| **E** | UC local falhando, fora do fecho do Release Target | não bloqueia aquele release |
| **F** | backend completo; ato humano obrigatório só por API | capacidade `IMPLEMENTED`; jornada `MISSING_SURFACE` |
| **G** | 100% das UCs localmente prontas, nenhuma jornada declarada | `UNKNOWN`, nunca `HOMOLOGATION_READY` |

**H — controle negativo da própria sonda** *(frente incorporada)*: cada gate acima roda
também sobre entrada que **deveria** passar. Um gate que reprova tudo passa nos casos A–C e
é inútil. É a generalização de RC-7 aplicada ao próprio mecanismo da correção.

---

## 17. Evidence Plan

| Propriedade | Como se prova | Custo |
|---|---|---|
| Superfície derivada por transição | teste unitário sobre arquitetura sintética | segundos |
| Estados de transição | tabela de casos A–G, sem I/O | segundos |
| Fronteira externa | caso D com fronteira declarada | segundos |
| Fixture ilegítima | caso C, comparação estrutural | segundos |
| Alcance do produto | evidência de ambiente **já coletada** pela SEV-034 | reaproveitada |
| Não-regressão de jornada | delta estrutural, sem execução | segundos |
| Discriminação das sondas | mutação: 1 por estado de transição | segundos |

Nenhuma prova nova exige ambiente longo. A única camada cara — alcance — reaproveita
evidência que já existe. Cabe integralmente no limite de 5 minutos da política de testes
longos.

---

## 18. Impacto esperado no CareFlow

Aplicando o modelo ao estado atual, **sem alterar o produto**:

| Propriedade | Classificação |
|---|---|
| 18 UCs com alto readiness local | preservado — vira camada Componente |
| UC-019 parcial por dependência externa | `EXTERNAL_BOUNDARY`, candidata legítima ao caso D |
| Release readiness | **`UNKNOWN`** — nunca provado, e nenhuma jornada declarada |
| `READY_FOR_UAT` (18/19) | não reconhecido pela metodologia; não promove nada |
| Início de UAT | não autorizado antes do checkpoint de jornada |
| Dependência HIS | isolável sem bloquear a homologação do restante |

Duas divergências em relação à expectativa do enunciado, e as duas importam:

**Primeira:** o esperado dizia "HOMOLOGATION_READY permanece não provado". A leitura correta
é mais forte — é **incalculável**, porque o CareFlow não declara UC alguma ao motor. Não é
que a prova falhou; é que não há entrada.

**Segunda, mais séria:** a SEV-034 mediu, contra infraestrutura real, que o CareFlow **não
tem artefato implantável** — `settings.py` declara `config.wsgi.application` e o módulo não
existe; não há Dockerfile, IaC nem Procfile. A verificação precisou de um shim para servir a
aplicação. Isso reprova a camada **Alcance** antes de qualquer discussão sobre jornada: o
release não é `DEPLOYABLE`, logo não pode ser `HOMOLOGATION_READY` por nenhum caminho.

---

## 19. Custo metodológico adicional

**Artefato manual novo por projeto:** um. A declaração de jornada — sequência de transições
com ator, ato, canal e UC responsável.

**Artefato manual novo por MicroSpec:** zero.

Justificativa de que é irredutível: a jornada é a única informação do modelo que não existe
em nenhuma fonte canônica atual. Ator, canal, UC e dimensão já estão declarados; a **ordem
entre atos** e a **relação estado-produzido → estado-de-entrada** não estão em lugar nenhum.
Sem elas, `BROKEN_NAVIGATION` é indecidível. Tudo o mais no modelo é derivado.

Mitigação: a jornada é declarada **uma vez por Release Target**, não por UC nem por
MicroSpec, e substitui a checagem manual de prontidão que hoje é feita em prosa.

---

## 20. Riscos de criar burocracia nova

| Risco | Mitigação |
|---|---|
| Jornada vira documento cerimonial | é entrada do motor; se não alimenta cálculo, não existe |
| Tela por UC | completude é por transição; uma superfície serve N |
| E2E global a cada MicroSpec | slice por delta estrutural; 4 checkpoints |
| Duplicar escopo no Release Target | escopo é derivado do fecho das jornadas |
| Gate que reprova tudo | caso H — controle negativo sobre os próprios gates |
| Nova aprovação humana | nenhuma: os estados são calculados, não assinados |

**Gate anti-burocracia:** +1 artefato por release, 0 por MicroSpec, 0 aprovações humanas
novas, 0 checklists. A correção remove trabalho manual — a declaração de prontidão em prosa
deixa de existir.

---

## Invariantes canônicos propostos

**`TCA_PRODUCT_INTEGRITY_INVARIANT`**
> Nenhuma composição de evidências locais pode, sozinha, provar que um produto está pronto
> para uso externo.

**`TCA_RELEASE_EXECUTABILITY_INVARIANT`**
> Um Release Target destinado a humanos só pode ser declarado pronto para homologação quando
> sua jornada dentro da fronteira declarada for executável pelas superfícies reais do
> produto, no ambiente destinado à homologação, sem intervenção técnica intermediária.

**`TCA_PROBE_DISCRIMINATION_INVARIANT`** *(frente incorporada)*
> Verificação que fecha obrigação precisa de controle negativo registrado: entrada
> sabidamente ruim sobre a qual a sonda reprova. Sonda que nunca foi vista reprovando não é
> evidência.
