# DECISÃO-TCA-001 — Conter e validar

**Estado:** DECISÃO PROVISÓRIA vigente
**Decidida por:** Diego Alvarez
**Canon na data:** `2.19.3`
**Natureza:** registro de governança. Não altera canon, não move versão, não
acrescenta obrigação.

---

## 1. A decisão

**Não reverter. Não expandir. Corrigir apenas duplicação comprovada. Rodar o
motor em mais de um contexto. Depois decidir se ele vira centro ou permanece
camada de verificação.**

A decisão existe porque o problema identificado na auditoria foi de **processo,
não de código**: oito mudanças estruturais em um dia, cada uma razoável
isoladamente, somadas deslocando o centro de gravidade da metodologia — de
pipeline e portões para motor de derivação — sem nenhuma decisão explícita.

Registrar a decisão é o que impede que a próxima correção local reabra D1 por
acumulação.

---

## 2. Por que não "consolidar"

O argumento que eu apresentei para consolidar foi **eficiência retrospectiva**:
o motor detectou o que o pipeline não detectou. Isso prova o valor do
mecanismo. **Não prova que ele deva ser o centro.** As duas afirmações foram
colapsadas, e a diferença entre elas é exatamente a decisão D1.

---

## 3. Status por mudança

| Commit | Status | Razão |
|---|---|---|
| `11f76b9` identidade do canon | **mantida** | requisito explícito, mecanismo verificável |
| `21593d0` assinatura cobre entrega | **mantida** | correção medida, pré-condição da PJI |
| `5f1b947` fronteira ≠ aresta interna | **mantida** | correção direta de defeito real |
| `9c36691` obrigação da arquitetura | **mantida** | substituiu lógica defeituosa, sem convivência paralela |
| `84a9034` SEV-037 | **mantida, marcada** | mecanismo *incident-driven*, **não** princípio estrutural |
| `4063ae6` superfície de entrega | **mantida, marcada** | idem |
| `9a3a4e8` PJI | **mantida funcionalmente** | **não consolidada** como centro arquitetural até D2 resolvido e custo/benefício medido em mais de um projeto |

A marcação de `84a9034` e `4063ae6` tem consequência prática: mecanismo
incident-driven não vira premissa de derivação nem justificativa para novo
mecanismo. Ele resolve o incidente que o gerou e para ali.

---

## 4. O que está congelado

**Congelado:** evolução estrutural do motor — conceito novo, capability nova,
política nova, estado novo, camada nova, dimensão nova.

**Permitido:** correção de duplicação comprovada; correção de defeito com
evidência; aplicação do que já existe a novo contexto; medição.

Mudança de canon continua passando pelo portão de identidade, que já a torna
visível e classificada. A contenção é sobre **acrescentar**, não sobre corrigir.

---

## 5. D2 — o princípio genérico

A proposta de derivar a jornada de `default_workflow.py` foi **recusada como
regra TCA**. Ela estaria correta para o CareFlow e acoplaria a metodologia ao
desenho de um produto. O princípio genérico é:

> Quando o projeto já possuir uma fonte executável ou autoritativa de workflow,
> a PJI deve derivar dela tudo que for semanticamente equivalente e declarar
> manualmente apenas o delta irredutível.

Alguns produtos terão workflow declarativo; outros terão state machine, BPMN,
serviço de orquestração, grafo de eventos — ou nada. A abstração tem de cobrir
os quatro casos, e o caso "nada" é o majoritário: **nenhum dos dois candidatos a
segundo contexto tem fonte autoritativa de workflow.**

A abstração ainda **não foi derivada**. Derivá-la é trabalho próprio, sob
Sources → Delta → MicroSpec → Gates → Evidence Plan.

Auditoria léxica de contaminação: nenhum nome de projeto no canon. A
contaminação que a proposta recusada ia introduzir era **estrutural**, e essa
não aparece em busca por texto.

---

## 6. Os três testes

### Teste 1 — Valor marginal

> Quais classes de defeito o motor detecta que os portões e o pipeline não
> detectam?

Registro por defeito: o que era, qual mecanismo pegou, e se um portão de
processo poderia ter pegado.

Linha de base do ciclo:

| Defeito | Pegou | Portão pegaria? |
|---|---|---|
| Aprovação por vacuidade — 0 casos de uso → `OK` | motor (PJI) | não |
| 22 MS verdes, zero entrega | motor (superfície) | não |
| Obrigação inaplicável — site estático com teto de token | motor (arquitetura) | não |
| Dois canons sob `2.16.1` | motor (identidade) | não |
| `task_default_retry_delay` inerte — 180 s medidos contra 5 s declarados | **verificação de campo** | não |
| Outbox sem relay | **verificação de campo** | não |
| Auditoria contornável por `queryset.update()` | **verificação de campo** | não |
| `access.log` de 1,2 GB versionado | **incidente de execução** | não |

**Dado que corta contra o motor:** três dos defeitos mais graves do ciclo vieram
de **verificação contra infraestrutura real**, não do motor. Se a próxima rodada
repetir esse padrão, a conclusão é que o investimento pertence à verificação de
campo, e o motor é camada complementar.

### Teste 2 — Custo marginal

Medido no canon `2.19.3`:

| | |
|---|---|
| Linhas de núcleo | 1.550 (eram 0) |
| Funções públicas | 38 |
| Conceitos novos | 16 |
| Arquivos no canon | 35 (eram 30) |
| Severidades | 43 (eram 36) |
| Capabilities | 18 |
| Políticas transversais | 13 |
| Obrigações no catálogo | 69 |
| Testes de núcleo | 199 |
| Mutações do núcleo | 73 |
| Bumps de versão | 8, em um dia |
| Artefatos manuais por projeto | arquitetura declarada + 1 jornada por release |

O número que mais importa é o último: **a jornada tem 6 campos por transição e
5 deles já existem** na fonte de workflow do CareFlow. É a duplicação do D2.

### Teste 3 — Generalidade

> Os benefícios aparecem fora do CareFlow, sem modelar a TCA em torno da
> arquitetura dele?

**Segundo contexto: `thronus-os`.** Três razões:

1. é o projeto que deve derivar 100% da aplicação da metodologia;
2. **stack diferente** — Node, contra Django do CareFlow;
3. **não tem fonte autoritativa de workflow**, logo exercita o caso majoritário
   que a abstração do D2 precisa cobrir.

Terceiro contexto disponível se necessário: `QualiEdu` — Django, 64 commits,
também sem fonte de workflow.

Nenhum dos dois declara arquitetura hoje. Declarar é pré-condição de aplicar o
motor, e é o primeiro custo real a medir: quanto trabalho é declarar a
arquitetura de um projeto que nasceu sem ela.

---

## 7. Critério de saída

**Consolidar** passa a ser suportado se, em pelo menos dois contextos
independentes, o motor pegar classe real de erro que portão de processo não
pegaria, com custo de declaração proporcional.

**Conter como camada complementar** passa a ser a conclusão se o ganho aparecer
quase todo sobre estrutura específica do CareFlow, ou se o custo de declaração
dominar o benefício em projeto sem arquitetura declarada.

Até um dos dois se confirmar, **esta decisão continua vigente**.
