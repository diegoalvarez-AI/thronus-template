# Arquitetura de Referência

> **Conteúdo canônico.** O que **todo produto** gerado pela TCA precisa ter, expresso como
> obrigação e não como implementação — a TCA governa projetos de qualquer stack.
>
> A decisão de arquitetura (`[ESTADO_ARCHITECTURE]`) não fecha sem responder a cada
> obrigação aplicável ao perfil. Os limiares estão em `profiles/<perfil>.json →
> requisitos_do_produto`; como se verifica cada um, o projeto declara em
> `tca.project.json → verificacoes`.
>
> Isto é **feedforward**: o produto nasce com a propriedade. Portão que confere depois é o
> último recurso, não o mecanismo.

---

## 1. Controle de acesso — duas camadas

Autorização de **ação** e isolamento de **linha** são camadas distintas e ambas obrigatórias
a partir do perfil `micro`. Se o serviço esquecer um filtro, o banco ainda barra; sem a
segunda camada, um único defeito de filtro vaza a base inteira.

**Camada de aplicação — RBAC**
- Matriz papel × recurso × ação como **dado versionado**, não código espalhado.
- **Negar por padrão.** Ausência de regra é negação, nunca permissão.
- A verificação acontece na **fronteira do serviço de aplicação** — não na view, não no
  template — porque é a camada que o Port/Adapter já isola e que se testa sem HTTP.
- Permissão de **objeto** é distinta de permissão de **modelo**. A primeira é onde o
  vazamento acontece.
- Conceder papel é, ele mesmo, uma permissão, e toda concessão é registrada em trilha
  append-only.

**Camada de dados — isolamento de linha**
- Política de linha ativa **e forçada**: sem forçar, o dono da tabela ignora a política, e o
  processo da aplicação costuma ser o dono. É a falha silenciosa clássica.
- Contexto da sessão definido **por requisição e dentro da transação**, para não vazar entre
  requisições quando há pool de conexão.
- Política separada por operação, com condição de **leitura e de escrita**. Só a de leitura
  permite mover um registro para outro tenant.
- Políticas são schema: vivem em migração versionada e reversível.

**Verificação que vale é o teste negativo**: autenticado como A, tentar ler e escrever
registro de B, e exigir zero linhas ou erro. Teste positivo não prova isolamento.

---

## 2. Dependência externa — resiliência e economia

Toda dependência externa fica **atrás de um port**. O adapter é obrigado a:

| Obrigação | Por quê |
|---|---|
| **Timeout** explícito | dependência lenta não pode virar indisponibilidade própria |
| **Retry** com recuo exponencial e jitter | retry sincronizado transforma incidente em avalanche |
| **Circuit breaker** | insistir em serviço caído consome recurso e atrasa a fila |
| **Chave de idempotência** em operação não-GET retentável | retry sem ela duplica efeito |
| **Orçamento declarado** de chamadas | dependência sem teto é custo sem teto |
| **Caminho de degradação** | falha de dependência não essencial não derruba a operação |

Falha de dependência externa **nunca cascateia**: o teste de falha de dependência é
obrigatório a partir do perfil `micro`.

---

## 3. Modelo de linguagem — a dependência com custo

Um modelo é dependência externa com uma dimensão a mais: **cada chamada tem preço**. Além
de tudo da seção 2:

- **Teto por operação, por conversa e por dia.** Sem teto, um laço de agente é
  indisponibilidade e fatura no mesmo evento.
- **Corte explícito ao atingir o teto**, com caminho de degradação declarado. Falha
  silenciosa por estouro de orçamento é o pior dos mundos.
- **Cache de prefixo** onde o provedor suportar; **lote** onde a latência permitir.
- **Prompt é conteúdo metodológico**: versionado como código, com âncora em fonte canônica
  e hash. Prompt em banco ou embutido em código de aplicação não é versionado — é perdido.
- **Registro de custo por operação**, para que o orçamento seja verificável e não estimado.
- O agente **nunca executa ação irreversível sem confirmação humana explícita**, e nunca
  finge ser humano quando questionado diretamente.

---

## 4. Observabilidade

- **Log estruturado** em formato consultável. Log em texto livre não agrega, não correlaciona
  e não serve para investigar incidente.
- **Correlation ID** gerado na borda e propagado por log, trace e rastreador de erro.
- **MS-ID carimbado no release**: erro em produção passa a apontar a Micro Spec que o
  introduziu, o que torna a transição `MONITOR → TRIAGE` precisa em vez de genérica.
- **Health separando liveness de readiness**, com checagem de dependências e timeout, e
  devolvendo versão e release. `SELECT 1` não é health check.
