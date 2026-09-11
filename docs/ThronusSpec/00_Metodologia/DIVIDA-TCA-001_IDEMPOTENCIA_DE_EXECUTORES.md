# DÍVIDA-TCA-001 — Idempotência de executores reais

**Registrada em:** canon `2.17.2`
**Estado:** aberta, fora do caminho crítico
**Não é pré-condição de:** PJI (Product Journey Integrity)

## O limite

`tca/tests/prova_idempotencia.py` monta os executores como
`lambda item: {"ok": True}`. A prova demonstra que a **derivação** de obrigações é
determinística e agnóstica de tecnologia: mesma arquitetura, mesmo conjunto de obrigações;
arquiteturas distintas, conjuntos distintos; delta localizado por capability.

Não demonstra que executores **reais** convergem — que aplicar o mesmo plano de setup duas
vezes contra infraestrutura de verdade produz o mesmo estado e nenhuma ação na segunda
passada.

## Por que não entra agora

Idempotência de execução é propriedade do substrato, não da composição do produto. A PJI
trata de composição. Abrir as duas frentes junto misturaria dois eixos independentes e
atrasaria a correção que tem defeito observado em campo.

## O que fechá-la exigiria

Executores reais contra célula descartável, plano aplicado duas vezes, segunda passada sem
`CREATE` nem `UPDATE`, e estado convergido comparado por hash. Custo de ambiente, não de
modelo.
