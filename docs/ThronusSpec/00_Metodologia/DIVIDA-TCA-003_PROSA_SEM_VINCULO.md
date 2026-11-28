# DÍVIDA-TCA-003 — Obrigação no catálogo sem prosa que a descreva

**Registrada em:** canon `2.22.0`
**Descoberta por:** a varredura escrita para os três pares restantes da `DECISAO-TCA-002`
**Estado:** aberta, com catraca em `tca/tests/test_segredo_e_rede.py`
**Não é pré-condição de:** nada da `DECISAO-TCA-002` — os quatro pares fecharam

## O achado

Ao escrever a seção 1-bis do `ARQUITETURA.md`, a conferência mudou de pergunta. Em vez de
*a obrigação nova está descrita?*, perguntou *quantas obrigações do catálogo não aparecem
em lugar nenhum da prosa?*

**56 de 91.** Medido, não estimado.

E o achado que motivou a seção 1-bis era pior do que parecia: `seguranca.*` e `segredos.*`
existiam no catálogo desde versões anteriores e **nenhuma delas era descrita no
`ARQUITETURA.md`**. Onze obrigações — cifra, cabeçalhos, limitação de abuso, injeção de
segredo fora do código, ausência nos logs, no repositório e na evidência — derivavam para
projeto nenhum ler. O ADR, que por metodologia "não fecha sem responder a cada obrigação
aplicável de `tca/ARQUITETURA.md`", recebia obrigação que o documento não menciona.

Obrigação sem verificação é a `SEV-034` e tem nível declarado. **Obrigação sem prosa é o
defeito gêmeo e não tinha nome**: quem recebe o achado não tem onde ler o que ele quer
dizer, e quem responde o ADR responde de memória.

## As duas naturezas, que não se tratam igual

A lista de 56 não é homogênea, e tratá-la como se fosse produziria 56 seções novas, a
maioria repetindo o que já está escrito.

### Conceito descrito, identificador não citado — a maioria

`observabilidade.correlation_id`, `dependencia_externa.timeout_obrigatorio`,
`fila.politica_de_retentativa_efetiva`, `interface.sete_estados` e companhia **estão
descritas** — nas seções 2, 4, 5 e 9, por nome corrente e com justificativa. O que falta é
o vínculo: a prosa diz "timeout explícito" e o catálogo diz
`dependencia_externa.timeout_obrigatorio`, e nada liga as duas pontas.

O custo disso é real mas limitado: quem lê o `ARQUITETURA.md` entende a obrigação; quem
recebe o achado do `tca produto` tem de adivinhar qual parágrafo a descreve. A correção é
mecânica — citar o identificador ao lado do nome corrente — e não muda nenhuma regra.

### Conceito ausente — `recuperacao.*`

Três obrigações não têm prosa nenhuma: `recuperacao.copia_periodica`,
`recuperacao.copia_verificada` e `recuperacao.rto_medido`. A seção 1-bis as deixou de fora
deliberadamente, e disse por quê: *"não entra de carona: tem fonte própria e merece seção
própria."*

Cópia que ninguém restaurou não é cópia, é arquivo; e RTO declarado sem ensaio é número que
se descobre errado no pior dia possível. Isso pede seção, com a fonte que a sustenta — não
um identificador acrescentado a um parágrafo que fala de outra coisa.

`escalabilidade.ensaio_de_restauracao` está na mesma família e cai na mesma seção quando ela
for escrita.

## A catraca

A dívida é de recuperação, não de reincidência. `test_o_vinculo_que_falta_nao_cresce` fixa
o número medido como teto:

```python
SEM_VINCULO = 56
```

Pode encolher sem atrito nenhum; não pode crescer. **Obrigação nova nasce com a prosa que a
nomeia** — foi assim que as quatro desta MicroSpec entraram, e é o que a trava
`test_os_tres_pares_sao_nomeados_na_prosa` cobra delas em particular.

A trava tem controle negativo: `test_controle_negativo_a_varredura_encontra_o_que_falta`
reprova se a varredura devolver lista vazia. Catraca que não mede nada aprova por omissão,
que é a `SEV-040`.

## Por que não se paga agora

Dois motivos, e o segundo é o que decide.

1. **Escopo.** A `DECISAO-TCA-002` autorizou eixos e pares de vocabulário. Escrever seção de
   recuperação e revisar 53 vínculos é trabalho de outro tamanho, e embutir isso aqui faria
   a MicroSpec fechar com entrega que ninguém revisou com o cuidado devido.

2. **A ordem certa é outra.** `recuperacao.*` tem **duas** lacunas, não uma: nenhuma prosa
   *e* nenhum detector. Escrever a seção sem resolver a verificação produz obrigação bem
   descrita que ninguém confere — a `SEV-034`, que é justamente o defeito gêmeo deste. As
   duas se pagam juntas, com a `DIVIDA-TCA-002`, onde a mesma pergunta já está aberta para
   os sete bloqueantes mecânicos.

Enquanto isso, a declaração é honesta: a seção 1-bis diz em texto o que não cobre, e aponta
para cá.