- **Métricas de taxa, erro e duração** por operação.
- **Trilha de acesso a dado pessoal** — quem acessou qual dado de qual titular. Para cliente
  público brasileiro é exigência legal, não refinamento.

---

## 5. Desempenho e recursos computacionais

- **Contagem de consultas assertada em teste.** É a trava mais barata contra N+1, e ela
  protege para sempre: quebra quando uma operação vai de 3 para 40 consultas.
- **Paginação obrigatória** em toda coleção. Endpoint que devolve tudo funciona até o dia em
  que não funciona.
- **Cache com invalidação declarada por Micro Spec.** Sem declarar o que invalida, dado velho
  vira defeito indepurável.
- **Orçamento de desempenho por classe de operação** — leitura interativa, escrita,
  relatório, lote — e não um número único, porque limiar único produz exceção declarada em
  quase todo projeto, e exceção rotineira é o começo do portão que ninguém respeita.
- **Orçamento de carga transferida** ao cliente, verificado no build. Para rede municipal em
  conexão ruim isso é requisito de produto, não detalhe.

---

## 6. Escalabilidade

- **Trabalho pesado fora do caminho da requisição**: relatório, geração de documento e
  importação em massa vão para fila.
- **Teste de carga com volume realista** antes do go-live, a partir do perfil `standard`.
  "Funciona com 50 registros" e "funciona com 40 mil" são sistemas diferentes.
- **Pool de conexão e timeout de instrução** no acesso a dados.

---

## 7. Reversibilidade

- **Toda migração com reversão testada** — aplicar, reverter, reaplicar — no pipeline, não
  na intenção.
- **Operação destrutiva atrás de marcador de execução única**, nunca de parâmetro de
  configuração: configuração se altera por engano; marcador, não.
- **Feature flag** para Micro Spec de raio alto.

---

## 8. Estrutura e isolamento de camadas

- Domínio **não importa framework** nem biblioteca de infraestrutura.
- Aplicação **não importa persistência** diretamente — apenas os contratos declarados em
  `application/ports/`.
- Infraestrutura é o **único ponto de acesso** a ORM, cliente HTTP e qualquer I/O externo.
- Teste que depende de infraestrutura vive na camada de integração, e não na de domínio.

**Isto é verificado mecanicamente**, não revisado: o contrato de camadas é declarado e o
build quebra quando violado. Ferramenta consolidada existe em toda stack relevante —
`import-linter`, `dependency-cruiser`, `ArchUnit`, `NetArchTest`, `depguard`, `Deptrac`.
Declarar em prosa e confiar na revisão é o que produz deriva arquitetural.

---

## 9. Interface, quando existir

- Todo componente tem os **sete estados**: padrão, foco, desabilitado, carregando, erro,
  **vazio** e sem permissão. A entrega incompleta quase sempre é a que só tem o estado feliz.
- **Zero mensagem técnica** ao usuário final: toda exceção vira instrução em português.
  Nunca expor identificador interno, nome de modelo, endpoint ou código de status.
- **Acessibilidade como invariante**, verificada no build. Para contrato público brasileiro é
  exigência legal.
- **Orçamento de interação**: número máximo de passos para a tarefa mais frequente. Quando o
  diagnóstico de maturidade indica baixa qualificação digital, o orçamento aperta.

---

## 10. O que torna isto construção, e não conferência

O `[ESTADO_ARCHITECTURE]` produz o ADR **e** a lista de obrigações aplicáveis ao perfil. A
primeira Micro Spec do projeto é a **MS-000 Fundação**, cuja especificação é derivada dessa
lista: ela instala o substrato antes da primeira funcionalidade.

Nenhuma funcionalidade é construída sobre substrato ausente. É por isso que a MS-000 é
obrigatória e não recomendada — acrescentar controle de acesso ou observabilidade depois de
vinte Micro Specs é a refatoração cara que a metodologia existe para evitar.

---

## 11. Higiene do repositório de evidência

Verificação enterprise produz evidência. Parte dela é pequena e cabe no Git:
manifesto, resultado agregado, hash, comando executado. Parte é bruta e volumosa
— log de carga, dump de banco, captura de rede, saída de soak — e não cabe.

A regra é a separação, não o descarte:

| No Git | Fora do Git |
|---|---|
| manifesto com hash, tamanho, contagem e localização | o artefato bruto |
| métricas agregadas do controle | log completo de execução |
| comando reproduzível | dump, captura, binário de evidência |

Todo artefato externo carrega SHA-256 e referência no registro de evidência. A
cadeia de custódia se prova pelo hash, não pela presença do arquivo no
versionamento.

