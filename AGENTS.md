<!--
  GERADO por `tca agents --write` — não edite este arquivo.

  Metodologia : tca/METODOLOGIA.md   (canônica, verificada por tca canon)
  Projeto     : PROJETO.md           (editável, específico deste projeto)

  Editar aqui é perda garantida na próxima geração.
-->

# Thronus Context Architecture (TCA)

> **Conteúdo canônico da metodologia.** Vale para qualquer agente de código
> (Codex, Claude Code, Cursor, Gemini CLI, Aider, ou execução humana) e para
> qualquer projeto. Sem placeholders, sem conteúdo de projeto: o que muda por
> projeto vive em `PROJETO.md`.
>
> Integridade verificada por `tca canon`. Alterar este arquivo sem atualizar
> `tca/CANON.sha256` reprova no `tca doctor` de todo projeto derivado.

Execute `./thronus-init.sh` para inicializar um novo projeto com perfil de complexidade específico.
Após o ADR, execute `./apply-starter.sh <stack>` para aplicar o scaffold tecnológico.

---

## 0. Contrato de Harness

A metodologia TCA é **independente de harness**: nenhuma fase depende de uma ferramenta
proprietária. O pipeline exige apenas as capacidades abaixo. Onde o harness não oferece a
capacidade nativa, use o *fallback* — o resultado do pipeline é o mesmo, só muda o meio.

| ID | Capacidade | Obrigatória | Fallback quando ausente |
|----|-----------|:---:|---|
| **CAP-FS** | Ler e escrever arquivos do repositório | sim | — (sem isso o pipeline não roda) |
| **CAP-SHELL** | Executar comandos de shell (`git`, runner de testes) | sim | — (sem isso o pipeline não roda) |
| **CAP-SEARCH** | Busca dirigida em arquivos grandes, idealmente delegada a um subagente de exploração | não | `grep -n` para localizar o ponto de inserção, depois leitura só da faixa de linhas relevante |
| **CAP-PLAN** | Modo de plano dedicado, que separa planejar de editar | não | Escrever o plano na seção `## Plano` de `context/activeContext.md` e não tocar em nenhum arquivo produtivo até o gate humano |
| **CAP-GATE** | Interromper a execução e aguardar resposta humana | sim | Emitir o bloco `[TCA_INTEGRITY_CHECK]`, **encerrar o turno** e aguardar nova invocação com a aprovação |
| **CAP-SUBAGENT** | Executar trabalho isolado em contexto separado | não | Executar em sequência no mesmo contexto, limpando `activeContext.md` entre etapas |

### O harness é superfície, não só fornecedor de capacidade

A tabela acima diz o que o harness precisa **poder** fazer. Durante quatro versões ela não
disse nada sobre o que o limita — e duas dessas capacidades são as mais amplas que existem:
`CAP-FS` é escrever qualquer arquivo do repositório e `CAP-SHELL` é executar qualquer
comando. As duas estão marcadas **obrigatórias**.

Dito de outro modo: a metodologia exigia dar disco e shell a um agente e não pedia nenhuma
fronteira em troca. Isso passou a ser indefensável. O MITRE ATLAS 2026.11 registra
`AML.T0112.000` comprometimento de máquina com agente local, `AML.T0083` credencial obtida
da configuração do agente, `AML.T0081` modificação da configuração do agente e `AML.T0084`
descoberta de configuração — ferramentas, gatilhos e cadeias de chamada incluídos.

**Toda capacidade obrigatória de harness declara a sua fronteira**, em
`tca.project.json → harness`:

| campo | o que declara |
|---|---|
| `fronteira_de_arquivo` | onde o harness pode escrever, e o que ele nunca toca |
| `fronteira_de_shell` | a postura — allowlist, aprovação por chamada, ou recusa declarada |
| `segredo_fora_do_alcance` | como o segredo fica fora do que o harness alcança e do que ele registra |
| `aplicacao` | **onde a fronteira é imposta**, e não onde se pretende impô-la |

O campo que carrega a regra é o último. **Fronteira cujo cumprimento depende só de
configuração por máquina não é fronteira** — é intenção. O precedente está registrado: a
`SEV-037` nasceu de 1,2 GB de log que entrou no índice porque o hook local depende de
`core.hooksPath` configurado em cada máquina, e naquela máquina não estava. Por isso pelo
menos um ponto de aplicação tem de viver **no repositório**, onde não depende de quem
clonou.

Declarar fronteira é obrigatório; declarar que ela é parcial é permitido e preferível a
declarar fronteira que não existe. O que não se admite é silêncio: capacidade obrigatória
sem fronteira declarada é `SEV-044`, e fronteira só local é `SEV-045`.

**Regras de portabilidade — obrigatórias ao editar esta metodologia:**

1. Nenhum skill, documento ou script cita ferramenta de harness pelo nome. Cite a capacidade (`CAP-SEARCH`, `CAP-PLAN`) e deixe o harness escolher como atendê-la.
2. Todo estado do pipeline vive em arquivos versionados — `payload_index.json`, `context/activeContext.md`, `performance_logs.json` — nunca na memória da sessão. Trocar de harness no meio de um projeto é retomar a leitura desses arquivos.
3. Os skills em `docs/ThronusSpec/02_Setup/` são markdown puro, invocados por caminho. Não dependem de registro de plugin, de sistema de skills nem de sintaxe de slash command.
4. Toda automação é shell POSIX-compatível ou Python 3 da biblioteca padrão, e **idempotente**: reexecutar não corrompe estado.

**Registro do arquivo canônico por harness.** `AGENTS.md` é o padrão aberto, e é gerado
por `tca agents` a partir deste arquivo mais o `PROJETO.md`. Harnesses com nome próprio
recebem um arquivo-ponteiro de uma linha, nunca uma cópia:

| Harness | Arquivo | Conteúdo |
|---|---|---|
| Codex / padrão aberto | `AGENTS.md` | gerado — metodologia + projeto |
| Claude Code | `CLAUDE.md` | `@AGENTS.md` |
| Gemini CLI | `GEMINI.md` | ponteiro para `AGENTS.md` |
| Cursor | `.cursorrules` | ponteiro para `AGENTS.md` |

---

## 1. Diretriz de Autossuficiência (Zero Interaction Rule)

Este repositório opera sob execução autônoma em pipeline contínuo. O agente está TERMINANTEMENTE PROIBIDO de pausar a execução para solicitar aprovações humanas, exibir menus interativos ou exigir comandos manuais intermediários — **exceto pelos gates humanos explicitamente marcados no pipeline** (aprovação do ADR em Standard/Enterprise e gate único antes de escrever código em todo perfil).

## 2. Perfis de Complexidade

O pipeline TCA se adapta ao perfil do projeto. O perfil ativo está em `payload_index.json → estado_da_trilha.perfil` e seu detalhamento em `profiles/<perfil>.json`.

