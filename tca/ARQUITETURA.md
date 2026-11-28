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

## 1-bis. Segredo, cifra e fronteira de rede

Esta seção nasceu de uma ausência medida. O catálogo declarava `seguranca.cifra_em_transito`,
`seguranca.cabecalhos_declarados`, `seguranca.limitacao_de_abuso` e quatro obrigações de
`segredos.*` — e **nenhuma delas era descrita em lugar nenhum deste documento**. Obrigação
sem verificação é a `SEV-034`; obrigação sem prosa não tem severidade e é o defeito gêmeo:
quem recebe o achado não tem onde ler o que ele quer dizer.

### Segredo

- **Injeção fora do código** — `segredos.injecao_fora_do_codigo`. Segredo entra por ambiente
  ou por cofre, nunca por literal e nunca por arquivo versionado.
- **Ausência no repositório** — `segredos.ausencia_no_repositorio`. Vale para o histórico,
  não só para a árvore de trabalho: segredo removido no commit seguinte continua lá.
- **Ausência em log e em evidência** — `segredos.ausencia_nos_logs` e
  `segredos.ausencia_na_evidencia`. Credencial em log bruto de evidência é credencial
  publicada com cadeia de custódia.
- **Escopo mínimo declarado** — `segredos.escopo_minimo_declarado`. Cada credencial declara
  o que alcança, e o alcance é o necessário para a operação — não o que o provedor oferece
  por padrão. *ASI03 "Enforce Task-Scoped, Time-Bound Permissions".*
- **Prazo e rotação declarados** — `segredos.prazo_e_rotacao_declarados`. Credencial tem
  validade e caminho de troca declarados, e a troca é exercitada, não suposta. Credencial
  longa e ampla é o multiplicador de raio de dano: o que ela alcança, alcança para sempre.
  *ASI02 "Just-in-Time and Ephemeral Access"; especificação do MCP, que manda emitir token
  de vida curta e `MUST` rotacionar refresh token em cliente público; OSPS Baseline `BR-07`.*

### Cifra

- **Em trânsito** — `seguranca.cifra_em_transito`. Tráfego entre fronteiras é cifrado.
  Aplica-se sempre, porque todo projeto tem fronteira.
- **Em repouso** — `seguranca.cifra_em_repouso`. Estado durável é cifrado onde repousa:
  banco, objeto, documento e cópia de segurança. **Não é obrigação universal**: ela nasce de
  haver estado durável, e por isso vive nas capabilities de armazenamento e não numa
  política `sempre`. Projeto que não guarda estado não a recebe — é a mesma regra que
  impede dar teto de token a site estático.
  *ATLAS `AML.M0012` "Encrypt Sensitive Information", `AML.M0005` e `AML.M0019`.*

A cifra de disco protege contra o roubo da máquina e **não** contra quem tem acesso
legítimo ao banco. Quando o dado é sensível a ponto de o acesso legítimo ser risco, a
decisão é cifra em nível de campo — que tem custo real em busca e em relatório, e por isso
se dimensiona antes de prometer, em vez de entrar como obrigação universal.

### Fronteira de rede

- **Cabeçalhos declarados** — `seguranca.cabecalhos_declarados`. A política de cabeçalhos é
  declarada e verificada, não herdada do padrão do servidor.
- **Limitação de abuso** — `seguranca.limitacao_de_abuso`. Teto por origem e por operação,
  com resposta declarada ao estouro.
- **Canal de saída declarado** — `seguranca.canal_de_saida_declarado`. O que o sistema pode
  alcançar para fora é lista, não consequência da rede em que ele foi instalado: destinos
  permitidos declarados, faixas privadas e link-local recusadas, e resolução de nome fixada
  onde o alvo é crítico. Entrada se controla porque o ataque chega por ela; **saída se
  controla porque o dado vai por ela** — e os três caminhos de exfiltração que o ATLAS
  2026.11 registra como `Realized` saem todos por canal que ninguém declarou:
  `AML.T0024` por API de inferência, `AML.T0086` por invocação de ferramenta e `AML.T0136`
  por interface.
  *ASI02 "Execution Sandboxes and Egress Controls"; ASI05 "Execution Environment Security";
  especificação do MCP, seção SSRF.*

