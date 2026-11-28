# DÍVIDA-TCA-002 — Bloqueantes sem detector

**Registrada em:** canon `2.20.0`
**Descoberta por:** a varredura escrita para a SEV-018, no eixo A da `DECISAO-TCA-002`
**Estado:** **paga** no canon `2.23.2`. Nenhum bloqueante do registro fica sem detector, e a catraca está em zero — deixou de tolerar exceção herdada e passou a exigir
**Não é pré-condição de:** nada do eixo A

## O achado

A SEV-018 era bloqueante com `detectado_por: null`, e o eixo A lhe deu detector. Ao
generalizar a verificação — *nenhum bloqueante fica sem detector* — a trava reprovou com
dez identificadores, não um.

**Dez de trinta e quatro bloqueantes não têm detector.** Medido, não estimado.

A SEV-018 não era exceção: era o décimo primeiro caso, e o único que alguém tinha olhado.

## A lista, separada pelo que a resolve

O que importa aqui não é o tamanho da lista. É que ela tem **duas naturezas**, e tratá-las
igual produziria dez detectores, sete dos quais fáceis e três impossíveis.

### Mecanicamente detectáveis — sete

| | violação | o que detecta |
|---|---|---|
| `SEV-001` | Portão declarado sem registro de execução | `tca gate` e `tca selfcheck` já leem o registro; falta colher a ausência como achado |
| `SEV-002` | Conteúdo metodológico sem âncora em fonte canônica | `tca canon` e `tca trace` já percorrem âncora e marcador |
| `SEV-015` | Serviço de aplicação importa camada de infraestrutura | contrato de camadas, verificável por ferramenta de import |
| `SEV-016` | Camada de domínio importa framework | idem |
| `SEV-017` | Teste que depende de infraestrutura fora da camada de integração | idem |
| `SEV-019` | Operação destrutiva controlada por configuração em vez de marcador | análise estática do caminho destrutivo |
| `SEV-029` | Correção sem teste que reproduza o defeito | a classe do commit já é invariante; falta ligar à exigência |

As três de isolamento de camadas são o caso mais incômodo, porque o próprio canon já
afirma, na seção 8 do `ARQUITETURA.md`: *"Isto é verificado mecanicamente, não revisado: o
contrato de camadas é declarado e o build quebra quando violado"* — e cita
`import-linter`, `dependency-cruiser`, `ArchUnit`, `NetArchTest`, `depguard` e `Deptrac`.
O canon declara que a verificação é mecânica e o registro de severidade diz que não há
detector. Uma das duas afirmações está errada, e é a do registro.

### Dependem de julgamento humano — três

| | violação | por que não tem detector |
|---|---|---|
| `SEV-021` | Cenário BDD sem estratégia técnica correspondente no plano | "corresponder" é leitura de intenção, não comparação de texto |
| `SEV-022` | Reescrita de contrato estável em vez de extensão | distinguir reescrita de extensão exige saber o que o contrato promete |
| `SEV-031` | Realidade de negócio contradiz o requisito declarado | nenhuma varredura conhece a realidade de negócio |

## Pago em 2.23.0 — quatro das sete mecânicas

### `SEV-015`, `SEV-016`, `SEV-017` — e as duas afirmações estavam erradas

Esta dívida disse, sobre o isolamento de camadas: *"Uma das duas afirmações está errada, e é
a do registro."* **As duas estavam.**

Não havia obrigação nenhuma de isolamento de camadas no catálogo. A seção 8 do
`ARQUITETURA.md` listava as quatro regras e afirmava que são verificadas mecanicamente, e
nada na maquinaria carregava qualquer uma delas: nenhum projeto derivava a regra, nenhum
declarava verificação, e a `SEV-034` nunca disparava porque não havia obrigação para ficar
sem verificação. As três severidades eram bloqueantes sobre uma regra que não existia como
obrigação.

E havia pior. O `tca.project.json` **deste repositório** declarava verificação para
`camadas.contrato_verificado_no_build`, nome que nunca existiu no catálogo. Como
`cmd_produto` consulta o mapa de verificações *a partir* das obrigações derivadas, a chave
nunca foi lida uma única vez. Foi ela que deu a impressão de que o contrato de camadas
estava coberto — uma declaração inerte sustentando a crença de cobertura.

O que entrou:

| | |
|---|---|
| política `layer_contract` | `camadas.contrato_declarado`, `camadas.contrato_imposto_no_repositorio`, `camadas.teste_de_infraestrutura_isolado`, todas em `DEVELOPMENT_READY` |
| exceção de `nano` | script de uma pasta não tem camada para isolar, e exigir configuração de contrato de import ali é o custo que produz exceção declarada em quase todo projeto. Declarada por escrito na política |
| `SEV-046` | ausência de verificação **onde o canon afirma que ela existe** é bloqueante, não residual. A marcação `_verificacao_obrigatoria` vive na política, nunca no projeto: projeto que escolhesse o nível rebaixaria bloqueante por conveniência |
| `SEV-047` | verificação declarada para obrigação que o projeto não deriva. Espelho da `SEV-039`, que pega o caso inverso |
| seção 8 reescrita | nomeia as três obrigações e registra que o parágrafo de verificação mecânica era falso |

