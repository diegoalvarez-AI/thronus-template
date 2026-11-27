# DÍVIDA-TCA-002 — Bloqueantes sem detector

**Registrada em:** canon `2.20.0`
**Descoberta por:** a varredura escrita para a SEV-018, no eixo A da `DECISAO-TCA-002`
**Estado:** aberta, com catraca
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
`tca.signatarios.json` já existe. Fica como decisão, não como conclusão.

## Por que não foi resolvido aqui

Escrever sete detectores num passe cujo escopo é runtime de agente seria o acréscimo sem
decisão que a `DECISAO-TCA-001` existe para impedir. A dívida é registrada e travada, não
paga de carona.

## A catraca

`tca/tests/test_agente.py::DetectorDaSev018::test_nenhum_bloqueante_novo_nasce_sem_detector`
congela a lista como linha de base. Ela **pode encolher sem atrito** e **não pode crescer**:
bloqueante nova sem detector reprova. E a SEV-018 não pode voltar para a lista de onde saiu.

## Quem desbloqueia

As sete mecânicas: trabalho de verificação, sem decisão pendente. As três de julgamento:
a decisão da seção anterior, do responsável do método.
