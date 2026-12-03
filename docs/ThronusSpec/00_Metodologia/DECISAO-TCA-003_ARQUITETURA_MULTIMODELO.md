# DECISAO-TCA-003 — Arquitetura multimodelo

> **Estado:** **NÃO ADOTADA.** Recusada em 03/12/2026 por quem supervisiona, com
> motivo registrado: a proposta apresenta complexidade — oito obrigações, seção
> canônica, detectores e travas — sem evidência medida de benefício. O documento
> fica como registro da medição, não como pendência de implementação.
> **O que permanece válido aqui:** a medição do catálogo (seção 2) e a definição
> de idempotência tecnológica em três propriedades (seção 3). Elas são achado, e
> achado não caduca por a proposta ter sido recusada.
> **O que não se faz:** nenhuma das oito obrigações da seção 4 entra no canon, e
> nenhuma volta sob outro nome sem evidência de ganho. Recusa por falta de
> evidência é decisão de método — a mesma regra que proíbe premissa não
> verificada virar conclusão vale contra a própria metodologia.
> **Mede:** o que o canon já cobre do modelo e o que não cobre.
> **Decidiu:** não tornar a substituibilidade de modelo obrigação derivada.

---

## 1. A pergunta de valor, e a resposta honesta

Os modelos competem por mais capacidade e menor custo, e os dois melhoram rápido.
A conclusão apressada é que metodologia perde valor — o modelo passa a fazer o
que ela cobra. Vale separar o que a melhora do modelo substitui do que ela não
substitui, porque as duas coisas não são do mesmo tipo.

**O que ela substitui:** gerar código, redigir especificação, escrever teste,
lembrar assinatura de API. Isso fica mais barato e melhor depressa. A TCA nunca
competiu ali — ela não gera nada.

**O que ela não substitui**, e aqui está o ponto:

- **Decidir o que é verdade sobre o produto.** Modelo melhor produz mais saída
  **plausível** por hora, e plausibilidade é exatamente o que a verificação
  existe para derrotar. A evidência está nesta própria metodologia: a
  `DECISAO-TCA-002 §4-ter` enumera treze defeitos em que **a regra existia e
  ninguém a tinha aplicado a si mesma**, doze deles no cruzamento entre
  artefatos. Nenhum foi falha de capacidade. Modelo melhor não conserta um
  cruzamento que ninguém olha — ele produz mais cruzamentos por hora.
- **Procedência.** A seção 10 existe porque, na revisão, cifra digitada e cifra
  apurada são as duas texto. Essa propriedade não depende da qualidade do
  modelo. Modelo melhor digita um número errado mais convincente.
- **Não compensação no portão.** Modelo melhor é melhor em argumentar que o
  bloqueante é aceitável. O valor do portão **sobe** com a persuasividade do
  que ele barra.

### A assimetria de custo

O custo mecânico da TCA é fixo e quase zero: `custo_fixo_mecanico_segundos`
mede **0,3s** por Micro Spec neste pacote (`verify` + `diff`). O custo do
modelo cai. O volume de saída por hora sobe. Então o custo de governança por
unidade de saída cai **duas vezes** — uma por ser fixo sobre mais saída, outra
pela queda de preço do modelo.

**E aqui há uma lacuna que vale declarar antes de usar o argumento:**
`token_por_ms` segue não instrumentado — *nenhuma das Micro Specs fechadas
declarou consumo*. O número de que a tese de valor mais precisa é justamente o
que não está sendo coletado. Argumento de custo sem o custo medido é a premissa
não verificada que o método proíbe virar conclusão.

---

## 2. O risco que a velocidade cria, e que é o problema do cliente

A exposição do cliente não é *"o modelo é ruim"*. É *"o modelo sobre o qual eu
construí foi depreciado, foi reprecificado, ou mudou de comportamento"*. O
ciclo de troca de modelo passou a ser **mais curto que o ciclo do projeto**.

Isso é gestão de mudança, e é o tipo de passivo que a TCA já administra com
rigor para outras dependências: dependência fixada, `circuit breaker`, teste de
falha de dependência, reversibilidade, inventário com procedência.

**O achado é a distribuição desse rigor.** Medido no catálogo (94 obrigações):

| dependência | velocidade de mudança | obrigações |
|---|---|---|
| biblioteca de build | meses | 6 (`build_chain`) |
| banco relacional | anos | 7 (`relational_database`) |
| agente que age | meses | 9 (`agent_runtime`) |
| **modelo de linguagem** | **semanas** | **4** (`ai_gateway`) |

E as quatro são sobre **preço e disponibilidade**, não sobre substituição:

| obrigação existente | o que garante |
|---|---|
| `prompt_versionado_com_ancora` | o prompt não se perde |
| `registro_de_custo` | o orçamento é verificável |
| `orcamento_de_chamadas` | o teto corta |
| `fallback_sem_modelo` | o produto degrada **sem** modelo |

**O par está pela metade.** Existe o caminho para *nenhum* modelo; não existe o
caminho para *outro* modelo. É a mesma assinatura de defeito que a
`DECISAO-TCA-002` catalogou — cifra em trânsito sem cifra em repouso, controle
de entrada sem controle de saída — e é a instância comercialmente mais cara
dela, porque incide sobre a dependência que muda mais rápido.

---

## 3. Idempotência tecnológica: a definição, e a armadilha

O termo precisa de precisão antes de virar obrigação, porque a leitura óbvia
é inexequível.