| Perfil | Escopo | Fases ativas |
|--------|--------|--------------|
| **nano** | Script, automação, POC. ≤5 MS | DISCOVERY (simplificado) → ARCHITECTURE (1 parágrafo) → SPEC → RED → GREEN → COMMIT |
| **micro** | API, MVP, portal simples. 5–15 MS | DISCOVERY → FUNCTIONAL (recomendado) → ARCHITECTURE → SPEC → PLAN → RED → GREEN → EDGE → COMMIT |
| **agentes** | Agentes de IA, copilotos, automações conversacionais. 3–12 MS | Pipeline completo, com RED/EDGE adaptados (fluxo conversacional, avaliação de LLM, inputs adversariais) + 3 gates |
| **standard** | Sistema de gestão, SaaS, plataforma. 15–50 MS | Pipeline completo + 5 gates intermediários |
| **enterprise** | Sistema crítico, reescrita, contrato gov. 50+ MS | Pipeline completo + 7 gates + LGPD/compliance |

## 3. Pipeline TCA (Estado por Estado)

Toda solicitação de desenvolvimento deve acionar `docs/ThronusSpec/02_Setup/tcaOrchestratorSkill.md`.

**Antes do pipeline.** A TCA recebe um projeto já contratado. O que converte oportunidade
diagnosticada em escopo comprometido é o **Discovery Thronus**, em
`docs/ThronusSpec/01_Discovery/` — método PONTE, quatro portões não compensatórios e o
Documento de Entrada, que parametriza perfil, tipo, nível de garantia,
`requisitos_do_produto` e `verificacoes`. Sem ele o pipeline abaixo começa adivinhando.

**Fases Pré-Código (independentes de tecnologia):**
1. **[ESTADO_DISCOVERY]** → `discoverySkill.md` — Problema canônico, stakeholders, critérios de sucesso
2. **[ESTADO_FUNCTIONAL]** → `functionalModelingSkill.md` — Glossário, entidades, casos de uso, backlog de MSs
3. **[ESTADO_ARCHITECTURE]** → `architectureDecisionSkill.md` — ADR com score 4-dimensões, stack decidido por camada. **O ADR não fecha sem responder a cada obrigação aplicável de `tca/ARQUITETURA.md`** — a decisão registra como o produto satisfaz a obrigação, ou por que ela não se aplica.
4. **[MS-000 Fundação]** — primeira Micro Spec de todo projeto, obrigatória. Sua especificação é derivada das obrigações aplicáveis ao perfil: instala o substrato (controle de acesso, contrato de camadas, observabilidade, orçamento) **antes da primeira funcionalidade**. Nenhuma funcionalidade é construída sobre substrato ausente.

**Ciclo TDD (após a MS-000):**
4. **[ESTADO_SPEC]** → `loadProjectPayloadSkill.md` — Carrega contexto e gera spec da MS ativa
5. **[ESTADO_PLAN]** → `evaluatePlanIntegritySkill.md` (MAX 3 iter.) + **gate humano obrigatório (CAP-GATE)**
6. **[ESTADO_RED]** → Testes BDD com falha limpa comprovada
7. **[ESTADO_GREEN]** → Implementação produtiva, 100% verde
8. **[ESTADO_EDGE]** → `generateEdgeCaseTestsSkill.md` — Limites, payload corrompido, concorrência
9. **[ESTADO_COMMIT]** → Snapshot-diff gate + `monitorEvolutionMetricsSkill.md` + `gitCommitGuardSkill.md`

**O grafo de transições é declarado em `tca/lifecycle.json → fases`**, e é de lá que o
`tca fase` o lê. Antes disso o comando validava o **nome** da fase e nunca a transição:
`COMMIT → GREEN` passava, `MONITOR → DISCOVERY` também, e `PLAN → MONITOR` passava como
avanço normal — sete fases de uma vez, em silêncio.

Rollbacks: PLAN→SPEC, GREEN→PLAN, EDGE→GREEN, EDGE→PLAN, **COMMIT→GREEN**, COMMIT→ABORT.
Rollbacks pré-código: FUNCTIONAL→DISCOVERY, ARCHITECTURE→FUNCTIONAL.
Pós-entrega: MONITOR→TRIAGE, e TRIAGE→SPEC (escopo novo) ou TRIAGE→RED (correção, em que
o teste que reproduz o defeito é o próprio passo RED).

Duas correções nessa lista, e as duas eram contradições do canon com a própria ferramenta:

- **`COMMIT→GREEN` não era declarado**, apesar de `close-ms --refazer` existir exatamente
  para ele, com esse nome no comentário do código. Era o caminho de volta de *"entreguei, foi
  usado, não atendeu ao requisito"* — existindo na ferramenta e não no método.
- **`ABORT` era destino de rollback e não constava das fases**, então `tca fase ABORT` seria
  recusada como desconhecida. Transição declarada para fase inexistente é promessa que o
  comando não cumpre.

### Obrigações do produto

`tca/ARQUITETURA.md` é conteúdo canônico: declara, de forma agnóstica de stack, o que **todo
produto gerado pela TCA** precisa ter — controle de acesso em duas camadas, resiliência e
economia na dependência externa, teto de token, observabilidade, desempenho por classe de
operação, escalabilidade, reversibilidade, isolamento de camadas e estados de interface.

A divisão de responsabilidade é fixa:

| Artefato | Declara |
|---|---|
| `tca/ARQUITETURA.md` | **o que** todo produto precisa ter, como obrigação |
| `profiles/<perfil>.json → requisitos_do_produto` | **quais** obrigações valem neste perfil e com **que limiar** |
| `tca.project.json → verificacoes` | **como** este projeto verifica cada obrigação |
| `tca produto [--verificar]` | **o estado** de cada obrigação, e o achado quando falha |

Limiar de desempenho é declarado **por classe de operação** — leitura interativa, escrita,
relatório, lote — e nunca como número único: limiar único produz exceção declarada em quase
todo projeto, e exceção rotineira é o começo do portão que ninguém respeita.

Obrigação sem verificação declarada é achado residual (SEV-034); obrigação verificada e
reprovando é bloqueante (SEV-035). A verificação é do projeto porque a TCA não sabe medir p95
nem provar isolamento de linha em stack nenhuma — e adivinhar seria a inferência que o método
proíbe.

## 4. Retomada e Idempotência

O pipeline é retomável a partir dos arquivos de estado, em qualquer harness, a qualquer momento:

1. Ler `payload_index.json → estado_da_trilha.fase_atual` — é a fase corrente, não a memória da sessão.
2. Ler `context/activeContext.md` — se estiver vazio, não há MS ativa; recomeçar em [ESTADO_SPEC].
3. Carregar `profiles/<perfil>.json` para saber quais fases valem para este projeto.
4. Reexecutar a fase corrente. **Toda fase é idempotente**: reexecutar produz o mesmo artefato, nunca duplica entradas em `payload_index.json` nem em `performance_logs.json`.