**A TCA não passou a analisar import.** Ela não sabe e não deve: parser de Python seria
cobertura falsa num projeto Go. O que ela garante é a cadeia inteira até o portão — a
obrigação deriva, o projeto tem de declarar a verificação, a ausência bloqueia por `SEV-046`
e a reprovação bloqueia por `SEV-035`. O detector específico é a ferramenta do projeto, que
a seção 8 já nomeava: `import-linter`, `dependency-cruiser`, `ArchUnit`, `NetArchTest`,
`depguard`, `Deptrac`.

### `SEV-019` — só faltava conferir

A obrigação `reversibilidade.marcador_execucao_unica` já existia no catálogo, em
`relational_database`, desde antes desta dívida. A cadeia até o portão já funcionava. O campo
`detectado_por` estava nulo porque ninguém havia olhado — não porque faltasse mecanismo.

Diferente das três de camadas, esta **não** entra em `_verificacao_obrigatoria`: a prosa da
seção 7 descreve a regra e não afirma que ela é verificada mecanicamente. Marcá-la estenderia
a afirmação do canon além do que ele diz, e isso está registrado no próprio verbete.

### O que resta — três

`SEV-001` portão declarado sem registro de execução · `SEV-002` conteúdo metodológico sem
âncora em fonte canônica · `SEV-029` correção sem teste que reproduza o defeito.

As três são detectores da própria TCA, sem dependência de stack. O padrão é o mesmo que a
`DECISAO-TCA-002 §4-ter` enumera: **a regra existia e ninguém a tinha aplicado a si mesma.**

---

## Pago em 2.23.1 — `SEV-001` e `SEV-029`

Os dois tinham material pronto e nunca confrontado.

### `SEV-029` — o campo `exige` que ninguém lia

O registro declara `_classes.fix.exige: ["SEV-029"]` desde que a classe da mudança foi
criada, e `cmd_gate` **só consultava `dispensa`**. A exigência de que toda correção traga
teste existia como texto no canon e nada a cobrava — era por isso que a severidade figurava
entre os bloqueantes sem detector.

`tca gate --classe fix` passa a ler `exige` e a cruzar os arquivos tocados com a convenção
declarada de arquivo de teste. Três decisões merecem registro:

- **A convenção é declarada, não adivinhada.** Heurística ampla — *qualquer caminho com
  `test` dentro* — aprovaria `src/latest/contexto.py` como teste, e verificação que aprova
  por omissão é a `SEV-040`. Lista curta se lê, se audita e se estende.
- **Arquivo novo ainda não rastreado conta.** O caso comum de uma correção é escrever o
  teste que reproduz o defeito — arquivo que não existia — e `git diff HEAD` não o lista. A
  primeira versão do detector reprovava exatamente o fluxo que a regra existe para premiar,
  e foi o **controle positivo** que pegou, não a revisão.
- **Sem diff legível o resultado é indeterminado**, nunca aprovação. A diferença entre *não
  encontrei* e *não procurei* é a que a `SEV-040` cobra.

Um segundo defeito apareceu na mesma MicroSpec, e vale pelo que ensina sobre onde o portão
pode mentir: a primeira versão imprimia `BLOQUEIA SEV-029` e o portão fechava **ATENDIDO**.
O achado era acrescentado a `achados`, que já havia sido classificado por nível linhas
acima. A saída dizia bloqueio e o estado dizia aprovado — e nenhum teste do detector pegaria
isso, porque o detector estava certo. Pegou-se com trava sobre o **estado do portão**, que
agora existe.

### `SEV-001` — e três vocabulários de "portão"

O registro de execução grava toda invocação de `tca gate` com o nome do portão.
`gates_exigidos` declara quais o perfil exige. As duas listas nunca tinham sido cruzadas.

O que torna isto detectável sem adivinhar fase é a **ordem**: quando o projeto registra ter
fechado um portão, todos os anteriores que o perfil exige já eram devidos. Projeto que ainda
não fechou portão nenhum não produz achado, e isso é a propriedade central — cobrar ali seria
o alarme falso que transforma portão em incômodo de rotina, pelo mesmo motivo que limiar
único de desempenho produz exceção declarada em quase todo projeto.

