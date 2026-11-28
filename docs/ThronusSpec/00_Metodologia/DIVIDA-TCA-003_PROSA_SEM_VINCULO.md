# DÍVIDA-TCA-003 — Obrigação no catálogo sem prosa que a descreva

**Registrada em:** canon `2.22.0`
**Descoberta por:** a varredura escrita para os três pares restantes da `DECISAO-TCA-002`
**Estado:** parcialmente paga — a seção de recuperação saiu no canon `2.24.0`; o vínculo entre prosa e catálogo segue aberto, com catraca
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

### Conceito ausente — `recuperacao.*` · **pago em 2.24.0**

Três obrigações não tinham prosa nenhuma: `recuperacao.copia_periodica`,
`recuperacao.copia_verificada` e `recuperacao.rto_medido`. A seção 1-bis as deixou de fora
deliberadamente, e disse por quê: *"não entra de carona: tem fonte própria e merece seção
própria."* `escalabilidade.ensaio_de_restauracao` está na mesma família e caiu na mesma
seção.

Saiu a **seção 7-bis**, vizinha da reversibilidade pelo par que as duas formam —
reversibilidade desfaz o que foi aplicado de propósito, recuperação desfaz o que aconteceu
sem querer.

**E ao escrevê-la apareceu o defeito que a ausência de prosa escondia.** As duas obrigações
que dão sentido às outras duas — cópia verificada e ensaio de restauração — eram listadas
**só pelo perfil `enterprise`**. Projeto `standard` que declarava `backup` recebia *faça
cópia periódica* e *declare o RTO*, e nada que exigisse verificar a cópia ou ensaiar a
restauração. O catálogo entregava, para tudo abaixo de `enterprise`, exatamente a
configuração que a seção existe para condenar.

O filtro de perfil não acrescentava discriminação ali: as duas políticas já valem
`aplica_se: {capability: backup}`, e é a capability que decide quem as recebe. A lista do
perfil só **subtraía** a regra de quem tem backup e não é `enterprise`. Passaram a valer em
`micro`, `agentes` e `standard`.

**Uma lacuna de medição, encontrada no mesmo passo.** Nenhuma arquitetura de referência era
`standard` **com** `backup`, e a identidade mede efeito através das seis referências: a
mudança acima mediria `NEUTRA` sendo `ADITIVA` no campo. A `SEV-039` guarda obrigação
inalcançável, não combinação não exercida. `PROJECT_EPSILON` passou a declarar `backup`,
com o motivo escrito no próprio arquivo.

**Ausência de verificação aqui é residual, não bloqueante**, e a seção diz por quê: a seção 8
afirma que o contrato de camadas **é** verificado mecanicamente, e ficar sem verificação ali
contradiz o canon (`SEV-046`). Aqui o canon enuncia a exigência pela primeira vez, e marcá-la
obrigatória estenderia a afirmação além do que ela diz — o mesmo raciocínio já registrado no
verbete da `SEV-019`.

**O que ficou declaradamente de fora:** RPO, porque é consequência da periodicidade e dois
números que podem divergir sem que nada acuse são pior que um; e recuperação
geograficamente separada, porque é decisão de arquitetura com custo real e a TCA não
dimensiona custo de infraestrutura de projeto nenhum.

## A catraca

A dívida é de recuperação, não de reincidência. `test_o_vinculo_que_falta_nao_cresce` fixa
o número medido como teto:

```python
SEM_VINCULO = 55   # era 56 antes da seção 7-bis
```

**E aqui há uma limitação que o pagamento da recuperação expôs.** Escrever uma seção inteira,
com quatro obrigações descritas, derrubou a conta em **um**. O motivo: a varredura confere a
**presença** do identificador no documento, não que ele esteja descrito — e a seção 1-bis
*nomeava* as três de `recuperacao.*` justamente para dizer que **não** as cobria. Menção de
adiamento contava como vínculo.

A catraca continua servindo ao que foi feita para servir: impedir que obrigação nova nasça
sem prosa. Como medida de cobertura, ela **superestima**, e isso fica declarado em vez de
inferido. A forma mais forte está em `test_recuperacao.py`: procurar o identificador **dentro
da seção** que deve descrevê-lo, com controle negativo que prova que o recorte discrimina.
Generalizar essa forma para as 55 restantes exige mapear obrigação → seção, que é o trabalho
que esta dívida ainda carrega.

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

   > **Emenda de 28/11/2026.** A `DIVIDA-TCA-002` foi paga, e com ela a resposta a este
   > ponto: a cadeia de recuperação até o portão **já funcionava** pelo caminho genérico —
   > `SEV-034` quando falta verificação declarada, `SEV-035` quando a declarada reprova,
   > colhidas por `tca produto`. O que faltava não era mecanismo, era a prosa que diz o que
   > verificar. Foi o mesmo diagnóstico da `SEV-019`: campo nulo porque ninguém conferiu, não
   > porque faltasse maquinaria.

Enquanto isso, a declaração é honesta: a seção 1-bis diz em texto o que não cobre, e aponta
para cá.