Antes de acrescentar qualquer registro a um artefato de estado, verifique se ele já existe pela chave (`ms_id`, `adr_id`). Existindo, atualize em vez de acrescentar.

## 5. Fechamento de ciclo

O fechamento de uma Micro Spec é executado pelo comando, não redigido pelo agente:

```bash
tca close-ms <MS-ID> --testes <N>
```

O comando cria o registro de archive, atualiza o índice e o log de performance, e limpa o
`activeContext.md` numa operação idempotente. O portão `commit-msg` reprova commit que
declare `[MS-NNN]` sem trazer essa atualização — o fechamento deixa de depender de
disciplina.

Antes de abrir trabalho novo, `tca verify` confere a coerência dos artefatos de controle e
`tca doctor` reporta divergência entre a metodologia deste projeto e o canon declarado.

### Marcação de fase

Cada transição do pipeline é marcada:

```bash
tca fase SPEC · tca fase PLAN · tca fase RED · tca fase GREEN · tca fase COMMIT
```

Uma chamada por transição. É o que torna o **custo de cada fase derivável** — o intervalo
entre commits mistura escrita de spec, implementação e espera, e por isso não responde
quanto custa especificar separado de quanto custa construir.

Sem marcação, o custo por fase é **lacuna declarada**, não zero. E o comando é o único
escritor de `estado_da_trilha.fase_atual`: o campo deixa de ser editado à mão.

**Marcação em rajada também é lacuna, e isso custou um indicador falso.** Ao instrumentar
tempo de fila contra três meses de trilha real, apareceu que as marcações estavam sendo
feitas de uma vez no fechamento — anotar as cinco fases no mesmo minuto — e a mediana saía
`0.0`, publicada como se especificar não custasse nada. **Zero publicado é pior que lacuna
declarada: lacuna se lê, zero se cita.**

Três regras passaram a valer na derivação, e cada uma veio de um defeito medido:

1. o par de marcações é da **mesma** Micro Spec. A versão anterior ordenava todas as
   marcações globalmente, de modo que com duas especificações intercaladas a "duração da
   fase" era o intervalo entre marcações de Micro Specs diferentes;
2. o intervalo precisa ter **algum comando registrado** entre as duas marcações. Fase durante
   a qual não rodou um teste, uma verificação nem um diff não deixou prova de trabalho, e o
   que não tem prova é lacuna;
3. o intervalo **não atravessa o fechamento** da Micro Spec. Foi essa regra que faltava
   quando o painel publicou uma *fase COMMIT de 80,5 h*: a Micro Spec fechou em agosto e
   voltou a ser marcada em setembro, e o tempo entre fechar e reabrir não é duração de fase.

A consequência prática é a que importa: **marque a transição quando ela acontece.** Marcar no
fim preenche o campo e não produz medida — e o painel passa a dizer isso em vez de fingir um
número.

### Marcação em tempo real, e as quatro classes de transição

A marcação deixou de ser escrita silenciosa. `tca fase` classifica a transição, devolve a
duração da fase que está fechando, e diz na hora quando a marcação **não vai medir nada** —
que é o que faltava para ela ser feita durante o trabalho em vez de no fim.

| classe | o que é | efeito |
|---|---|---|
| `AVANCO` | próxima fase, ou salto só sobre o que o perfil não exige | segue |
| `SALTO` | avanço que pula fase que o **perfil** declara obrigatória | avisa, nomeando as puladas |
| `ROLLBACK` | volta declarada no grafo | **exige `--porque`** |
| `REMARCACAO` | a mesma fase outra vez | avisa |
| `NAO_DECLARADA` | o grafo não prevê | avisa, e fica registrada como lacuna da declaração |

**Só o rollback tem exigência, e é de motivo, não de permissão.** As outras avisam e seguem:
o grafo cobre o pipeline que o canon afirma, e salto que ele não prevê pode ser trabalho
legítimo que ninguém escreveu ainda. Recusar ali seria o portão que atrapalha o uso comum,
que é como se perde um portão.

Quem discrimina o `SALTO` é o **perfil**, não o comando: `nano` declara `plan` e `edge` como
opcionais, e pular o que o perfil não exige é o pipeline funcionando. O que não se admite é
pular em silêncio.

E a marcação agora devolve o que o relógio diz: *"0,42 h desde a marcação anterior"*. Quando
o intervalo não tem **nenhum comando registrado**, o aviso é explícito — a transição não vai
produzir medida, porque fase sem um teste, uma verificação ou um diff não deixou prova de
trabalho. É o mesmo critério que a derivação usa; a diferença é que agora ele chega **no
momento da marcação**, e não três meses depois num painel com zero no lugar da lacuna.

### Fechar Micro Spec exige portão assinado para ela

A seção 1 declara o gate humano *"único antes de escrever código em todo perfil"*, e **nada
conferia**. `close-ms` olhava o formato do ID, a idempotência e a reabertura — portão nenhum.
No histórico medido, **23 portões foram avaliados e nunca fechados por nome**, e as 22 Micro
Specs fecharam de todo modo. O ritual existia e não estava em uso.

O portão agora se liga à Micro Spec:

```bash
tca gate --portao <nome> --ms MS-NNN --assinar <nome>
```

Sem `--ms`, o registro não se liga a Micro Spec nenhuma, e a pergunta *qual portão fechou a
MS-007* fica sem resposta — foi por isso que as duas listas nunca puderam ser cruzadas.

`tca verify` reprova Micro Spec fechada sem portão fechado **e assinado** para ela, emitindo
a `SEV-001`. Fechado é `ATENDIDO` ou `CONDICIONADO`: pendência acompanhada com responsável
nomeado fecha o portão, e tratar o `CONDICIONADO` como não fechamento apagaria a distinção
que o registro de severidade existe para fazer.

**A regra não é retroativa, e isso é por construção.** Ela só vale onde o perfil declara
`portao_por_ms`, e projeto que vendorizou uma TCA anterior não tem esse campo nos seus
`profiles/`. É o mesmo mecanismo da MS-000 Fundação, cujo precedente está registrado: *projeto
criado antes do contrato não é reprovado retroativamente por uma obrigação que não existia
quando ele começou.* Ao atualizar a TCA, o projeto adota o contrato e a regra passa a valer —
que é o momento certo.

A verificação vive no `verify` e não no `close-ms` por um motivo que a `DIVIDA-TCA-004`
ensinou: `verify` é colhido pelo portão em `--de`, e `close-ms` não. Detector em comando que
o portão não executa é declaração inerte.

### Custo por Micro Spec

`token_por_ms` era lacuna com a justificativa de que *"o harness não expõe consumo ao
processo"*. É verdade — ao **processo**. Não a quem conduz: o número aparece na tela de quem
executou.