**Limites.** Arquivo acima do limite de aviso exige avaliação antes de `git add`;
acima do limite de bloqueio é reprovado por padrão. Log, dump e diretório de
runtime nunca entram automaticamente. Nenhuma rotina de preservação de evidência
executa `git add .` indiscriminadamente — foi assim que 1,2 GB de log de acesso
entrou num índice em produção de metodologia.

**Exceção é declarada, não presumida.** O que escapa da regra vive em
`.evidencia.json`, com justificativa escrita, e não em condicional espalhada pelo
script.

A guarda roda em pre-commit **e** em CI. Hook local depende de `core.hooksPath`
configurado por máquina; o gate de CI não depende de ninguém ter lembrado.

Violação é `SEV-037`, bloqueante.

---

## 12. Derivação orientada a arquitetura

Os onze eixos acima descrevem obrigações **possíveis**. Quais delas valem para
um projeto não é o perfil que decide — é a arquitetura dele.

    requisitos (PRD/RNF)  +  arquitetura (ADR/capabilities)
      +  políticas (segurança/governança/compliance)  +  perfil (rigor)
                              ↓
                  obrigações, cada uma com origem

O catálogo em `tca/capabilities.json` fala de `queue_or_broker`, não de um
broker específico. A tecnologia entra pelo `ImplementationBinding` que o projeto
declara, e sair dela é troca de binding — não mudança de metodologia.

**Origem importa.** `REQUIREMENT_DERIVED` não exige binding: um requisito de
acessibilidade vale sem que exista capability chamada `accessibility`.
`COMPOSITE` guarda as fontes separadas, porque saber qual metade depende de
tecnologia é o que permite invalidar a evidência certa quando a tecnologia troca.

**Perfil declara rigor.** Profundidade de verificação, exigência de evidência,
políticas aplicáveis, expectativa de gate. Obrigação de perfil precisa justificar
por escrito por que é transversal — e não pode referenciar capability.

**Capability excluída é declaração.** `ArchitectureConstraint` com proveniência
impede que catálogo ou perfil reintroduzam depois o que a arquitetura excluiu.

**Gates são progressivos.** Não se exige produção para começar desenvolvimento:
cada gate avalia apenas o lifecycle dele e os anteriores.

**Ausência de executor não satisfaz capability.** Sem executor compatível o item
é `MANUAL_ACTION_REQUIRED` e continua bloqueando o gate que exigir o binding.

Ver `ADR-TCA-001`. Comandos: `tca arch`, `tca setup`, `tca produto --gate`.

### 12.1 Bootstrap e executores

`tca project init` cria a estrutura mínima e **para**: metadados, entrada
arquitetural vazia, configuração de evidência, estado de gate, estado de setup e
o índice de payload. Enquanto a arquitetura não for declarada não há capability,
não há binding e todos os gates ficam `AGUARDANDO`. Reexecutar não toca em
artefato existente.

A TCA não implementa tecnologia. Executor se declara em manifesto
`*.executor.json` — `executor_id`, tipo, capabilities e bindings atendidos, e o
que consegue fazer — e é descoberto por varredura do pacote e do projeto. O
núcleo carrega manifesto, nunca módulo de tecnologia.

Resolução é determinística: quem nomeia a capability vence quem usa curinga, e
empate resolve pelo identificador. Depender da ordem de varredura faria a mesma
arquitetura planejar coisas diferentes em máquinas diferentes.

Sem executor compatível o item é `MANUAL_ACTION_REQUIRED` — que **não** é
capability satisfeita e continua bloqueando o gate que exigir aquele binding.
Isso vale igualmente para `artifact_storage`: sem adapter, a entrega é manual e
o versionamento nunca é destino de fallback.

---

## 13. Superfície de entrega

Regra pronta não é produto entregue.

A TCA sabia dizer que uma obrigação transversal estava satisfeita e não sabia
perguntar **entregue a quem, por onde**. Um projeto podia fechar vinte e duas
Micro Specs, passar no portão de produto, e não ter uma linha de persistência,
nenhum endpoint e nenhuma tela — tudo verde, nada entregue.

Um caso de uso é `DELIVERED` quando **todas** as dimensões que ele exige estão
`VERIFIED`:

`DOMAIN` · `APPLICATION` · `PERSISTENCE` · `API` · `AUTHN` · `AUTHZ` · `AUDIT` ·
`UI` · `ERROR_STATES` · `IDEMPOTENCY` · `INTEGRATION` · `ENVIRONMENT` · `E2E` ·
`UAT`

