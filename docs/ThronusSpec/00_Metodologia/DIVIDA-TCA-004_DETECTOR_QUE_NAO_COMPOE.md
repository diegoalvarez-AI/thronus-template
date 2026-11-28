# DÍVIDA-TCA-004 — Detector declarado cujo achado não chega ao portão

**Registrada em:** canon `2.23.1`
**Descoberta por:** a pergunta óbvia ao preencher `detectado_por` da SEV-001 e da SEV-029 — *e os campos que já estavam preenchidos?*
**Estado:** **paga** no canon `2.23.3`. Nenhuma severidade declara detector cujo achado não chegue ao portão, e a catraca está em base vazia
**Não é pré-condição de:** nada da `DIVIDA-TCA-002`, que fecha com a SEV-002

## O achado

A catraca da `DIVIDA-TCA-002` confere que `detectado_por` **está preenchido**. Não confere
que o detector existe.

**Dez severidades nomeiam um comando da TCA cujo achado nunca chega ao portão no
vocabulário do registro. Sete são bloqueantes.** Medido, não estimado.

E o canon já condenava isso por escrito, na seção de severidade da `METODOLOGIA.md`:

> Verificação que devolve só código de saída não compõe: o portão precisa saber *o que*
> falhou para aplicar a regra.

É exatamente o estado dessas dez. O comando **detecta** — `tca manifest` reprova conteúdo
gerado desatualizado, `tca identidade` reprova canon sem atestado, `tca release` reprova
jornada não declarada. Cada um devolve código de saída diferente de zero e imprime a falha
no seu próprio vocabulário. Nenhum chama `_achado()`, que é a única via pela qual o portão
colhe: `tca gate --de` lê a lista `ACHADOS` em processo, e nada mais.

## A lista

| | nível | declara | o portão executa por `--de`? |
|---|---|---|---|
| `SEV-006` | bloqueante | `tca agents · tca manifest` | não |
| `SEV-013` | bloqueante | `tca verify · hook commit-msg` | sim, e `verify` não emite |
| `SEV-026` | informativo | `tca metrics` | não |
| `SEV-028` | residual | `tca metrics --medir-suite` | não |
| `SEV-030` | residual | `tca gate --classe feat` | é o próprio portão, e nada emite |
| `SEV-038` | bloqueante | `tca identidade` | não |
| `SEV-039` | bloqueante | `tca identidade` | não |
| `SEV-041` | bloqueante | `tca release` | não |
| `SEV-042` | bloqueante | `tca release` | não |
| `SEV-043` | bloqueante | `tca release` | não |

**Nove das dez nomeiam comando que `tca gate --de` não executa.** O conjunto colhível é
fixo e tem seis entradas — `diff`, `trace`, `selfcheck`, `doctor`, `verify`, `produto`.
`agents`, `manifest`, `metrics`, `identidade` e `release` não estão nele, então essas
severidades não têm como compor portão nenhum, qualquer que seja o código que escrevam.

## O que NÃO entra na lista, e por quê

Três classes de declaração são legítimas e a varredura as exclui por nome:

1. **Cadeia de obrigação.** `SEV-015`, `SEV-016`, `SEV-017`, `SEV-018` e `SEV-019` têm como
   detector a verificação do próprio projeto, colhida como `SEV-035` ou `SEV-046` por
   `tca produto`. A cadeia até o portão é completa; o id específico não chega, e isso é o
   desenho — a TCA não analisa import de stack nenhuma. **A exigência que ficou:** a cadeia
   se escreve por extenso. A declaração terse da `SEV-018` dizia só
   `tca produto --verificar`, que se lê como *"produto emite SEV-018"*, e foi o que fez esta
   varredura classificá-la junto das inertes. Corrigido no mesmo canon, com trava.
2. **Bloqueante de julgamento.** `SEV-021`, `SEV-022` e `SEV-031` declaram
   `tca gate --assinar`, e ali o campo registra o **mecanismo**, não um emissor: julgamento
   não produz achado, produz exigência de assinatura, que é a `SEV-032`. Decidido em
   `2.20.1`.
3. **Detector fora da TCA.** `SEV-024` no `governance.yml`, `SEV-037` no
   `higiene_de_evidencia.py`, `SEV-040` na verificação de mutação da suíte.

## Pago em 2.23.3

A decisão de supervisão foi tomada pelo responsável em 28/11/2026. As dez emitem, e os cinco
comandos que o portão não executava entraram no conjunto colhível.

### O que cada comando passou a dizer