**O que esta seção não cobre.** Recuperação — `recuperacao.copia_periodica`,
`recuperacao.copia_verificada` e `recuperacao.rto_medido` — também existia no catálogo sem
prosa aqui, e não entrou de carona: tem fonte própria e merecia seção própria. **Ganhou a
dela na seção 7-bis**, e foi ao escrevê-la que apareceu o defeito que a ausência de prosa
escondia. O que resta da `DIVIDA-TCA-003` é só o vínculo entre prosa e catálogo.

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
  finge ser humano quando questionado diretamente. Isto deixou de ser só esta frase: é a
  obrigação `agente.confirmacao_de_acao_irreversivel` da seção 3-bis, e é o que finalmente
  dá detector à SEV-018.

---

## 3-bis. Agente que age — a dependência que decide

Seção 3 trata o modelo como dependência com preço. Esta trata do que acontece quando a
saída do modelo **vira ação**: um agente escolhe a ferramenta, monta os argumentos e o
efeito acontece fora dele.

A diferença não é de grau. Uma chamada de modelo que erra devolve texto errado; uma ação
de agente que erra apaga registro, transfere valor ou publica o que não devia. E o atacante
mudou de lugar: o conteúdo que o agente lê — página, documento, resultado de ferramenta,
memória de conversa — passou a ser o vetor. O MITRE ATLAS 2026.11 nomeia isso com
maturidade `Realized`, não hipotética: `AML.T0051` injeção de prompt direta e indireta,
`AML.T0110` envenenamento de ferramenta de agente, `AML.T0086` exfiltração por invocação
de ferramenta, `AML.T0101` destruição de dado por invocação de ferramenta, `AML.T0017.001`
desenvolvimento autônomo de exploit.

**Fontes desta seção.** OWASP *Top 10 for Agentic Applications 2026* — ASI01 Agent Goal
Hijack, ASI02 Tool Misuse and Exploitation, ASI03 Identity and Privilege Abuse, ASI04
Agentic Supply Chain Vulnerabilities, ASI05 Unexpected Code Execution — e LLM06:2025
Excessive Agency. MITRE ATLAS 2026.11, mitigações `AML.M0024` a `AML.M0043`. Cada obrigação
abaixo cita a sua.

As nove obrigações da capability `agent_runtime`:

- **Ferramenta declarada e mínima** — `agente.ferramenta_declarada_e_minima`. Toda ferramenta que o agente pode chamar está numa
  lista versionada, e nenhuma é de propósito aberto — shell, busca arbitrária de URL,
  avaliação dinâmica. Ferramenta genérica é privilégio ilimitado com nome de função.
  *LLM06 "Minimize extensions" e "Avoid open-ended extensions"; ASI02 "Least Agency and
  Least Privilege for Tools"; ATLAS `AML.M0028`.*

- **Confirmação para ação irreversível** — `agente.confirmacao_de_acao_irreversivel` —
  com prévia do que vai acontecer. Prévia importa
  tanto quanto a confirmação: aprovar sem ver o que se aprova é carimbo.
  *LLM06 "Require user approval"; ASI02 "Action-Level Authentication and Approval";
  ATLAS `AML.M0029`.*

- **Autorização no destino** — `agente.autorizacao_no_destino`. Quem decide se a ação é permitida é o sistema que a executa,
  contra política, nunca o modelo que a propôs. O modelo pede; o destino decide.
  *LLM06 "Complete mediation"; ASI03 "Mandate Per-Action Authorization".*

- **Identidade própria, com escopo e prazo** — `agente.identidade_propria_com_prazo`. O agente não age com credencial de pessoa.
  Tem identidade não-humana, escopada à tarefa, que expira.
  *ASI03 "Enforce Task-Scoped, Time-Bound Permissions" e "Isolate Agent Identities";
  ATLAS `AML.M0026` e `AML.M0027`.*

