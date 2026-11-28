# DÍVIDA-TCA-004 — Detector declarado cujo achado não chega ao portão

**Registrada em:** canon `2.23.1`
**Descoberta por:** a pergunta óbvia ao preencher `detectado_por` da SEV-001 e da SEV-029 — *e os campos que já estavam preenchidos?*
**Estado:** aberta, com catraca em `tca/tests/test_portao_e_correcao.py`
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

## Por que não se paga agora

Porque pagar significa **mudar o que o portão reprova**, e isso é mudança de supervisão.

Ligar `_achado()` nos dez faria o `tca gate --de` começar a colher sete bloqueantes novos
em todo projeto derivado, incluindo este. Nove exigem ainda acrescentar comandos ao conjunto
colhível, o que amplia o que o portão executa. Nenhuma dessas duas coisas é escrita de
detector: é alteração de rigor de portão, e o precedente está registrado — afrouxar ou
apertar passo de CI é decisão do responsável, foi assim que a remoção do `--portao` do
workflow em `2.20.1` ficou para o Diego aplicar.

Fica também a observação de método que explica por que a dívida anterior não viu isto: a
catraca media **presença de campo**, não **existência de detector**. Catraca que mede a
forma e não a coisa aprova por omissão, que é a `SEV-040` aplicada à própria verificação.

## A catraca

`DetectorDeclaradoQueNaoCompoe.test_a_lista_nao_cresce` congela as dez. Pode encolher sem
atrito; não pode crescer. **Severidade nova declara detector que emite achado**, e a
varredura tem controle negativo em três frentes: encontra declaração inerte quando existe,
não acusa quem emite por **caminho de variável** e não acusa as cadeias de obrigação.

O caminho de variável merece nota, porque a primeira versão da varredura o tratava com uma
lista escrita à mão — `SEV-044` e `SEV-045`, as duas da fronteira do harness. No pagamento
seguinte, quando a `SEV-002` ganhou detector por esse mesmo caminho, a catraca acusou a
`SEV-002` de inerte. **Lista à mão envelhece**, que é o defeito desta campanha inteira. A
varredura passou a ler a convenção do código: helper `_conferir_*` devolve pares
`(severidade, motivo)` e o `selfcheck` os repassa a `_achado`.

## Quem desbloqueia

Decisão do responsável do método, sobre quanto o portão passa a reprovar. O trabalho de
código em si é pequeno e direto; o efeito não é.