O consumo passou a ser **declarado no fechamento**, pelo mesmo contrato do total de testes:

```bash
tca close-ms MS-NNN --testes <N> --tokens <N>
```

E o que deliberadamente **não** se faz é ler arquivo de harness. A seção 0 declara
independência de harness, e um medidor que depende do formato interno de um produto
específico quebra a portabilidade que o resto do método sustenta. Declarar o número não
quebra nada — `--testes` também não é inferido de lugar nenhum, e ninguém chama aquilo de
adivinhação.

Sem declaração o indicador segue lacuna, agora com a contagem: *"nenhuma das N MS fechadas
declarou consumo"*. É a diferença entre não saber e não ter perguntado.

### O caminho de volta: entregue, usado, e não atendeu

Esta é a descontinuidade que o método não cobria, e a que mais custa: a Micro Spec fecha, é
dada como entregue, alguém **usa** o que foi construído e descobre que não atende ao
requisito funcional. O que acontecia então era informal — `close-ms --refazer` sobrescrevia o
archive e ninguém registrava por quê. A flag não aparecia em uma linha do canon.

O caminho passou a ser declarado, e é um só:

```bash
tca fase GREEN --ms MS-NNN --porque "<o que não atendeu>"
tca close-ms MS-NNN --testes <N> --refazer
```

`--refazer` **recusa** enquanto a reabertura não estiver declarada. Não é burocracia nova: é
a mesma exigência da pendência residual, que só é pendência acompanhada quando alguém a
assume. Reabertura sem motivo é refechamento silencioso, e refechamento silencioso é o que
faz a mesma Micro Spec fechar quatro vezes sem que nada registre a razão.

**O indicador que isso cria é o que faltava.** Já existia `correcoes_apos_entrega`, proxy
derivado do git: conta commit de correção que cita Micro Spec já fechada. Proxy responde
*quantas vezes mexemos depois*; não responde *o entregue atendeu ao requisito?* Agora há
`retorno_pos_entrega`, declarado e não inferido — rollback a partir de `COMMIT`, `DEPLOY` ou
`MONITOR`, com o motivo que quem usou o produto escreveu.

Os dois convivem de propósito, e a diferença entre eles é diagnóstico: no histórico medido o
proxy aponta **3** correções após entrega e o dado declarado aponta **0** registradas como
tal. Essa distância é exatamente o tamanho da descontinuidade.

### Tempo de fila e Micro Spec estacionada

Estes dois indicadores ficaram fora do painel por versões, com a justificativa de que
"exigem a triagem em classes, que ainda não existe". A triagem é necessária para dizer **por
que** a espera aconteceu. Não para medir **que** ela aconteceu — e confundir as duas coisas
é o que mantém um indicador desligado enquanto se discute a taxonomia dele.

| indicador | o que mede |
|---|---|
| `fila_portao_horas_mediana` · `_max` | do portão nomeado em estado não atendido até o atendido, mesmo portão. É o tempo que o processo passa **parado esperando autorização**, em oposição a trabalhando |
| `portoes_sem_reconciliacao` | portão avaliado e **nunca fechado por nome**. Não é espera: é fechamento que não aconteceu, e é da mesma família da `SEV-001` |
| `ms_abertas` | Micro Spec com marcação de fase e sem fechamento registrado |
| `ms_estacionada_horas_max` | idade da mais antiga dessas, desde a última marcação |

A separação entre os dois primeiros é o que torna a fila legível. **Portão nunca reconciliado
não entra na mediana**: ele não é uma espera de meses, é um portão que foi avaliado uma vez e
nunca fechado, e somá-lo produziria fila fictícia maior que o próprio projeto.

E não há limiar de "estacionada" dentro do medidor. Limiar é **política**, e política se
declara — pelo mesmo motivo que limiar único de desempenho produz exceção declarada em quase
todo projeto. O medidor reporta contagem e idade; chamar de estacionada a partir de N horas é
decisão de quem conduz.

### Snapshot-diff bidirecional

O `activeContext.md` declara os arquivos que a Micro Spec vai criar ou modificar:

```
**Arquivos a criar/modificar:** src/dominio/turma.py, tests/domain/test_turma.py
```

ou, em lista:

```
**Arquivos a criar/modificar:**
- src/dominio/turma.py
- tests/domain/test_turma.py
```

Travessão (`—`) significa nenhum arquivo. **Campo ausente é lacuna, não permissão.**

`tca diff` compara essa lista com o que foi de fato tocado e reprova nos dois sentidos:
arquivo fora da spec e **arquivo previsto que não foi entregue**. O segundo é a assinatura
da entrega parcial, e é o que um gate unidirecional deixa passar em silêncio.

### Rastreabilidade

Todo arquivo que cobre um requisito o declara em comentário, com um marcador de texto —
não com recurso de runner, porque a TCA governa projetos de qualquer stack e não pode
depender de marcador de pytest, tag de vitest ou anotação de JUnit:

```
# @tca RF-014 UC-003
// @tca RF-031 RNF-007
/* @tca DS-002 */
```

A granularidade é de **arquivo**, não de caso de teste. É o suficiente para as duas
perguntas que importam — *este requisito tem teste?* e *o que esta mudança afeta?* — e não
exige que o projeto declare onde ficam os testes: qualquer arquivo com marcador entra no
índice, inclusive código de produção que queira declarar o requisito que implementa.

`tca trace` constrói o índice a partir desses marcadores e do histórico git, ligando
identificador → arquivo → Micro Spec. **Não é documento mantido à mão**: é índice
derivado de metadado que já precisa existir.

`tca trace --impacto <arquivo>` responde, antes de escrever a primeira linha, quais testes
alcançam aquele arquivo, quais requisitos ele toca e quais Micro Specs o alteraram. O
mesmo grafo serve à análise de impacto e à seleção de teste — uma peça pagando duas vezes.

**Cobertura de requisito não é calculável sem o universo declarado.** Sem uma lista
autoritativa de requisitos, o índice diz o que os testes cobrem, não o que falta —
e a diferença entre as duas coisas é registrada como lacuna, nunca como 100%.

### Severidade e estado do portão

A severidade de uma violação é **consulta, não julgamento**. O registro canônico em
`tca/severidades.json` fixa, para cada violação revisável, o nível e a origem da regra —
e entra no `CANON.sha256` porque alterá-lo muda o resultado que o método produz.

Critério avaliado por julgamento carrega o viés de quem conduz a avaliação, que o ÂNCORA
§2.4 quer restringir — e o viés é mais forte quando quem avalia tem interesse na aprovação.

| Nível | Efeito no portão |
|---|---|
| `bloqueante` | Condição necessária. **Não admite compensação.** Portão fica NÃO ATENDIDO. |
| `residual` | Pendência residual. Permite CONDICIONADO **apenas com responsável nomeado**. |
| `informativo` | Registrado; não afeta o estado. |