E apareceu o que explica a demora de versões: **"portão" significa três coisas no canon.**
Gate de ciclo de vida (`ARCHITECTURE_READY`), portão de processo (`PLAN`, `COMMIT`, em
`tca.signatarios.json`) e nome livre de `--portao` (`governance`, `ms000`). Não se confronta
declaração com registro quando os nomes vivem em dicionários distintos. O detector trabalha
dentro do ciclo de vida e o escopo está declarado no verbete: a lista de signatários é
**autorização**, não afirmação de que o portão é devido.

### E uma prosa envelhecida, da mesma família

A seção *Auto-verificação do pipeline* descrevia **três** checagens onde o código já fazia
**seis** — as duas da fronteira do harness entraram no `2.21.1` e a prosa não acompanhou. É a
mesma classe de defeito da `§11` do `ARQUITETURA.md`, e a correção não pode ser *"reescrevi o
texto"*, porque texto reescrito envelhece na próxima. A trava varre `cmd_selfcheck`, colhe as
severidades que ele emite e cobra que a seção nomeie cada uma.

### O que esta MicroSpec encontrou sem procurar

Ao preencher `detectado_por` dos dois, ficou a pergunta: **e os campos que já estavam
preenchidos?** Dez severidades nomeiam comando da TCA cujo achado nunca chega ao portão no
vocabulário do registro, sete delas bloqueantes — e nove nomeiam comando que `tca gate --de`
nem executa.

A catraca desta dívida media **presença de campo**, não **existência de detector**. Catraca
que mede a forma e não a coisa aprova por omissão. Está medido e travado em
`DIVIDA-TCA-004`, e não se paga aqui porque pagar significa mudar o que o portão reprova,
que é decisão de supervisão e do responsável.

Esta entra na lista enumerada da `DECISAO-TCA-002 §4-ter`, que é onde a contagem vive.
Mantê-la aqui também significaria dois números para a mesma coisa, e número escrito à mão em
dois lugares divergem na terceira edição — é a regra da seção 10 da metodologia aplicada a
contagem de achado.

---

## Pago em 2.23.2 — `SEV-002`, e a dívida fecha

*Conteúdo metodológico sem âncora em fonte canônica.* A medição foi a mais dura da campanha:
**28 de 34 entradas do catálogo não declaravam proveniência nenhuma.** Capability e política
são o que produz obrigação para o projeto, e o `[ESTADO_ARCHITECTURE]` exige que o ADR
responda a cada obrigação aplicável — contra uma regra que não dizia de onde veio.

As 28 foram escritas, uma a uma, ancoradas em seção do canon que existe. Onde há norma
externa já estabelecida neste repositório ela aparece; onde não há, a âncora é a seção do
`ARQUITETURA.md` que enuncia a regra, ou o precedente medido que a gerou. **Nenhuma fonte foi
inventada para preencher campo** — que era o risco óbvio de uma tarefa com 28 lacunas e
pressa.

O detector faz **duas** conferências, e a segunda é a que dá dente à primeira:

1. a entrada declara `_fonte` não vazia;
2. toda âncora **interna** que ela cita resolve numa seção que existe.

Sem a segunda, `_fonte` seria campo de texto livre — e campo de texto livre se preenche com
qualquer coisa. Foi exatamente o defeito medido em `detectado_por` e registrado na
`DIVIDA-TCA-004`: a catraca anterior conferia presença de campo, não existência de detector.
Repetir isso em `_fonte` seria pagar uma dívida criando a mesma.

**Norma externa fica declaradamente fora do alcance.** Validar nome de norma por varredura
daria a impressão de conferir o que não se confere; a conferência dela é leitura humana. O
que a varredura garante é que a âncora interna não aponta para o vazio.

E resolver âncora encontrou defeito no primeiro exercício: o `ARQUITETURA.md` tinha **duas
seções numeradas 13**. Âncora por número resolve para a primeira e cita a outra sem que
ninguém perceba. A segunda passou a ser `13-bis`, e há trava contra numeração repetida em
documento canônico — porque o número é identificador, não enfeite.

Um segundo achado menor, da mesma natureza: a primeira versão da resolução aceitava só
`secao` sem acento. Âncora escrita `seção` seria **ignorada em silêncio**, e âncora ignorada
passa como se não existisse. As quatro grafias são aceitas, com controle negativo.

### O estado final da dívida

| | |
|---|---|
| bloqueantes sem detector | **0** — eram 10 em `2.20.0` |
| `deteccao: automatica_pendente` | **0** — eram 7 |
| catraca | base vazia: qualquer bloqueante sem detector reprova |

---

## Resolvido em 2.20.1 — as três de julgamento

A pergunta da seção seguinte foi decidida pela primeira opção: **bloqueante de
julgamento exige signatário nomeado.**

O que entrou no canon:

