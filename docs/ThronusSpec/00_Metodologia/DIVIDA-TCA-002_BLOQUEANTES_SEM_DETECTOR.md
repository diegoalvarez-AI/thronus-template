# DÍVIDA-TCA-002 — Bloqueantes sem detector

**Registrada em:** canon `2.20.0`
**Descoberta por:** a varredura escrita para a SEV-018, no eixo A da `DECISAO-TCA-002`
**Estado:** parcialmente paga — as três de julgamento foram resolvidas no canon `2.20.1`; as sete mecânicas seguem abertas, com catraca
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

## Quem desbloqueia

As sete mecânicas: trabalho de verificação, sem decisão pendente. As três de julgamento:
a decisão da seção anterior, do responsável do método.