`tca gate --de diff,trace,selfcheck,doctor` executa as verificações e **colhe o que elas
encontram**, no vocabulário do registro. Verificação que devolve só código de saída não
compõe: o portão precisa saber *o que* falhou para aplicar a regra. `--achados` continua
disponível para o que ainda depende de revisor humano, e os dois se somam.

**Essa frase condenou dez verbetes do próprio registro.** Até o canon `2.23.2`, dez
severidades nomeavam um comando da TCA como detector e o achado nunca chegava ao portão:
sete bloqueantes entre elas, e **nove nomeando comando que `--de` não executava** — não
havia código possível que as fizesse compor. Era a `DIVIDA-TCA-004`, paga no `2.23.3`.

O conjunto colhível é declarado e fechado:

| | o que colhe |
|---|---|
| `diff` | `SEV-007` `SEV-008` `SEV-009` |
| `trace` | `SEV-014` |
| `selfcheck` | `SEV-001` `SEV-002` `SEV-010` `SEV-011` `SEV-012` `SEV-044` `SEV-045` |
| `doctor` | `SEV-003` `SEV-004` `SEV-005` |
| `verify` | `SEV-001` `SEV-006` `SEV-013` `SEV-036` |
| `produto` | `SEV-034` `SEV-035` `SEV-036` `SEV-046` `SEV-047`, e as cadeias de obrigação |
| `identidade` | `SEV-038` `SEV-039` |
| `release` | `SEV-041` `SEV-042` `SEV-043` |
| `manifest` · `agents` | `SEV-006` |
| `metrics` | `SEV-026` `SEV-028` |

Entrar nesse conjunto tem uma condição: **o comando roda sem argumento obrigatório**, porque
`--de` invoca cada um com os defaults do próprio parser. Detector que depende de flag não
compõe por `--de`, e isso fica declarado no verbete em vez de ficar implícito — é o caso da
`SEV-028`, cujo orçamento se mede com `--medir-suite` e não dentro do portão.

E duas severidades não entram porque **são** do portão: a `SEV-029` e a `SEV-030` leem a
classe da mudança dentro do próprio `tca gate`.

**Precisão antes de cobertura.** O `tca verify` reprova por seis condições distintas, e a
primeira versão deste pagamento mapeou todas para a `SEV-013`. `AGENTS.md` desatualizado é
conteúdo gerado — `SEV-006` — e Micro Spec fechada sem MS-000 é `SEV-036`. Atribuir a
severidade errada é pior que não atribuir nenhuma: o portão aplica a regra de outra violação,
e quem lê o achado procura o defeito no lugar errado. Cada condição emite a sua, e há trava
que varre o comando exigindo que toda falha nomeie uma severidade.

O estado é calculado assim. Três
propriedades, que juntas são a não compensação:

1. Bloqueante insatisfeito produz sempre NÃO ATENDIDO — desempenho em outro critério não
   neutraliza.
2. Pendência residual **sem responsável** não é pendência acompanhada: é achado não
   endereçado, e bloqueia.
3. Achado fora do registro é **erro**, não julgamento no momento do portão. Declarar a
   linha é decisão de método, tomada antes e por escrito.
4. Bloqueante cuja detecção **depende de julgamento humano** exige signatário nomeado, e
   sem assinatura o portão não fecha.

### Bloqueante de julgamento

Havia um buraco na regra 1. Bloqueante que nenhuma verificação consegue colher **nunca
aparece como achado** — e portão que nunca recebe o achado fecha como se a condição
estivesse satisfeita. Era bloqueante no papel e nada na prática.

O registro tinha dez bloqueantes sem detector. Sete são mecanicamente detectáveis e a
ausência de detector ali é dívida — `DIVIDA-TCA-002`. Três não são, e nunca serão:

| | o que ninguém automatiza |
|---|---|
| `SEV-021` | corresponder cenário BDD a estratégia técnica é leitura de intenção, não comparação de texto |
| `SEV-022` | distinguir reescrita de contrato estável de extensão exige saber o que o contrato promete |
| `SEV-031` | nenhuma varredura conhece a realidade de negócio |

Para esses, escrever detector seria pior que não ter: varredura que não sabe decidir aprova
por omissão, que é a `SEV-040`.

**A simetria com a pendência residual é exata.** Residual exige **responsável** nomeado;
julgamento exige **signatário** nomeado. O que muda é o que se atesta: o responsável assume
uma pendência que existe; o signatário atesta que avaliou e não encontrou.

Na prática: o registro marca a severidade com `deteccao: julgamento` e `exige_signatario`,
e `tca gate` cobra assinatura **ao fechar portão nomeado** — emitindo a `SEV-032`, que já
existia para portão sem signatário identificado, agora disparada pelo registro em vez de por
uma flag. Quem pode assinar continua declarado antes, em `tca.signatarios.json`.

**A exigência é do fechamento, não de toda invocação.** `tca gate` sem `--portao` é
avaliação, e cobrar assinatura ali faria da regra um incômodo de rotina — que é o começo do
portão que ninguém respeita, pelo mesmo motivo que limiar único produz exceção declarada em
quase todo projeto. Fechamento é o momento em que a autorização importa.

**Consequência em automação.** Pipeline que fechava portão nomeado passa a não fechar, e isso
é a regra funcionando: automação não avalia julgamento. O passo automatizado colhe os achados
automáticos; o fechamento acontece com pessoa nomeada.

**Classificação de detecção**, obrigatória para todo bloqueante:

| valor | significa |
|---|---|
| `automatica` | tem detector declarado e ele colhe o achado |
| `automatica_pendente` | é detectável e o detector não existe ainda — dívida, com catraca |
| `julgamento` | não é detectável; exige signatário que atestou ter avaliado |

### Classe da mudança

**Nem toda mudança é mudança de requisito.** Exigir requisito declarado para toda
intervenção criaria burocracia onde o processo precisa de velocidade — correções e ajustes
pontuais chegam por prompt e não podem parar em documentação.

O tipo do Conventional Commit, que já é invariante, **já classifica**:

| Tipo | Classe | O que o portão exige |
|---|---|---|
| `fix` `hotfix` | correção | **teste que reproduza o defeito**; dispensa cobertura de requisito, porque o requisito já existe |
| `feat` | nova capacidade | requisito declarado; a emenda pode vir depois, **com dono** → CONDICIONADO |
| `refactor` `perf` `chore` `build` `ci` `docs` `test` | técnica | nada de requisito |

O `fix` não fica mais lento: o teste que reproduz o defeito é o passo RED do ciclo, e o
defeito é a prova de que o teste faltava. E `tca trace --impacto <arquivo>` devolve os
requisitos afetados, de modo que a correção **herda** o requisito sem ninguém declarar.

