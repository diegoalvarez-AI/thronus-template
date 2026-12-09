# DECISÃO-TCA-004 — Monorepo de cliente por raízes TCA aninhadas

**Estado:** DECISÃO vigente · correção do motor pendente (MS própria, seção 5)
**Decidida por:** Diego Alvarez, em 09/12/2026
**Canon na data:** `2.24.5`
**Natureza:** registro de governança. Não altera canon nem versão. Declara como a TCA
já existente se aplica a um repositório com vários domínios, e registra um defeito
encontrado ao aplicá-la, com evidência.

---

## 1. O contexto

O contrato da Comdados cobre vários setores (blocos). O primeiro bloco é o
Almoxarifado e o próximo deve ser Contratos. A decisão de negócio foi **um
repositório único por cliente** (`comdados-os`), com uma plataforma comum e um
domínio por setor, para unificar a gestão do contrato.

O template supõe **um projeto por repositório**: um `activeContext`, um
`payload_index`, um perfil. O perfil `agentes` tem teto de 12 Micro Specs, e o
repositório inteiro do cliente passa disso. Domínios diferentes pedem perfis
diferentes (Almoxarifado: `agentes`; Contratos: a decidir).

## 2. A decisão

**Perfil por domínio, sem conceito novo: cada domínio é uma raiz TCA aninhada.**

```
comdados-os/                      ← repositório git único
├── plataforma/                   ← Tecnologia Base, cresce bloco a bloco
├── dominios/
│   ├── almoxarifado/             ← raiz TCA (perfil agentes)
│   │   ├── AGENTS.md, PROJETO.md, tca/, context/, docs/ThronusSpec/…
│   └── contratos/                ← raiz TCA (perfil próprio), quando contratado
└── .github/workflows/            ← CI que percorre cada raiz
```

O `tca` já resolve a raiz subindo até o `payload_index.json` mais próximo
(`achar_raiz`). Uma raiz por domínio dá a cada domínio o seu perfil, o seu
`activeContext`, o seu backlog e os seus portões, **sem campo novo, sem perfil
novo e sem dimensão nova** no motor.

Por isso esta decisão é compatível com a **DECISÃO-TCA-001**: aplica o que já
existe a um contexto novo, que é permitido, e não acrescenta conceito, que é o
que está congelado.

### Regras da aplicação

1. Cada domínio nasce do `thronus-init.sh` com o seu perfil, e o conteúdo é copiado
   para `dominios/<setor>/`, **sem o `.git`** do init.
2. A plataforma **não é raiz TCA própria** enquanto não tiver dono e backlog
   próprios. Mudança na plataforma pertence à Micro Spec do domínio que precisou
   dela e é declarada nos arquivos previstos dessa MS.
3. Identificador de MS leva o domínio: `MS-ALM-001`, `MS-CTR-001`. O índice de
   rastreabilidade de um domínio nunca colide com o de outro.
4. O CI na raiz do repositório roda `verify`, `verify-self` e `doctor` **em cada
   raiz** encontrada. O hook de commit é configurado uma vez, na raiz do git.
5. Fronteira contratual na árvore: `plataforma/` é Tecnologia Base da Thronus
   (Cláusula 14ª do contrato-mestre); `dominios/<setor>/` é entregável de uso do
   cliente. A plataforma não pode ser cobrada de um bloco além do que esse bloco usa
   (Cláusula 3ª).

## 3. Evidência de que funciona

Montagem feita em 09/12/2026, com o canon `2.24.5` e `achar_raiz` sem alteração:

| Comando, rodado em `dominios/almoxarifado/` | Resultado |
|---|---|
| `tca verify` | OK · 0 archives · 0 falhas · 1 aviso (o de sempre: `status_modulo_percentual`) |
| `tca verify-self` | OK · 52 arquivos verificados |
| `tca doctor` | OK · 36 idênticos · 0 divergências |

## 4. O defeito encontrado ao aplicar

`tca diff` **não funciona em raiz aninhada.** Os comandos que listam arquivos
tocados chamam `git -C <raiz> diff --name-only` e `git ls-files`, e o git devolve
caminhos relativos à **raiz do repositório**, não à raiz TCA. O resto do código os
trata como relativos à raiz TCA.

Reprodução: `activeContext` prevendo `src/comdados_almoxarifado/x.py`, o arquivo
criado e posto em staging, e um arquivo em `plataforma/`:

```
INESPERADO dominios/almoxarifado/context/activeContext.md
INESPERADO dominios/almoxarifado/src/comdados_almoxarifado/x.py
INESPERADO plataforma/y.txt
FALTANTE   src/comdados_almoxarifado/x.py  (previsto na spec, não entregue)
FALHA  snapshot-diff — 0 conforme · 3 inesperados · 1 faltantes
```

Três erros num resultado só: o arquivo entregue aparece como inesperado **e** como
faltante; o artefato de controle (`activeContext`) deixa de ser reconhecido como tal;
e o portão reprova uma entrega correta. Num monorepo, o portão de commit reprovaria
toda MS, e um portão que sempre reprova vira ruído que se aprende a ignorar.

Pontos de chamada afetados, todos com a mesma causa: `cmd_diff`,
`_mudanca_sem_teste`, a checagem de marcador de rastreabilidade e as leituras de
`git show --name-only` e `git log --name-only`.

## 5. A correção, como Micro Spec do template

É **correção de defeito com evidência**, permitida pela DECISÃO-TCA-001 §4. Segue o
pipeline normal e o portão assinado; não entra por este registro.

- Normalizar todo caminho vindo do git para a raiz TCA, com
  `git rev-parse --show-prefix` (ou `--show-toplevel`) e uma função única.
- Arquivo **fora da raiz TCA** não some: aparece como `FORA DA RAIZ` e reprova, a
  não ser que a MS o declare. É o que impede mudança na plataforma de passar calada
  dentro da MS de um domínio (regra 2 da seção 2).
- Declaração de caminho fora da raiz no `activeContext`: relativo à raiz do git,
  com prefixo `/` (`/plataforma/conectores/sankhya.py`).
- Testes: o mesmo caso da seção 4 como teste de regressão; uma raiz na raiz do
  repositório (o caso de hoje) continua passando sem mudança de comportamento.

**Até a correção:** o domínio usa `tca verify`, `verify-self`, `doctor` e `close-ms`
normalmente; o `tca diff` é conferido à mão na revisão do PLAN de cada MS, com o
resultado anotado no registro de verificação.

## 6. Critério de revisão

Revê-se esta decisão se o segundo domínio (Contratos) mostrar que a plataforma
precisa de backlog e dono próprios. Nesse caso, a plataforma vira raiz TCA própria,
e a regra 2 muda.