- **Resultado de ferramenta é dado não confiável** —
  `agente.resultado_de_ferramenta_nao_confiavel`. Validado contra esquema, e nunca
  interpretado como instrução. **Esta obrigação é política nossa**: a especificação do MCP
  declara não confiáveis a descrição e a anotação da ferramenta, e não o resultado — que
  segue para o modelo sem exigência nenhuma. A fonte da obrigação é o ATLAS.
  *ATLAS `AML.M0030` "Restrict AI Agent Tool Invocation on Untrusted Data" e `AML.M0033`
  "Input and Output Validation for AI Agent Components"; ASI01, tratar entrada em
  linguagem natural como não confiável.*

- **Geração separada da execução** — `agente.geracao_separada_da_execucao`. Código que o agente produz não roda no mesmo passo em
  que é produzido: há portão de validação entre os dois, e nenhuma avaliação dinâmica em
  produção.
  *ASI05 "Architecture and Design — separate code generation from execution with validation
  gates" e "Ban eval in Production Agents".*

- **Trilha da ação** — `agente.trilha_da_acao`. Toda invocação fica registrada com parâmetros e desfecho, em trilha
  que o agente não altera, com detecção de desvio declarada. Registrar a chamada ao modelo
  e não a ação é registrar a intenção e perder o efeito.
  *ASI02 "Logging, Monitoring, and Drift Detection"; ATLAS `AML.M0024` e `AML.M0038`.*

- **Sandbox com egresso declarado** — `agente.sandbox_com_egresso_declarado`. Execução de ferramenta e de código em ambiente
  isolado, sem privilégio de administrador, com sistema de arquivos restrito e lista de
  destinos de saída permitidos.
  *ASI02 "Execution Sandboxes and Egress Controls"; ASI05 "Execution Environment
  Security"; ATLAS `AML.M0032`.*

- **Teto de uso com corte** — `agente.teto_de_uso_com_corte`. Limite por ferramenta e por sessão, com corte explícito e
  degradação declarada ao atingi-lo. Complementa o teto de chamadas da seção 3: ali o
  limite é da conversa com o modelo, aqui é do efeito no mundo.
  *ASI02 "Adaptive Tool Budgeting"; ATLAS `AML.M0036`.*

**O que esta seção não decide.** Procedência de ferramenta e de dependência que o agente
consome — assinatura, atestação, fixação por hash — pertence à cadeia de construção e tem
fonte própria (ASI04, SLSA, OSPS Baseline). Entra quando o eixo B entrar, e não aqui, para
que a fronteira da capability não vire depósito.

---

## 3-ter. Cadeia de construção — procedência do que entra e do que sai

A seção 3-bis trata do agente que age. Esta trata de **como o software chega a existir**:
que dependência entrou, quem assinou o artefato, e quem olhou o código que a máquina
escreveu.

O que mudou no cenário: a cadeia de suprimento virou alvo de primeira classe, e os
artefatos de IA entraram nela. O MITRE ATLAS 2026.11 registra com maturidade `Realized`
`AML.T0010.005` comprometimento de cadeia via ferramenta de agente, `AML.T0109` *rug pull*
de cadeia de IA, `AML.T0115.002` publicação de ferramenta de agente envenenada e
`AML.T0148` código malicioso embutido em artefato de IA.

**São duas capabilities, e a separação é deliberada.** `build_chain` vale para todo
projeto, inclusive o que não embute IA — um site estático escrito com assistência de modelo
precisa de revisão do código gerado e não precisa de inventário de modelo. `ai_supply_chain`
vale para quem carrega modelo, prompt ou definição de ferramenta. Juntar as duas repetiria
o defeito que a derivação por arquitetura corrigiu: obrigação sem nada a verificar, com
pendência aberta para sempre.

### `build_chain` — seis obrigações

- **Inventário de dependência** — `construcao.inventario_de_dependencia`. Lista de
  dependências diretas no repositório, e inventário entregue junto de cada release.
  *OSPS Baseline `QA-02.01` e `QA-02.02`.*