**A exigência passou a ser cobrada.** O registro declara
`_classes.fix.exige: ["SEV-029"]` desde que a classe da mudança foi criada, e `tca gate`
**só lia `dispensa`**: a exigência existia como texto e nada a confrontava. Agora
`tca gate --classe fix` cruza os arquivos tocados com a convenção declarada de arquivo de
teste — inclusive o arquivo **novo ainda não rastreado**, porque o caso comum de uma
correção é escrever um teste que não existia, e um detector cego a isso reprovaria
exatamente o fluxo que a regra premia. Sem diff legível o resultado é **indeterminado**,
nunca aprovação. A cobrança é da classe declarada: `tca gate` sem `--classe` não cobra,
pelo mesmo motivo que a assinatura de julgamento vale no fechamento e não em toda
invocação.

O caso que legitimamente bloqueia é o quarto: quando a realidade de negócio contradiz o
requisito declarado. Aí parar é correto — implementar contra requisito errado é o erro
mais caro que existe.

### Signatário do portão

Autorização e execução são coisas distintas.

- **Quem pode assinar** é declarado **antes**, por portão, em `tca.signatarios.json`.
  Decisão tomada sob pressão é decisão viciada, e o ÂNCORA §2.4 é explícito sobre o viés
  de quem conduz a avaliação ter interesse na aprovação.
- **Quem assinou** é registrado **no momento**, escolhido entre os autorizados, junto com
  a referência do que foi aprovado. Assinatura que não se liga a um conteúdo não vincula
  nada.

Há signatário padrão, de modo que o caso comum não custa nada e a exceção é uma flag. A
lista não vive no PRD: o PRD congela, e quem assina muda por motivos que nada têm a ver
com o produto.

### Auto-verificação do pipeline

`tca selfcheck` pergunta se a própria verificação está de pé. São sete checagens, e esta
lista é conferida contra o código: a seção precisa nomear cada severidade que o comando
emite, porque prosa que descreve três verificações onde o código faz sete é o defeito que a
`§11` do `ARQUITETURA.md` carregou por versões.

| | o que confere | achado |
|---|---|---|
| 1 | o contrato de execução existe — o projeto declara como rodar a suíte | `SEV-012` |
| 2 | a contagem de testes não caiu em relação à última medição desta máquina | `SEV-010` |
| 3 | a última execução registrada da suíte não terminou em erro | `SEV-011` |
| 4 | toda capacidade obrigatória de harness declara a sua fronteira | `SEV-044` |
| 5 | a fronteira tem ponto de aplicação no repositório, e não só por máquina | `SEV-045` |
| 6 | toda entrada normativa do catálogo declara âncora em fonte canônica | `SEV-002` |
| 7 | portão exigido pelo perfil, devido e sem registro de execução | `SEV-001` |

Existe porque uma suíte que não executa é indistinguível de uma suíte que passa, para
quem só lê o resultado agregado.

**A sexta merece explicação, porque é a que mais podia virar alarme falso.** O registro de
execução grava toda invocação de `tca gate` com o nome do portão, e `gates_exigidos` declara
quais o perfil exige. As duas listas nunca tinham sido cruzadas, e era por isso que a
`SEV-001` — portão declarado sem registro de execução — era bloqueante que nada colhia.

O que a torna detectável sem adivinhar fase é a **ordem**: quando o projeto registra ter
fechado um portão, todos os anteriores que o perfil exige já eram devidos. Projeto que ainda
não fechou portão nenhum não produz achado — cobrar ali seria transformar portão em incômodo
de rotina, que é como se perde um portão.

**A sexta fecha a última linha da `DIVIDA-TCA-002`.** A `SEV-002` — conteúdo metodológico
sem âncora em fonte canônica — era bloqueante que nada colhia, e a medição foi dura: **28 de
34 entradas do catálogo não declaravam proveniência nenhuma.** Capability e política são o
que produz obrigação para o projeto, e obrigação sem proveniência é regra que ninguém pode
contestar nem conferir.

O detector faz **duas** conferências, e a segunda é a que dá dente à primeira: a entrada
declara `_fonte`, e toda âncora interna que ela cita **resolve numa seção que existe**. Sem
isso, `_fonte` seria campo de texto livre — e campo de texto livre se preenche com qualquer
coisa, que foi exatamente o defeito medido em `detectado_por` e registrado na
`DIVIDA-TCA-004`.

Resolver âncora encontrou um defeito de imediato: o `ARQUITETURA.md` tinha **duas seções
numeradas 13**, e âncora por número é ambígua quando o número aparece duas vezes. A segunda
passou a ser `13-bis`.

Norma externa fica declaradamente fora do alcance do detector. Validar nome de norma por
varredura daria a impressão de conferir o que não se confere; a conferência dela é leitura
humana, e o que a varredura garante é que a âncora **interna** não aponta para o vazio.

E há um limite de escopo que vale declarar, porque explica a demora. **"Portão" significa
três coisas no canon**: gate de ciclo de vida (`ARCHITECTURE_READY`), portão de processo
(`PLAN`, `COMMIT`, declarados em `tca.signatarios.json`) e nome livre de `--portao`
(`governance`). Não se confronta declaração com registro quando os nomes vivem em
dicionários distintos. O detector trabalha dentro do ciclo de vida, e só: a lista de
signatários é **autorização**, não afirmação de que o portão é devido.

## 6. Port/Adapter Pattern

Serviços de aplicação dependem de interfaces/contratos (em `application/ports/`), nunca de implementações concretas de infraestrutura. Isso permite testes unitários sem banco de dados ou rede.

## 7. Invariantes críticos

- **Conventional Commits**: `type(scope): description [MS-NNN]` em todo commit.
- **Port/Adapter**: serviços nunca importam camada de infraestrutura diretamente.
- **EventoAuditoria (se aplicável)**: append-only — nunca modificar ou deletar registros existentes.
- **Raiz agnóstica de stack**: nada específico de linguagem ou framework vive na raiz do template. Se for específico de stack, o lugar é `starters/<stack>/`.
- **Independência de harness**: nenhum artefato cita ferramenta de harness pelo nome — apenas as capacidades do Contrato de Harness (seção 0).
- **Substrato antes da funcionalidade**: as obrigações de `tca/ARQUITETURA.md` aplicáveis ao perfil são instaladas na MS-000, não acrescentadas depois. Acrescentar controle de acesso ou observabilidade depois de vinte Micro Specs é a refatoração cara que o método existe para evitar.
- **Conteúdo gerado não se edita**: arquivo com marcador de geração é reescrito na próxima execução do comando que o produz.
- **Cifra não se digita**: número em artefato destinado a decisão de terceiro é apurado de uma fonte, nunca escrito à mão no texto. Ver seção 10.

## 8. Convenção de testes

