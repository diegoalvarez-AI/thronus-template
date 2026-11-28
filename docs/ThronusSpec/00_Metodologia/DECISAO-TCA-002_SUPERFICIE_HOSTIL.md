# DECISAO-TCA-002 — Superfície hostil: abrir três eixos, com fonte

**Data:** 2026-11-27
**Status:** vigente — trabalho autorizado entregue em 28/11/2026 (ver seção 4-ter); critério de saída aberto por desenho
**Relação com a DECISAO-TCA-001:** altera o critério de saída e abre exceção
nominal ao congelamento. Não a revoga.
**Natureza:** registro de governança. Não altera canon, não move versão, não
acrescenta obrigação por si — autoriza que sejam acrescentadas.

---

## 1. A decisão

Três eixos saem do congelamento da `DECISAO-TCA-001` e entram como trabalho
autorizado:

| eixo | o que entra |
|---|---|
| **A · Runtime de agente** | capability nova, com fronteira de ação, identidade própria, credencial efêmera, sandbox com egresso declarado, trilha da ação e validação da saída do planejador |
| **B · Cadeia de construção** | procedência de artefato de build e inventário de IA — modelo, dado, prompt e agente |
| **C · Harness como superfície** | o Contrato de Harness passa a declarar e verificar o que o harness alcança, em vez de só exigir que ele alcance |

Mais quatro pares ausentes no vocabulário existente: cifra em repouso,
rotação e escopo de credencial, canal de saída declarado, e o detector que a
SEV-018 nunca teve.

**É acréscimo, e está sendo autorizado como acréscimo.** Não vou chamar isto
de correção para caber na brecha que a 001 deixou aberta para correções.

## 2. Por que a 001 não responde mais sozinha

A 001 foi escrita em 11/09/2026 contra um risco real: oito mudanças
estruturais num dia deslocaram o centro de gravidade da metodologia de
pipeline e portões para motor de derivação, sem decisão. O congelamento
estava certo e continua certo **para aquele risco**.

Ele não cobre este: a 001 pergunta se o motor deve ser o centro. Os três
eixos acima não são sobre o motor ser o centro — são sobre superfície de
vulnerabilidade que o canon não nomeia. Deixá-los congelados até a pergunta
do motor se resolver é pagar risco de segurança para financiar uma decisão de
arquitetura metodológica.

O que mudou desde 11/09, e que a 001 não podia saber:

1. O ambiente passou a ser atacado com assistência de IA, e o volume de
   código escrito por IA cresceu. A superfície de revisão mudou de tamanho.
2. Existe agora vocabulário público e citável para agente que usa ferramenta —
   o que em setembro ainda não daria obrigação verificável sem invenção.

## 3. O que a pesquisa estabeleceu — e o que sustenta cada eixo

Levantamento de 27/11/2026, cinco frentes, sete fontes lidas.

**Eixo A — sustentado.** O OWASP publica o *Top 10 for Agentic Applications
2026* (ASI01 a ASI10) e o *Top 10 for LLM Applications 2025*. Foram lidas por
inteiro as páginas de **LLM06 Excessive Agency**, **ASI02 Tool Misuse and
Exploitation** e **ASI03 Identity and Privilege Abuse**. Delas vêm, nomeados
pela fonte: ferramenta mínima e sem ferramenta aberta; aprovação humana com
pré-visualização para ação destrutiva; mediação completa — autorização no
destino, não no modelo; sandbox com allowlist de egresso; camada de política
que trata a saída do planejador como não confiável; teto de uso por
ferramenta; credencial efêmera vinculada à sessão; nome de ferramenta
qualificado com versão fixa, falhando fechado em ambiguidade; log imutável de
invocação com parâmetros e detecção de desvio; identidade não-humana por
agente, com escopo de tarefa e prazo.

A especificação do **MCP** (2025-06-18) acrescenta controles normativos
`MUST`: validação de audiência do token, proibição de repasse de token,
parâmetro `resource` (RFC 8707), validação de esquema de URL com recusa de
`javascript:`, `data:`, `file:`, proibição de abrir URL por shell, ID de
sessão não determinístico, PKCE, e consentimento explícito antes de executar
servidor local configurado por um clique.