- **Dependência fixada** — `construcao.dependencia_fixada`. Versão fixada por arquivo de
  trava, e o pipeline resolve por ferramenta padrão do ecossistema, não por instalação
  solta. **Achado declarado:** o OSPS Baseline exige a ferramenta padrão (`BR-05.01`) e
  **não** exige fixação de versão — a exigência aqui vem do ASI04.
  *OWASP ASI04 "Dependency gatekeeping" e "Pinning"; OSPS `BR-05.01`.*

- **Dependência conferida antes de entrar** —
  `construcao.dependencia_conferida_antes_de_entrar`. Allowlist, conferência do nome
  contra erro de digitação proposital, e recusa do que não é assinado ou verificável —
  antes de instalar, não depois.
  *ASI04 "Dependency gatekeeping"; OpenSSF Concise Guide, item 4; ATLAS `AML.M0011`
  "Restrict Library Loading".*

- **Código gerado passa por revisão** — `construcao.codigo_gerado_passa_por_revisao`.
  Código produzido com assistência de modelo é identificado como tal e passa por revisão
  e análise estática antes de entrar. Identificar importa tanto quanto revisar: o que não
  se distingue não se prioriza.
  *ASI05 "Code Analysis and Monitoring" e "Pre-Production Checks". **Não é atribuível ao
  NIST SP 800-218A**: aquele perfil é de desenvolvimento de modelo — a própria tabela dele
  se chama "SSDF Community Profile for AI Model Development" — e não de código escrito por
  IA. A fronteira é da fonte, não nossa.*

- **Procedência do artefato** — `construcao.procedencia_do_artefato`. A release carrega
  procedência que identifica a saída por digest criptográfico e é assinada pela plataforma
  de build, não por um passo definido pelo usuário.
  *SLSA v1.0, nível 1 ("Provenance Exists", saída identificada por digest) e nível 2
  (assinada por plataforma hospedada); OSPS `BR-06.01`; NIST SP 800-218A `PS.3.2`, que
  cita SBOM e SLSA nominalmente.*

- **Política de vulnerabilidade com limiar** —
  `construcao.politica_de_vulnerabilidade_com_limiar`. Limiar de correção declarado por
  escrito, avaliação automática em toda mudança, e bloqueio na violação — com supressão
  possível só quando declarada como não explorável.
  *OSPS `VM-05.01`, `VM-05.03` e `VM-04.02` (VEX); ATLAS `AML.M0016`.*

### `ai_supply_chain` — três obrigações

- **Inventário de IA** — `construcao.inventario_de_ia`. Inventário que cobre modelo, dado,
  **prompt** e **agente** — e, para cada agente, as ferramentas e APIs que ele pode chamar
  e os prompts que o governam. Inventário de IA que só lista modelo descreve a metade que
  não é atacada.
  *Perfil de IA do SPDX; ATLAS `AML.M0023` "Maintain an AI Bill of Materials" e `AML.M0025`
  "Maintain AI Dataset Provenance"; NIST SP 800-218A `PS.3.2` R1, que manda rastrear a
  procedência do modelo e das bibliotecas, frameworks e pipelines usados para construí-lo.*

- **Artefato de IA verificado** — `construcao.artefato_de_ia_verificado`. Hash e assinatura
  de modelo e de definição de ferramenta conferidos **antes do carregamento**, e
  reconferidos em runtime.
  *ATLAS `AML.M0014` "Verify AI Artifacts" e `AML.M0013` "Code Signing"; ASI04 "Continuous
  validation and monitoring".*

- **Revogação de emergência** — `construcao.revogacao_de_emergencia`. Caminho que desativa
  uma ferramenta, um prompt ou uma conexão em todos os ambientes, sem depender de novo
  deploy. É o que separa descobrir o comprometimento de conter o comprometimento.
  *ASI04 "Supply chain kill switch"; ATLAS `AML.M0043` "AI Agent External Resource
  Lifecycle Management".*