**O que ela NÃO pode significar:** mesma saída. Modelo é não determinístico
**contra si mesmo**; exigir saída idêntica produziria exceção declarada em
todo projeto, que é o começo do portão que ninguém respeita — o mesmo defeito
do limiar único de desempenho.

**O que ela significa**, em três propriedades separáveis, cada uma verificável
por meio diferente:

| propriedade | enunciado | como se verifica |
|---|---|---|
| **idempotência de estado** | reexecutar a fase com **outro** modelo não duplica nem corrompe estado | a regra da seção 4, por chave (`ms_id`, `adr_id`) — mecânica |
| **equivalência de contrato** | a saída satisfaz o **mesmo esquema declarado** | validação de esquema — mecânica |
| **equivalência de comportamento** | o **corpus declarado** passa, com controle negativo | medição, nunca afirmação |

Conflatar as três é o erro. A primeira é de engenharia de estado; a segunda é
de contrato; a terceira é empírica e **custa execução**. Só a terceira autoriza
dizer *"a troca é segura"*, e ela não se declara: se mede.

---

## 4. A definição proposta — oito obrigações

Na gramática do catálogo, família `modelo_de_linguagem.*`, descritas em seção
nova do `ARQUITETURA.md` (3-ter). Derivam de capability, não de política
`sempre`: projeto que não chama modelo não as recebe — a mesma construção que
impede dar teto de token a site estático.

| # | obrigação | gate | o que exige | detector |
|---|---|---|---|---|
| 1 | `contrato_de_saida_declarado` | DEVELOPMENT_READY | toda chamada tem contrato de saída conferível por máquina | projeto declara a verificação |
| 2 | `capacidade_declarada_nao_modelo` | DEVELOPMENT_READY | o componente declara a **capacidade** de que precisa (saída estruturada, contexto longo, chamada de ferramenta, visão, orçamento de raciocínio) — nunca o nome do modelo | varredura do artefato de prompt contra os ids declarados em `modelos` |
| 3 | `modelo_fixado` | DEVELOPMENT_READY | modelo declarado por id e versão; alias e "mais recente" recusados | mecânico, sobre a declaração |
| 4 | `procedencia_da_saida` | DEVELOPMENT_READY | toda saída persistida registra **qual modelo** a produziu | projeto declara a verificação |
| 5 | `orcamento_por_modelo` | PRE_DEPLOY_READY | o teto é declarado **por modelo**, de modo que reprecificação seja mudança declarada | mecânico, sobre a declaração |
| 6 | `corpus_de_equivalencia` | PRE_DEPLOY_READY | corpus declarado com resultado esperado, rodado contra cada modelo declarado, **com controle negativo** | projeto declara; a TCA confere a existência e o controle negativo |
| 7 | `troca_reversivel` | PRE_DEPLOY_READY | a troca é configuração, não código, e o caminho de volta é exercitado | projeto declara a verificação |
| 8 | `fallback_entre_modelos` | PRE_DEPLOY_READY | caminho declarado para modelo substituto | **depende de 1 e 6** |

**A ordem não é estética — é cadeia.** A 2 não é verificável sem a 3 (sem id
declarado não há o que procurar no prompt). A 6 não é possível sem a 1 (saída
em prosa livre torna a troca inverificável). A 8 **não deve existir** sem 1 e
6: desvio automático para outro modelo sem contrato e sem corpus muda o
comportamento em silêncio, que é pior que falhar. O `tca produto` já sabe
expressar cadeia de obrigação.

A 2 é a aplicação direta da seção 0 ao modelo: *"nenhum artefato cita
ferramenta de harness pelo nome — cite a capacidade"*. O prompt que diz
*"você é o modelo X"* ou que depende de um jeitinho de um tokenizador é o
mesmo defeito de portabilidade, num eixo que ninguém tinha declarado.

---

## 5. O artefato de gestão de mudança

O que o cliente precisa é **uma resposta só** para *"podemos ir para o modelo
X?"*: o resultado do corpus, o delta de custo e o caminho de volta. Isso é
comando, não reunião:

```
tca modelo              # modelos declarados, e qual capacidade cada componente exige
tca modelo --delta <id> # o que a troca mudaria: corpus, custo, reversão
```

Análogo a `tca arch --delta`, que já existe. É o que converte troca de modelo
de **evento de reescrita** em **mudança de configuração com evidência**.

---

## 6. O que fica para supervisão

Três decisões que não são minhas:

1. **Quais perfis recebem a família.** `agentes` é evidente. `standard` e
   `enterprise` que embutem modelo também? A regra vale só onde o perfil
   declara o campo novo — **não retroativa por construção**, como `portao_por_ms`
   e a MS-000.
2. **`corpus_de_equivalencia` é bloqueante ou residual?** Bloqueante impede
   entrega sem corpus; residual aceita pendência com responsável nomeado.
   Bloqueante é o que torna a troca medida em vez de afirmada — e é também o
   que mais atrasa a primeira entrega.
3. **A 8 entra?** Fallback entre modelos é o par que falta, e é também o
   caminho mais fácil de transformar em troca silenciosa. Pode ficar como
   opção declarada em vez de obrigação.

**Tamanho honesto:** oito obrigações, uma seção canônica, detectores, perfis e
travas com controle negativo. Não é uma Micro Spec — é um eixo, da ordem do que
foi a `DECISAO-TCA-002`.