**A necessidade é derivada dos fatos do caso de uso**, nunca do perfil: quem é o
ator, por que canal chega, se muda estado, se persiste, se é protegido, se
atravessa fronteira externa, e o que a arquitetura declara. Gente operando por
canal interativo exige tela; um job de fila não ganha frontend por o projeto ser
enterprise. Toda necessidade registra por quê.

**As coberturas são separadas** — `DOMAIN_COVERAGE`, `APPLICATION_COVERAGE`,
`DELIVERY_SURFACE_COVERAGE`, `ENVIRONMENT_COVERAGE`, `E2E_COVERAGE` e
`PRODUCT_COVERAGE`. Separadas porque agregadas escondem exatamente o defeito que
interessa: domínio a 100% e entrega a zero somam uma média confortável que não
descreve produto nenhum. `PRODUCT_COVERAGE` só chega a 100% com todas as
dimensões exigidas verificadas.

O portão `HOMOLOGATION_READY` fica entre desenvolvimento e pré-implantação, e
bloqueia com `P0_HOMOLOGATION_BLOCKER` por dimensão exigida ausente — e só por
essa. Um projeto pode adiar uma dimensão para gate posterior declarando
`lifecycle_por_dimensao` no caso de uso, com proveniência.

Os requisitos de superfície entram no plano de setup: superfície ausente é item
de backlog, não descoberta na véspera da homologação.

Comando: `tca entrega [--gate]`.

---

## 13. Identidade do canon

Versão é rótulo. Canon é conteúdo. Enquanto os dois não estiverem amarrados, dois catálogos
diferentes usam o mesmo número — e foi o que aconteceu: `2.16.1` nomeava ao mesmo tempo o
canon do template e o que o projeto derivado tinha instalado, com hashes distintos. Quem
declarasse conformidade com "TCA 2.16.1" fazia afirmação que ninguém podia contestar nem
confirmar.

**A superfície observável do canon são as obrigações que ele deriva.** Dois canons são
equivalentes, para quem consome a metodologia, quando derivam a mesma obrigação da mesma
arquitetura. Por isso a identidade não é o hash do conteúdo: é o hash do conteúdo **mais a
assinatura das obrigações** derivadas das arquiteturas de referência.

O atestado vive em `tca/IDENTIDADE.json` e fica **fora** do canon — assinatura não é parte do
documento que assina.

**Efeito de uma mudança de canon** sobre projeto já derivado, medido e não declarado:

| Efeito | Quando | Bump mínimo |
|---|---|---|
| `NEUTRA` | canon mudou, obrigação derivada não | patch |
| `ADITIVA` | obrigação nova aparece | minor |
| `QUEBRA` | obrigação some **ou muda de gate** | minor |

Adiar uma obrigação muda o contrato tanto quanto removê-la: o projeto que declarou
conformidade contava com ela naquele portão. Por isso o gate entra na assinatura.

O portão reprova quando o canon muda sem atestado, quando a obrigação muda sem atestado,
quando o rótulo não se move o bastante para o efeito medido, e quando o efeito declarado não
é o efeito medido. Violação é `SEV-038`.

**Regra declarada e inalcançável.** Obrigação que nenhuma arquitetura consegue derivar nunca
passou por prova nenhuma. `tca identidade` acusa, e toda capability do catálogo precisa de
arquitetura de referência que a exercite. Violação é `SEV-039`.

**Deriva no projeto derivado.** `tca deriva` compara o que o projeto fixou com o que está
instalado e nomeia a obrigação que entrou ou saiu. Lock antigo, sem assinatura, degrada para
`INDETERMINADO` — nunca para `OK`: deriva detectável com efeito desconhecido não é ausência
de deriva.

---

## 14. Controle negativo da verificação

O registro de severidade cobria dois estados de uma verificação e faltava o terceiro:

| | |
|---|---|
| `SEV-034` | obrigação **sem** verificação declarada |
| `SEV-035` | verificação declarada e **reprovando** |
| `SEV-040` | verificação declarada, **aprovando e sem significado** |

Sonda que nunca foi vista reprovando não é evidência. Vale nos dois sentidos: aprovar o que
está errado e reprovar o que está certo são a mesma falha de instrumento — um gerador de
carga que conta `422` como erro reprova produto por comportamento correto.

A regra alcança a própria metodologia. Na primeira versão, os testes de cobertura do catálogo
afirmavam lista vazia e **sobreviveram** à mutação que zera a lista: a mutação satisfazia a
asserção. Cada detector aqui tem controle positivo — entrada sabidamente ruim sobre a qual
ele tem de acusar.