**O que esta seção não decide.** Reprodutibilidade de build não entra: o OSPS Baseline não
a exige, o ASI04 a menciona sem requisito verificável, e exigi-la de todo projeto seria
limiar que produz exceção em quase todos. Fica como pergunta aberta, com fonte a obter.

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

## 7-bis. Recuperação

Quatro obrigações de recuperação existiam no catálogo e **nenhuma era descrita aqui**. A
seção 1-bis as deixou de fora de propósito, dizendo que têm fonte própria e merecem seção
própria — e a `DIVIDA-TCA-003` registrou a pendência em vez de resolvê-la de carona.

Ao escrever esta seção apareceu o defeito maior, que a ausência de prosa escondia: as duas
obrigações que **dão sentido** às outras duas eram listadas **só pelo perfil `enterprise`**.
Um projeto `standard` que declarava `backup` recebia *faça cópia periódica* e *declare o
RTO*, e não recebia nada que exigisse a cópia verificada nem o ensaio de restauração. O
catálogo entregava, para tudo abaixo de `enterprise`, exatamente a configuração que esta
seção existe para condenar: cópia que ninguém restaurou.

O filtro de perfil não acrescentava discriminação nenhuma ali. As duas políticas já valem
`aplica_se: {capability: backup}` — projeto sem backup não as recebe, e é a capability que
decide. O que a lista do perfil fazia era **subtrair** a regra de quem tem backup e não é
`enterprise`. As duas passaram a valer em `micro`, `agentes` e `standard`.

### As quatro obrigações

- **Cópia periódica** — `recuperacao.copia_periodica`. Periodicidade e janela de retenção
  declaradas, não herdadas do padrão da ferramenta. Retenção que ninguém escolheu é retenção
  que se descobre no dia do incidente, e normalmente é mais curta do que o necessário.
- **Cópia verificada** — `recuperacao.copia_verificada`. **Cópia que ninguém restaurou não é
  cópia, é arquivo.** Backup que roda e reporta sucesso prova que o processo de escrita
  terminou — e não prova que o conteúdo é restaurável, que o esquema confere, nem que a
  chave de cifra ainda existe. Verificar é restaurar e conferir o restaurado.
- **RTO medido** — `recuperacao.rto_medido`. O tempo objetivo de recuperação é **medido em
  ensaio**, não estimado em reunião. RTO declarado sem ensaio é número que se descobre errado
  no pior dia possível, e é pior que nenhum número: compromete terceiro com uma promessa que
  ninguém cronometrou.
- **Ensaio de restauração** — `escalabilidade.ensaio_de_restauracao`. O ensaio acontece com
  volume realista, pelo mesmo argumento da seção 6: *"funciona com 50 registros"* e
  *"funciona com 40 mil"* são sistemas diferentes, e restauração é justamente onde o volume
  muda a ordem de grandeza do tempo. Por isso ele vive no domínio `escalabilidade` e não em
  `recuperacao` — o que se mede ali é a escala, e é a escala que invalida o RTO.

As quatro valem em `PRE_DEPLOY_READY`: recuperação é condição para expor a alguém que não
seja o time, e não para começar a construir.

*Fonte: seção 6 deste documento, de onde vem a exigência de volume realista antes do
go-live, e seção 7, com a qual recuperação faz par — reversibilidade desfaz o que foi
aplicado de propósito, recuperação desfaz o que aconteceu sem querer. O precedente medido é
o par snapshot/restore do QualiEdu, pré-condição de deploy naquele projeto justamente porque
a cópia só vale depois de restaurada.*

### Por que a ausência de verificação aqui é residual, e não bloqueante

As três obrigações de camadas da seção 8 carregam `_verificacao_obrigatoria`: ficar sem
verificação declarada é `SEV-046`, bloqueante. **Estas quatro não.** A distinção não é de
importância, é de o que o canon afirma.