- `METODOLOGIA.md` ganha a quarta propriedade da não compensação e a seção
  *Bloqueante de julgamento*, com a simetria explícita: residual exige
  responsável, julgamento exige signatário. O que muda é o que se atesta — o
  responsável assume uma pendência que existe, o signatário atesta que avaliou
  e não encontrou.
- O registro classifica **todo** bloqueante por `deteccao`: `automatica` (24),
  `automatica_pendente` (7 — o que resta desta dívida) e `julgamento` (3).
- `SEV-021`, `SEV-022` e `SEV-031` ganham `exige_signatario`.
- `tca gate` cobra assinatura ao **fechar portão nomeado**, emitindo a
  `SEV-032`, que já existia. Nenhuma severidade nova foi criada.

**O escopo foi corrigido durante a execução.** A primeira versão cobrava
assinatura em toda invocação, inclusive numa checagem de rotina. Portão que
atrapalha o uso comum é o portão que ninguém respeita — o próprio canon diz
isso sobre limiar único. A exigência vale no fechamento, que é o momento em que
a autorização importa; `tca gate` sem `--portao` continua sendo avaliação.

**Consequência no CI, que precisa de mão humana.** O workflow fecha o portão
nomeado — `tca gate --portao governance` — e CI não é pessoa. Automação
assinando devolveria o buraco que esta regra fechou. O passo precisa virar
avaliação, sem `--portao`, e o fechamento acontece fora, com signatário
conferido contra `tca.signatarios.json`. A alteração não foi aplicada aqui:
afrouxar passo de CI é mudança de supervisão, e é do responsável.

---

## A pergunta de método que isto abre

O registro de severidade tem uma regra para pendência residual: ela permite `CONDICIONADO`
**apenas com responsável nomeado**. Não tem a regra equivalente para o bloqueante que
depende de julgamento.

Hoje esses três são bloqueantes que nenhuma execução colhe — ou seja, na prática eles não
bloqueiam nada. Duas saídas possíveis, e nenhuma delas é escrever detector:

1. **Bloqueante de julgamento exige signatário nomeado**, como a pendência residual exige
   responsável. O portão não fecha sem alguém assinando que olhou.
2. **Reclassificar** o que não é detectável e não tem signatário. Bloqueante que não
   bloqueia é pior que residual honesto, porque dá a impressão de cobertura.

A primeira é mais fiel ao método — o registro já separa autorização de execução, e
`tca.signatarios.json` já existe. **Foi a escolhida**, em 28/11/2026. Ver a seção
anterior.

## Por que não foi resolvido aqui

Escrever sete detectores num passe cujo escopo é runtime de agente seria o acréscimo sem
decisão que a `DECISAO-TCA-001` existe para impedir. A dívida é registrada e travada, não
paga de carona.

## A catraca

`tca/tests/test_agente.py::DetectorDaSev018::test_nenhum_bloqueante_novo_nasce_sem_detector`
congela a lista como linha de base. Ela **pode encolher sem atrito** e **não pode crescer**:
bloqueante nova sem detector reprova. E a SEV-018 não pode voltar para a lista de onde saiu.

**A base é apertada a cada pagamento**, e isso não é zelo: deixá-la larga depois de pagar é
parar de medir. Bloqueante que *perdesse* o detector voltaria para dentro de uma base folgada
e passaria calado — exatamente o estado em que esta dívida foi encontrada.

| canon | base |
|---|---|
| `2.20.0` | 10 — `SEV-001` `002` `015` `016` `017` `019` `021` `022` `029` `031` |
| `2.20.1` | 7 — as três de julgamento ganham signatário |
| `2.23.0` | 3 — as três de camadas e a `SEV-019` ganham cadeia até o portão |
| `2.23.1` | 1 — `SEV-001` no selfcheck, `SEV-029` no `exige` que ninguém lia |
| `2.23.2` | 0 — `SEV-002` pela procedência do catálogo. **Paga.** |

## Quem desbloqueia

Ninguém. A dívida está paga: as três de julgamento em `2.20.1`, as sete mecânicas em
`2.23.0`, `2.23.1` e `2.23.2`.

O que **continua** aberto é a `DIVIDA-TCA-004`, que não é esta dívida e nasceu dela: dez
severidades declaram detector cujo achado não chega ao portão. Essa depende de decisão do
responsável, porque pagar significa mudar o que o portão reprova.

**Uma ressalva honesta sobre o que "sem decisão pendente" significou na prática.** Esta dívida
classificou as sete como trabalho de verificação. Quatro delas não eram: pagar as três de
camadas exigiu **criar obrigação que não existia**, o que é acréscimo ao catálogo, não escrita
de detector. A dívida não podia prever isso porque não sabia que a obrigação faltava — era
justamente o que estava escondido. Fica registrado para a próxima leitura: dívida de detector
pode revelar que o que falta é a regra, não a verificação dela.