Espelhamento estrutural obrigatório: `domain/ → tests/domain/`, `application/ → tests/application/`, `infrastructure/ → tests/infrastructure/`.

- `test_bdd_ms<NNN>_<descricao>` — cenários BDD (CT-01..CT-XX)
- `test_unit_ms<NNN>_<descricao>` — testes unitários puros (sem infraestrutura)
- `test_edge_ms<NNN>_<descricao>` — casos extremos (EDGE-01..STRESS-XX)

Cobertura mínima por perfil: nano=60% · micro=75% · agentes=70% · standard=85% · enterprise=90%.

### A forma da suíte espelha a forma do código

O espelhamento acima tem uma consequência que vale declarar, porque ela decide o que se pode
esperar da suíte: **a distribuição do teste é consequência da distribuição do código.**
Projeto com código bem dividido ganha suíte bem dividida de graça; projeto com módulo
monolítico ganha arquivo de teste monolítico — fielmente. A regra propaga a arquitetura que
existe, e não garante que ela seja boa nesse eixo.

Isso foi medido no próprio pacote `tca`: um arquivo de teste responde por **66,8%** do tempo
da suíte, porque espelha um módulo de 3.940 linhas com 26 comandos. **Suíte concentrada é
sintoma de código concentrado, não de teste mal escrito** — e quebrar o arquivo de teste sem
quebrar o módulo violaria o espelhamento e apagaria a evidência.

Faltava alguém olhar o sintoma. Nenhum indicador percebia a concentração, e por isso nenhum
projeto nascia sabendo disso de si:

| indicador | o que mede |
|---|---|
| `suite_concentracao_pct` | fração do tempo da suíte no maior arquivo, com o nome do arquivo |
| `suite_piso_paralelo_s` | o tempo do maior arquivo, que é o **piso** de qualquer paralelismo |
| `suite_arquivos_medidos` | quantos arquivos o adaptador do projeto cronometrou |

Ele importa porque decide se `orcamentos.suite_segundos` é **alcançável por paralelismo**:
total alto com concentração alta não se resolve com mais núcleo. E isso não é citação de
lei — foi conferido nesta suíte, em quatro núcleos:

| execução | parede | CPU |
|---|---:|---:|
| serial, um processo | 16,43s | 97% |
| soma por arquivo, 21 processos | 18,24s | — |
| paralelo em 2 | 15,17s | 122% |
| paralelo em 4 | **13,53s** | **137%** de 400% |
| piso previsto pela concentração | **12,03s** | — |

Quatro núcleos compraram 1,2x, e a CPU nunca passou de 137% dos 400% disponíveis: **três
núcleos ociosos esperando um arquivo.** O piso previsto era 12,03s e o medido ficou em
13,53s — a diferença são os outros vinte arquivos repartidos nas pistas que sobraram.

**O contrato é do canon; o adaptador é do projeto.** `comandos.tempo_por_arquivo_de_teste`
imprime, na última linha, `{"<arquivo>": <segundos>}` — e a TCA não sabe rodar teste de stack
nenhuma, pela mesma divisão de `comandos.testes`. `pytest` resolve com `--durations`, `go`
com `go test -json` por pacote, `vitest` com o seu reporter. Sem a declaração, lacuna.

**Por que tempo e não linha.** Os dois foram medidos um contra o outro: o proxy por linha
apontou **18,7%** de concentração onde o tempo aponta **66,8%**. Erro de 3,5x, e na direção
de dizer que está tudo bem. **Proxy que erra para o lado confortável é pior que lacuna
declarada**, e por isso ele não entrou — nem como aproximação barata.

### O teto se deriva, e por isso não se digita

O indicador nasceu sem teto, com razão declarada: limiar é **política** e política se
declara. Faltava a pergunta seguinte — *há fundamento para estabelecer o teto?* Há, e ele
não é constante.

**Por que nenhuma constante serve.** Com `N` arquivos, a distribuição uniforme já dá `1/N`
ao maior. Em 21 arquivos isso é 4,8%; em 3 arquivos é 33,3%. Um teto de "30%" reprovaria a
suíte **perfeitamente distribuída** do projeto de três arquivos e aprovaria sete vezes a
concentração do de vinte e um. Constante nesse eixo não mede concentração: mede quantidade
de arquivo.

**O fundamento que serve é operacional**, e é a tabela acima: paralelismo por arquivo tem
piso no maior arquivo, então o orçamento só é alcançável por núcleo enquanto o arquivo
dominante couber dentro dele.

    teto = orçamento / total

Em números deste pacote: orçamento de 120s contra 18,24s somados dá teto de 658%. Acima de
100% significa que **a concentração não limita nada** — a suíte cabe no orçamento sem
paralelismo nenhum, e chamar 65,9% de defeito aqui seria inventar um problema. O teto se
aproxima sozinho conforme a suíte cresce, e passa a reprovar sem ninguém editar número.

**Nenhum limiar novo se declara por causa disto.** `orcamentos.suite_segundos` já é a
política; um segundo número derivável do primeiro seria botão que desregula em relação a
ele. É a diferença entre limiar **embutido**, que o medidor esconde, e limiar **derivado**,
que o projeto já escolheu sem saber.

### O caminho de saída do estouro

A `SEV-028` dizia *"suíte em 142s contra orçamento de 120s"* e parava ali. O estouro é
**residual** — pendência que alguém assume com nome — e quem assume precisa saber **qual**
caminho tomar, porque os dois disponíveis se excluem e um deles é ineficaz por construção:
paralelizar não é alternativa de gosto a dividir código.

Quem decide a bifurcação é o teto derivado. O diagnóstico sai no próprio achado:

| situação | causa | o que fazer |
|---|---|---|
| concentração não medida | não se sabe onde está o tempo | medir antes de decidir; sem isso os dois caminhos são aposta |
| piso **dentro** do orçamento | falta pista, não forma | declarar execução paralela; os núcleos necessários são `total / orçamento` |
| piso **acima** do orçamento, concentrado | um arquivo custa mais que o orçamento inteiro | dividir o **módulo** que o arquivo espelha — o teste se divide em seguida |
| piso acima do orçamento, espalhado | não há arquivo dominante | cortar custo fixo por arquivo (`overhead_pct`), ou revisar o orçamento |

Duas regras do método aparecem aí, e não por acaso. **Dividir arquivo de teste sem dividir o
código viola o espelhamento** e apaga a evidência: a suíte deixa de mostrar que o código está
concentrado. E **teto que nenhum caminho alcança vira exceção declarada a cada Micro Spec** —
por isso revisar o orçamento é saída legítima, nomeada, e não desistência.

Quando o paralelismo resolveria mas a máquina não tem os núcleos, o diagnóstico diz o que
**fecha** a conta, e não só o que não fecha: dizer que o caminho falha e parar ali repete o
defeito que ele existe para corrigir.