**Eixo B — sustentado em parte.** O **SLSA** define a trilha de build em
níveis: L1 proveniência existe e identifica a saída por digest; L2
proveniência assinada por plataforma hospedada; L3 plataforma endurecida com
build isolado e chave inacessível aos passos do usuário. O **perfil de IA do
SPDX** define o inventário de IA cobrindo modelo, dado de treino, dado de
produção, **prompt** e **agente** — e, para o agente, as ferramentas e APIs
que ele pode chamar e os prompts que o governam.

**Eixo C — não precisa de fonte externa.** É contrato próprio da TCA. Hoje
`CAP-FS` ("ler e escrever arquivos do repositório") e `CAP-SHELL` ("executar
comandos de shell") são declaradas **obrigatórias** e nada no canon declara o
que as limita. A metodologia exige dar disco e shell a um agente e não pede
nenhuma fronteira em troca.

## 4-bis. Emenda de 27/11/2026 — quatro das seis lacunas fecharam

A §4 abaixo é o registro do primeiro levantamento. Esta emenda registra o
segundo, feito no mesmo dia, depois que o responsável pediu que as lacunas
fossem fechadas antes de qualquer obrigação ser escrita.

| lacuna | estado |
|---|---|
| **MITRE ATLAS** | **FECHADA.** Clonado `mitre-atlas/atlas-data` e lido localmente: ATLAS **2026.11**, modificado em 27/11/2026 — 16 táticas, 235 técnicas (157 com plataforma `Agentic AI`), 44 mitigações |
| **OWASP LLM01 Prompt Injection** | **SUBSTITUÍDA.** A página segue em 404, e o terreno passou a ter fonte lida: `AML.T0051` com as subtécnicas direta, indireta e disparada, maturidade `Realized`, mais o ASI01 Agent Goal Hijack |
| **Procedência de código gerado por IA** | **FECHADA.** ASI05 *Unexpected Code Execution* dá os controles nomeados, e ASI04 dá os de ferramenta e dependência. No ATLAS, `AML.T0017.001` *Autonomous Exploit Development* nomeia a ameaça com maturidade `Realized` |
| **Práticas de dependência do OpenSSF** | **FECHADA, com achado negativo.** O OSPS Baseline 2026.08.28 declara `QA-02.01`, `QA-02.02`, `DO-06.01`, `BR-05.01`, `BR-06.01`, `DO-03.01`, `DO-03.02`, `VM-04.02`, `VM-05.01` a `VM-05.03` — e **não tem requisito de fixação de versão nem de verificação de assinatura de dependência**. O que mais se aproxima é o *cooldown* do Concise Guide, item 8 |
| **NIST SP 800-218A** | **ABERTA.** O PDF usa fonte com codificação própria; um extrator escrito com `zlib` recuperou a capa e nada do corpo. Instalar biblioteca de PDF foi recusado pelo ambiente. Seguem confirmadas só as quatro famílias — PO, PS, PW, RV |
| **ISO/IEC 42001** | **ABERTA, estruturalmente.** Norma paga; `iso.org` devolve 403. Não é obstáculo técnico a vencer, é acesso a comprar |

**Consequência imediata.** O que a §4 declarava como política nossa sem fonte
— tratar resultado de ferramenta como dado não confiável — **ganhou fonte**:
`AML.M0030` "Restrict AI Agent Tool Invocation on Untrusted Data" e `AML.M0033`
"Input and Output Validation for AI Agent Components". A ressalva sobre o MCP
continua inteira: a especificação dele não afirma isso, e a obrigação não se
atribui a ela.

**As duas lacunas abertas deixaram de bloquear.** A SP 800-218A trata de quem
**desenvolve modelo**; o que o pedido pergunta — código escrito por IA — está
coberto pelo ASI05. A ISO 42001 é sistema de gestão: enquadra governança, não
reduz superfície.

---

## 4-ter. Emenda de 28/11/2026 — o trabalho autorizado foi entregue

Os três eixos e os quatro pares da seção 1 estão no canon. Por versão:

| | entregue em | o que entrou |
|---|---|---|
| detector da SEV-018 | `2.20.0` | e, ao generalizar a regra, a descoberta de que dez de trinta e quatro bloqueantes não tinham detector — `DIVIDA-TCA-002` |
| **eixo A** | `2.20.0` | `agent_runtime`, 9 obrigações, arquitetura de referência `zeta` |
| bloqueante de julgamento | `2.20.1` | as três de julgamento saem da dívida: exigem signatário nomeado ao fechar portão |
| **eixo B** | `2.21.0` | `build_chain` e `ai_supply_chain`, separadas para que site estático não receba inventário de modelo |
| **eixo C** | `2.21.1` | fronteira do harness declarada e verificada, com pelo menos um ponto de aplicação no repositório |
| três pares restantes | `2.22.0` | cifra em repouso, escopo e prazo de credencial, canal de saída declarado |

Catálogo ao fim: **91 obrigações declaradas, 91 deriváveis, 0 inalcançáveis.**

**O canon contradizia a si mesmo em vários pontos**, e nenhum deles apareceu por procura
deliberada — todos por uma trava que se generalizou. A lista é enumerada aqui, e não
resumida num número, porque número escrito à mão envelhece e não acompanha a regeração:

| | canon | o que o canon afirmava | o que havia |
|---|---|---|---|
| 1 | `2.20.0` | a `SEV-018` era o bloqueante sem detector, e o eixo A lhe deu um | era o décimo primeiro caso, e o único que alguém tinha olhado |
| 2 | `2.21.1` | `ARQUITETURA §11`: a guarda de evidência roda em pre-commit **e** em CI | só o hook local existia. O eixo C a encontrou ao exigir que a fronteira declare *onde* é imposta |
| 3 | `2.22.0` | o ADR não fecha sem responder a cada obrigação aplicável do `ARQUITETURA.md` | onze obrigações de `seguranca.*` e `segredos.*` não eram descritas em lugar nenhum do documento |
| 4 | `2.23.0` | `ARQUITETURA §8`: o isolamento de camadas *"é verificado mecanicamente, não revisado"* | não havia obrigação nenhuma de camadas no catálogo. Nenhum projeto derivava a regra |
| 5 | `2.23.0` | `tca.project.json` declarava verificação para o contrato de camadas | a chave apontava obrigação inexistente e `cmd_produto` nunca a leu. Era ela que sustentava a impressão de cobertura |
| 6 | `2.23.1` | `_classes.fix.exige: ["SEV-029"]` — toda correção traz teste | `cmd_gate` só consultava `dispensa`. A exigência era texto |
| 7 | `2.23.1` | `gates_exigidos` declara os portões, e o log registra toda invocação | as duas listas nunca tinham sido cruzadas |
| 8 | `2.23.1` | a seção do `selfcheck` descrevia três checagens | o código fazia seis. A prosa não acompanhou o eixo C |
| 9 | `2.23.1` | *"verificação que devolve só código de saída não compõe"*, diz a própria `METODOLOGIA` | dez severidades declaram detector nesse exato estado, sete bloqueantes. `DIVIDA-TCA-004` |
| 10 | `2.23.2` | a `SEV-002` torna bloqueante conteúdo metodológico sem âncora em fonte canônica | 28 de 34 entradas do catálogo não declaravam proveniência nenhuma |
| 11 | `2.23.2` | *"uma suíte que não executa é indistinguível de uma suíte que passa"*, diz a `METODOLOGIA` ao justificar o `selfcheck` | `comandos.testes` e o passo de CI nomeavam **um** arquivo, e a suíte tem quinze. 360 dos 516 testes não rodavam — toda trava dos eixos A, B e C, dos três pares e desta dívida |
| 12 | `2.23.3` | o registro declara a `SEV-039` **bloqueante** | o `tca identidade` a imprimia como `AVISO` e devolvia saída zero: o comando dizia "atenção" onde o registro diz "não fecha" |
| 13 | `2.23.3` | a `SEV-028` reprova suíte acima do *"orçamento declarado"* | nenhum artefato tinha campo onde declarar esse orçamento. Sem teto escolhido não havia estouro possível, e o detector não tinha contra o que comparar |

O padrão é um só: **a regra existia e ninguém a tinha aplicado a si mesma.** É o argumento a
favor de verificação generalizada em vez de verificação por caso, e é um achado desta
campanha que vale mais que qualquer uma das capabilities que ela acrescentou.

E há um corolário operacional, que custou retrabalho duas vezes antes de ficar escrito:
**catraca que mede a forma aprova por omissão.** A catraca da `DIVIDA-TCA-002` conferia se
`detectado_por` estava preenchido, não se o detector existia — e foi assim que o item 9 ficou
invisível por dez versões. A varredura da `DIVIDA-TCA-004` nasceu com lista de exceções
escrita à mão e, no pagamento seguinte, acusou de inerte um detector que acabara de ser
escrito. O item 11 é a mesma coisa num lugar pior: a lista de arquivos de teste envelheceu
uma vez por arquivo novo, em silêncio, enquanto a suíte crescia de um para quinze. Toda
trava desta campanha passou a ler a convenção do código, e o CI passou a **descobrir** os
arquivos em vez de listá-los.

**O status segue `vigente`,** e não por formalidade: a seção 7 amarra o critério de saída aos
projetos que começarem a partir daqui. O trabalho autorizado terminou; a pergunta que a
decisão existe para responder só se responde em uso.

**Dívidas, no fecho desta campanha.** A `DIVIDA-TCA-002` está **paga** no canon `2.23.2`:
nenhum bloqueante do registro fica sem detector, nenhuma detecção segue pendente, e a
catraca está em base vazia — deixou de tolerar exceção herdada e passou a exigir. A
`DIVIDA-TCA-003`, do vínculo entre prosa e catálogo, segue aberta com catraca. E a `DIVIDA-TCA-004`, o item 9 da tabela acima, foi **paga** no `2.23.3`, depois de o
responsável tomar a decisão de supervisão que ela aguardava: as dez severidades emitem, e os
cinco comandos que o portão não executava entraram no conjunto colhível. Os itens 12 e 13
foram encontrados ao pagá-la.

Fica aberta só a `DIVIDA-TCA-003`, do vínculo entre prosa e catálogo, com catraca.

## 4. O que a pesquisa NÃO estabeleceu

Estas lacunas ficam declaradas. **Nenhuma obrigação do canon pode citar fonte
desta lista até que ela seja lida** — a mesma regra da seção 10 da
metodologia, aplicada a fonte em vez de cifra.

> **Leia a seção 4-bis antes desta tabela.** Quatro das seis lacunas fecharam em 27/11/2026,
> e duas delas estão aqui: o `SP 800-218A` e o ATLAS. A restrição acima continua valendo
> para o que segue aberto; a tabela abaixo é o estado em que a decisão foi tomada, e
> decisão não se reescreve, se emenda.

| lacuna | por que falhou | o que a desbloqueia |
|---|---|---|
| **NIST SP 800-218A** — práticas de desenvolvimento seguro para IA generativa | a página do CSRC devolve só moldura; o PDF veio com fonte de codificação própria e não foi extraível nesta máquina | obter o texto por outro meio. Só as quatro famílias — PO, PS, PW, RV — e seus nomes estão confirmados |
| **MITRE ATLAS** — táticas e técnicas | o site é renderizado por JavaScript; o YAML autoritativo tem 1,22 MB e o GitHub não o renderiza | clonar `mitre-atlas/atlas-data` e ler `dist/v6/` localmente. Confirmado só o formato de ID e que o campo `platforms` inclui "Agentic AI" |
| **ISO/IEC 42001** | `iso.org` devolveu 403 | outra via de acesso à norma |
| **OWASP LLM01 Prompt Injection** — controles | a página de detalhe devolveu 404 | outra URL da mesma fonte |
| **Práticas de dependência do OpenSSF** — pin, assinatura, revisão de atualização | as páginas de projeto voltaram vazias | ler o OSPS Baseline |
| **Procedência de código gerado por IA** | nenhuma fonte lida trata disso | é o eixo mais importante do pedido e o de sustentação mais fraca. Ver §7 |

**Resultado de ferramenta como dado não confiável:** a especificação do MCP
**não** afirma isso. Ela trata descrição e anotação de ferramenta como não
confiáveis, e o resultado segue direto para o modelo sem exigência de
tratamento. Se o canon exigir, é **política própria do produto**, e não se
atribui à especificação.

## 5. Regulatório: o que está em vigor, e de quem

**União Europeia.** Aplicação e fiscalização do AI Act desde 02/08/2026,
incluindo as obrigações de transparência do art. 50. Obrigações de quem
desenvolve sistema de alto risco: gestão de risco por todo o ciclo,
governança de dado, documentação técnica, registro automático de eventos,
instruções de uso, projeto que permita supervisão humana, precisão e robustez
e cibersegurança, sistema de gestão de qualidade, avaliação de conformidade e
registro em banco de dados da UE. Alto risco do Anexo III: 02/12/2027.

**Brasil.** Não há obrigação de IA em vigor. O PL 2338/2023 foi aprovado pelo
Senado e remetido à Câmara em 17/03/2025; a página do Senado registra
"Tramitação encerrada · Destino: À Câmara dos Deputados". Não houve sanção. A
situação na Câmara não foi verificada, e o texto do projeto não foi lido.
Nenhum regulamento da ANPD sobre IA foi encontrado nas páginas acessíveis — a
página de documentos devolveu 401, então a ausência não é conclusiva.

**Consequência para o canon:** obrigação regulatória de IA entra como
**aplicável quando o cliente estiver no escopo**, nunca como padrão universal.
Tratar o PL 2338 como vigente seria afirmar lei que não existe.

## 6. O que sai do congelamento, e o que continua

**Sai:** os eixos A, B e C, e os quatro pares da §1.

**Continua congelado:** tudo o mais da 001 — conceito novo, capability nova,
política nova, estado novo, camada nova e dimensão nova que não pertençam a
estes três eixos. Em particular, continua congelada a promoção do motor de
derivação a centro da metodologia.

**Continua permitido, como na 001:** correção de duplicação comprovada,
correção de defeito com evidência, aplicação do que já existe a contexto
novo, e medição.

Toda mudança de canon continua passando pelo portão de identidade, que mede o
efeito em vez de aceitá-lo declarado. Um eixo autorizado não é um eixo
dispensado de atestado.

## 7. Critério de saída, reescrito

A 001 exigia o motor pegando classe real de erro em dois contextos
independentes, e previa `thronus-os` e `QualiEdu` como esses contextos. Isso
muda por dois motivos: retrofit mede custo de adoção de legado, não custo do
método; e o canon contra o qual se mediria está em revisão.

**Novo veículo:** os contextos passam a ser os projetos que começarem a
partir desta decisão, que declaram arquitetura no início — a condição
desenhada. A medição sai como subproduto, não como campanha.

**A pergunta do motor permanece aberta e com o mesmo critério:** consolidar
passa a ser suportado se, em pelo menos dois contextos independentes, o motor
pegar classe real de erro que portão de processo não pegaria, com custo de
declaração proporcional. Conter como camada complementar passa a ser a
conclusão se o ganho aparecer quase todo sobre estrutura específica de um
projeto, ou se o custo de declaração dominar o benefício.

**O dado que corta contra o motor continua valendo** e precisa continuar
sendo colhido: três dos oito piores defeitos do ciclo de setembro vieram de
verificação contra infraestrutura real, nenhum do motor. O eixo A é, em boa
parte, verificação de campo — sandbox que recusa egresso, token que expira,
destino que nega. Se o ganho dos três eixos aparecer predominantemente ali,
isso é evidência a favor da verificação de campo, não do motor, e precisa ser
registrado como tal.

**Por eixo, o que encerra:**

- **A** encerra quando a SEV-018 tiver detector e um agente de referência
  reprovar por cada obrigação nova, com controle negativo.
- **B** encerra quando um projeto produzir proveniência verificável e
  inventário de IA que nomeie as ferramentas de cada agente.
- **C** encerra quando o Contrato de Harness declarar fronteira verificável e
  o `tca doctor` reprovar harness sem fronteira declarada.

## 8. O que esta decisão não decide

- **Não decide a procedência de código gerado por IA.** É o que motivou o
  pedido, e é a lacuna de pior sustentação: nenhuma das fontes lidas trata do
  assunto. Fica como pergunta aberta, com o NIST SP 800-218A e o ATLAS como
  fontes a obter. Inventar obrigação aqui seria exatamente o que a seção 10 da
  metodologia proíbe, um nível acima — regra sem fonte em vez de cifra sem
  fonte.
- **Não decide FinOps nem TCO.** O canon tem registro de custo e orçamento de
  chamadas de modelo, e nada de custo de infraestrutura ou custo por fase em
  dinheiro. É lacuna real e é de outra natureza: não reduz superfície de
  vulnerabilidade. Fica fora destes eixos, com decisão própria.
- **Não decide a ordem de execução dos três eixos.** Decisão de agenda, do
  responsável do produto.

---

**Assinatura:** pendente — portão `governance`, signatário conforme
`tca.signatarios.json`.