| | emite | onde a condição é detectada |
|---|---|---|
| `tca manifest` · `tca agents` | `SEV-006` | conteúdo gerado ausente, desatualizado ou editado |
| `tca verify` | `SEV-006` `SEV-013` | e a precisão importou: ver abaixo |
| `tca identidade` | `SEV-038` `SEV-039` | falha de atestado; obrigação inalcançável |
| `tca release` | `SEV-041` `SEV-042` `SEV-043` | vácuo; lacuna de jornada; fronteira externa não declarada |
| `tca metrics` | `SEV-026` `SEV-028` | lacuna declarada; suíte acima do orçamento |
| `tca gate --classe feat` | `SEV-030` | `_classes.feat.exige`, que também nunca era lido |

### Dois achados do mesmo padrão, encontrados ao pagar

**A `SEV-039` era `AVISO` com saída zero.** O registro a declara **bloqueante** — *"obrigação
declarada no catálogo e inalcançável por qualquer arquitetura"* — e o `tca identidade` a
imprimia como aviso e devolvia zero. O comando dizia "atenção" onde o registro diz "não
fecha". Das duas afirmações vale a do registro, porque declarar a linha é decisão de método
tomada antes e por escrito. Hoje emite e reprova.

**A `SEV-028` citava um orçamento que nenhum artefato pedia.** *"Tempo da suíte acima do
orçamento declarado"* — e não havia, em lugar nenhum, campo onde declarar esse orçamento.
Sem teto escolhido não há estouro possível: o detector não tinha contra o que comparar. O
campo `orcamentos.suite_segundos` foi criado com este pagamento, em `tca.project.json`, e a
ausência de declaração entra como **lacuna**, não como violação — inventar um teto que
ninguém escolheu é o defeito do limiar único, que produz exceção declarada em quase todo
projeto.

### A chave `vacuo`

A `SEV-041` dispara no vácuo: release humano declarado e nenhuma transição a provar, onde a
conjunção sobre conjunto vazio aprovaria por vacuidade. Isso era legível apenas na prosa do
campo `porque` de `avaliar_release`, e prosa não compõe portão. A chave `vacuo` foi declarada
nos **três** caminhos de retorno, e há trava para isso: chave ausente num deles faria
`r.get("vacuo")` devolver `None`, e o detector passaria calado por ali.

Projeto **sem** release declarado não dispara — ausência de declaração não é prontidão
afirmada, e tratá-la como vácuo reprovaria todo projeto antes do release.

### Precisão antes de cobertura

A primeira versão deste pagamento mapeou **toda** falha do `tca verify` para a `SEV-013`. O
comando reprova por seis condições distintas, e duas não são aquela: `AGENTS.md` desatualizado
é conteúdo gerado (`SEV-006`) e Micro Spec fechada sem MS-000 é substrato ausente
(`SEV-036`, que já emitia certo).

**Atribuir a severidade errada é pior que não atribuir nenhuma**: o portão aplica a regra de
outra violação, e quem lê o achado procura o defeito no lugar errado. Cada condição emite a
sua, e a trava é generalizada — varre o `cmd_verify` exigindo que todo `falhas.append` tenha
um `_achado` acima. Foi essa trava que encontrou uma **sexta** condição que eu não tinha
visto: o `except` que reporta que a conferência de conteúdo gerado não pôde ser concluída.

### O limite que fica declarado

`tca release` reporta cinco tipos de lacuna — `COMPONENTE`, `JORNADA`, `ALCANCE`, `EXTERNA` e
o estado final — e só três têm severidade no registro. `COMPONENTE` e `ALCANCE` compõem
apenas pelo estado do release. Inventar severidade para eles neste pagamento seria acréscimo
sem decisão, e fica registrado no verbete da `SEV-043` em vez de virar silêncio.

E uma condição estrutural para entrar no conjunto colhível: **o comando roda sem argumento
obrigatório**, porque `--de` invoca cada um com os defaults do próprio parser. Detector que
depende de flag não compõe por `--de`, que é o caso do `--medir-suite` da `SEV-028`: medir a
suíte dentro do portão seria laço que ninguém pediu.

### A catraca, hoje

`DetectorDeclaradoQueNaoCompoe.test_a_lista_nao_cresce` com base **vazia**: qualquer
declaração inerte reprova, sem exceção herdada. E `test_todo_comando_declarado_e_colhivel_pelo_portao`
cobra a outra metade — detector cujo comando o `--de` não executa.

`gate` não entra no conjunto porque **é** o portão: detector que vive em `cmd_gate` chega ao
estado sem ser invocado, que é o caso da `SEV-029` e da `SEV-030`.

## Quem desbloqueava

Era decisão do responsável do método, sobre quanto o portão passa a reprovar. Tomada em
28/11/2026.