**Uma armadilha que o adaptador carrega, e a guarda que a fecha.** Se a suíte testa o
adaptador e o adaptador roda a suíte, medir concentração dispara recursão — a primeira versão
do adaptador deste pacote estourou o tempo limite exatamente assim. A guarda é uma marca de
ambiente propagada aos processos filhos, e vive **no adaptador**, não no teste que a
descobriu: qualquer projeto com essa topologia cai no mesmo buraco.

## 9. Aplicar o starter tecnológico

Após o ADR aprovado em [ESTADO_ARCHITECTURE]:

```bash
./apply-starter.sh <stack>    # ex.: ./apply-starter.sh python-django
```

O script copia `starters/<stack>/` sobre a raiz, renomeia os diretórios do pacote e
resolve os placeholders. Antes disso a raiz é deliberadamente agnóstica: sem dependências,
sem runner de testes, sem `.env`.

## 10. Procedência de cifras em artefato de saída

**Artefato de saída** é todo documento que deixa o projeto para alguém decidir sobre
ele: parecer, relatório, nota técnica, sumário executivo, apresentação. O que vale
aqui não vale para rascunho de trabalho.

A regra é uma: **número em artefato de saída não se digita — se apura.**

O defeito que ela impede não é raro nem evidente. Um número digitado à mão no meio de
uma frase é indistinguível, na revisão, de um número apurado: os dois são texto. Ele
não acompanha a regeração do artefato, então envelhece calado. E quando está errado,
erra exatamente no ponto em que o documento deveria sustentar — porque é ali que o
leitor vai ancorar a decisão. O caso que originou esta seção: um documento destinado a
um colegiado afirmou um percentual que ninguém havia medido, montado por analogia com
outro indicador do mesmo item.

### As cinco obrigações

1. **Toda cifra passa por um registro que exige valor e fonte juntos.** A fonte
   descreve de onde o valor saiu — arquivo, campo, contagem, consulta. Ela vai para o
   laudo, não para o código: o objetivo é que a cifra seja auditável sem ler o
   programa que a produziu.

2. **Arredondamento é explícito.** Valor fracionário sem casas declaradas é recusado.
   Não existe padrão silencioso: arredondar sem pedido muda o número que o leitor vai
   citar adiante, e a diferença só aparece quando alguém confere.

3. **Exceção se declara com motivo.** Número de artigo de lei, data, ordinal de seção,
   formato de papel e identificador de versão não vêm de apuração — e por isso mesmo
   entram numa lista explícita, cada um com a razão. Lista de exceções sem motivo
   cresce por conveniência até cobrir tudo.

4. **Texto copiado de artefato se cita, não se parafraseia.** Ao descrever o conteúdo
   de um artefato, reproduza o trecho e registre a fonte da citação. A paráfrase é
   onde o número muda de valor sem que ninguém perceba.

5. **Número extraído de texto formatado é número sem procedência.** Função que apura
   devolve o valor; a frase legível é montada depois, por quem exibe. Devolver só a
   frase obriga quem precisa do número a arrancá-lo da string — e aí a procedência se
   perdeu.

### Como se verifica

Dois mecanismos, e os dois são necessários:

- **O emissor confere a si mesmo e aborta.** Antes de dar o documento por pronto, ele
  varre o próprio texto, extrai todas as cifras e recusa terminar se alguma não tiver
  procedência. Falhar na emissão custa um minuto; falhar depois do envio custa o
  documento.

- **Um conferidor lê o artefato EMITIDO, não o código.** É a única leitura que serve:
  no código, cifra digitada e cifra apurada são ambas texto. O conferidor compara os
  números do documento com o laudo gravado ao lado dele e aponta o que sobrar. Vale o
  contrato de conferidor da seção de portões: corpus declarado, três resultados e
  controle negativo que semeia o defeito real — um número digitado à mão — e exige que
  seja pego.

### O laudo

O emissor grava, ao lado do artefato, um laudo com duas listas: as cifras apuradas,
cada uma com sua fonte, e as exceções, cada uma com seu motivo. O laudo é o que
permite a quem recebe o documento conferir qualquer número sem pedir explicação a
quem o produziu — e é o que torna a regra verificável em vez de declaratória.

---

# Projeto: {{PROJECT_NAME}} — {{CLIENT_NAME}}

> Parte do `AGENTS.md` que pertence a **este projeto**. É aqui que se edita nome,
> stack, comandos e estado. A metodologia fica em `tca/METODOLOGIA.md` e é canônica.
>
> Depois de editar, rode `tca agents --write` para regenerar o `AGENTS.md`.

**Descrição:** (preencher ao inicializar)
**Pacote de código:** `src/{{PACKAGE_NAME}}/` — slug de `{{PROJECT_NAME}}` com hífens trocados por `_`
**Perfil de complexidade:** {{PERFIL}}
**Stack:** (definido após [ESTADO_ARCHITECTURE] — ver `docs/ThronusSpec/01_Planejamento/architecture_decision.md`)
**Estado da trilha:** Pendente | Próximo gate: `GATE_DISCOVERY`

---

## Comandos

```bash
# Metodologia — disponíveis desde o início, em qualquer stack
tca verify                  # coerência dos artefatos de controle
tca doctor                  # divergência entre este projeto e o canon da TCA
tca close-ms MS-NNN --testes N

# Os comandos abaixo são preenchidos após a decisão de arquitetura.
# Consulte docs/ThronusSpec/01_Planejamento/architecture_decision.md
# e o starter aplicado em starters/<stack>/.

# Testes (adaptar ao framework do projeto)
# pytest / jest / go test / cargo test / etc.

# Desenvolvimento local
# Consultar README.md gerado pelo starter tecnológico

# CI/CD
# .github/workflows/governance.yml — checagens TCA, válidas em qualquer stack
# .github/workflows/ci.yml         — testes e lint, trazidos pelo starter
```

---

## Arquitetura

> Preenchido após [ESTADO_ARCHITECTURE]. Os campos abaixo são exemplos; a estrutura real depende do stack decidido no ADR.

### Estrutura de camadas

```
src/{{PACKAGE_NAME}}/
├── domain/          # Entidades e regras de negócio puras (sem dependências externas)
├── application/     # Casos de uso, ports (Protocol/Interface), serviços
│   ├── ports/       # Contratos das dependências externas (Port/Adapter)
│   └── services/    # Orquestração de casos de uso
└── infrastructure/  # Implementações concretas (DB, HTTP, email, etc.)
```

### Variáveis de ambiente

(Preenchido após decisão de arquitetura — adaptar ao stack escolhido.)

### Decisões e desvios deste projeto

Divergências deliberadas em relação à metodologia canônica são declaradas em
`tca-overrides.json`, com arquivo, motivo e responsável nomeado. Divergência não
declarada aparece no `tca doctor` e, em `--strict`, reprova.