A seção 8 não diz que o contrato de camadas *deve* ser verificado: diz que **é** verificado
mecanicamente, em oposição explícita a confiar na revisão. Ausência de verificação ali
contradiz o próprio canon. Aqui o canon está enunciando a exigência pela primeira vez, e
marcá-la obrigatória seria estender a afirmação além do que ela diz — o mesmo raciocínio
registrado no verbete da `SEV-019`.

Na prática: obrigação de recuperação sem verificação declarada é `SEV-034`, pendência que
exige **responsável nomeado** para permitir `CONDICIONADO`. Verificação declarada e
reprovando é `SEV-035`, bloqueante. A cadeia até o portão é a mesma de qualquer obrigação do
produto, colhida por `tca produto`.

### O que esta seção não cobre

Não há obrigação de **RPO** — ponto objetivo de recuperação, o quanto de dado se aceita
perder. Ele não entra por omissão nem por esquecimento: RPO é consequência da periodicidade
declarada na primeira obrigação, e acrescentá-lo como obrigação separada criaria dois números
que podem divergir sem que nada acuse. Fica registrado aqui para que a ausência seja leitura,
não descuido.

Não há obrigação de recuperação **geograficamente separada**. Essa é decisão de arquitetura
com custo real, e a TCA não dimensiona custo de infraestrutura de projeto nenhum — o lugar
dela é o ADR, respondendo a estas quatro.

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

**Durante versões, esse parágrafo era falso.** As quatro regras acima existiam, a afirmação
de verificação mecânica existia, e **nenhuma obrigação no catálogo carregava qualquer uma
delas**. Nenhum projeto derivava a regra, nenhum declarava verificação, e a `SEV-034` —
obrigação sem verificação — nunca disparava, porque não havia obrigação. As `SEV-015`,
`SEV-016` e `SEV-017` eram bloqueantes sobre uma regra que a maquinaria não carregava. Pior:
o `tca.project.json` deste repositório declarava verificação para
`camadas.contrato_verificado_no_build`, nome que nunca existiu no catálogo — e como
`tca produto` consulta o mapa de verificações *a partir* das obrigações derivadas, a chave
nunca foi lida. Foi ela que deu a impressão de cobertura. É a `SEV-047`.

As três obrigações que passam a carregar a regra:

- **Contrato declarado** — `camadas.contrato_declarado`. As quatro regras acima vivem na
  configuração de uma ferramenta de contrato de import, em formato que a ferramenta lê. Não
  em comentário, não em convenção de pasta, não na revisão: as três se perdem na quinta
  Micro Spec.
- **Contrato imposto no repositório** — `camadas.contrato_imposto_no_repositorio`. O ponto
  de aplicação vive no repositório, onde não depende de quem clonou. É o mesmo argumento da
  `SEV-045`, e o mesmo precedente: a guarda de evidência existia como hook local, dependia
  de `core.hooksPath` por máquina, e naquela máquina não estava.
- **Teste de infraestrutura isolado** — `camadas.teste_de_infraestrutura_isolado`. Teste que
  toca banco, rede ou disco vive na camada de integração. O precedente é medido: no
  `thronus-os`, sete arquivos tocavam banco fora de `integration`, e é de lá que vem a
  `SEV-017`.

**Ausência de verificação aqui é bloqueante, não residual.** Para o caso geral, obrigação sem
verificação declarada é pendência com dono — a `SEV-034`. Aqui não, porque o canon não diz
que isto *deve* ser verificado: diz que **é** verificado mecanicamente, e diz que confiar na
revisão é o que produz deriva. Obrigação cujo canon afirma verificação mecânica e fica sem
verificação declarada é `SEV-046`. A marcação `_verificacao_obrigatoria` vive na política, não
no projeto: projeto que escolhesse o nível rebaixaria bloqueante por conveniência.

**Perfil `nano` não recebe estas três.** Script de uma pasta não tem camada para isolar, e
exigir configuração de contrato de import ali é o custo que produz exceção declarada em quase
todo projeto — o mesmo defeito do limiar único de desempenho. A política `layer_contract` não
é listada em `profiles/nano.json`.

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

## 13-bis. Identidade do canon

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
