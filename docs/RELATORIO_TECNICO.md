# Relatório Técnico Final — Compilador e Interpretador MiniLang (A3)

**Instituição:** Universidade Salvador (UNIFACS)  
**Unidade Curricular:** Teoria da Computação e Compiladores (0006964)  
**Período Letivo:** 2026.2 | **Carga Horária:** 160h | **Valor da Avaliação:** 40 pontos  
**Docente:** Prof. Daniel Santana  
**Versão do Compilador:** `MiniLang Compiler v0.5.0 (Marco 4 - Back-End)`  
**Repositório Oficial:** [`kawoliv/theMiniLang`](https://github.com/kawoliv/theMiniLang)  
**Extensão Obrigatória Adotada:** Opção D — Comandos `para ... ate ... passo` e `repita ... ate`

---

## Equipe de Desenvolvimento

| # | Integrante | RA / Matrícula | GitHub |
| :---: | :--- | :---: | :---: |
| 1 | **João Spinola Falcão** | `12723116405` | [`@Falc01`](https://github.com/Falc01) |
| 2 | **Pedro Adaime Ribeiro** | `12723119338` | [`@pedrobelane`](https://github.com/pedrobelane) |
| 3 | **Isabelle Maciel dos Santos** | `12723118051` | [`@isabellesmaciel`](https://github.com/isabellesmaciel) |
| 4 | **Kawan Oliveira Carneiro** | `12724119606` | [`@kawoliv`](https://github.com/kawoliv) |
| 5 | **João Guilherme Perrone Hohlenwerger** | `1272328057` | [`@joaohohlenwerger`](https://github.com/joaohohlenwerger) |
| 6 | **Daniel Costa Santos** | `1272323654` | [`@Danncss`](https://github.com/Danncss) |

---

## 1. Introdução e Arquitetura Geral

O presente relatório técnico documenta o projeto, a fundamentação teórica, a implementação e a validação completa do **Compilador e Interpretador MiniLang**, desenvolvido de forma incremental ao longo dos quatro marcos cumulativos da Avaliação A3 (**M1** a **M4**).

A **MiniLang** é uma linguagem imperativa estruturada, de tipagem estática forte (sem coerção implícita), com declarações explícitas de variáveis, comandos de atribuição, entrada (`leia`), saída (`escreva`), seleção (`se` / `senão`), repetição (`enquanto`, além dos comandos da Extensão D `para` e `repita ... até`), blocos delimitados por chaves e expressões aritméticas, relacionais e lógicas.

O compilador foi construído integralmente em **Python 3.10+ puro**, sem dependências externas e sem geradores automáticos de analisadores, aplicando diretamente os formalismos de Linguagens Formais, Autômatos e Compiladores. O pipeline de execução é acionado em linha de comando única por meio de `minilang.py`:

```text
Código-fonte (.ml / .mlg)
   │
   ▼  [M1] minilang/lexer.py
Fluxo de Tokens (AFD manual + lookahead + [LÉXICO])
   │
   ▼  [M2] minilang/parser.py + minilang/arvore.py
Árvore Sintática Abstrata - AST (LL(1) + Modo Pânico + [SINTÁTICO])
   │
   ▼  [M3] minilang/semantico.py + minilang/simbolos.py
AST Anotada com Tipos + Tabela de Símbolos ([SEMÂNTICO] + Avisos)
   │
   ▼  [M4] minilang/otimizador.py (--optimize)
AST Otimizada (Constant Folding + LICM)
   │
   ▼  [M4] minilang/interpretador.py
Execução Direta da AST (--trace / Tabela de Memória / [EXECUÇÃO])
```

### 1.1 Mapeamento na Hierarquia de Chomsky

| Fase / Marco | Classe de Linguagem (Chomsky) | Modelo Computacional Adotado |
| :--- | :--- | :--- |
| **M1 — Léxico** | **Tipo 3 (Regular)** | Expressões Regulares e Autômato Finito Determinístico (`Lexer`) para reconhecer lexemas, descartar espaços/comentários e classificar palavras reservadas. |
| **M2 — Sintático** | **Tipo 2 (Livre de Contexto)** | Gramática EBNF e Autômato de Pilha implícito na pilha de chamadas do Parser Descendente Recursivo LL(1), tratando aninhamento arbitrário de blocos e parênteses. |
| **M3 — Semântico** | **Tipo 1 (Sensível ao Contexto)** | Verificação dependente de contexto via Tabela de Símbolos (`Simbolo`, pilha de escopos), checagem estrita de tipos e análise de inicialização (*definite assignment*). |
| **M4 — Back-End** | **Semântica Operacional / Transformação** | Otimizador via Visitor (`Constant Folding` + `LICM`) e Interpretador direto sobre a AST anotada. |

---

## 2. Marco 1 — Análise Léxica e Autômato Finito Determinístico

O analisador léxico (`minilang/lexer.py` e `minilang/tokens.py`) realiza uma varredura linear $O(N)$ sobre o código-fonte, convertendo caracteres em instâncias de `Token(tipo, lexema, linha, coluna, valor)`.

### 2.1 Especificação Léxica e Expressões Regulares

* **Palavras Reservadas (18 no vocabulário oficial):**
  * **Núcleo (15):** `programa`, `var`, `inteiro`, `booleano`, `se`, `senão` (`senao`), `enquanto`, `escreva`, `leia`, `verdadeiro`, `falso`, `e`, `ou`, `não` (`nao`), `fim`.
  * **Extensão D (3+1):** `para`, `repita`, `até` (`ate`) e `passo`.
* **Identificadores (`IDENT`):** $\text{letra} \cdot (\text{letra} \mid \text{dígito} \mid \_)^*$, iniciando obrigatoriamente por letra. Identificadores iniciados por `_` (ex.: `_var`) e literais numéricos seguidos de letras/sublinhado (ex.: `123abc`) são explicitamente rejeitados como erro léxico.
* **Literais Inteiros (`NUM_INT`):** $\text{dígito}^+$, armazenando o valor inteiro nativo em `token.valor`.
* **Operadores e Lookahead de 2 caracteres:** Aritméticos (`+`, `-`, `*`, `/`, `%`), atribuição (`=`), relacionais (`==`, `!=`, `<`, `<=`, `>`, `>=`). O scanner aplica *Maximal Munch* com *lookahead* de 1 caractere (`_peek`) para distinguir `=`/`==`, `<`/`<=`, `>`/`>=` e aceitar `!=` enquanto rejeita `!` isolado.
* **Delimitadores e Comentários:** `(`, `)`, `{`, `}`, `;`, `:`, `,`, `.`; comentários iniciados por `#` até `\n` são descartados, preservando o rastreamento exato de `linha` e `coluna`.

### 2.2 Decisões de Projeto e Recuperação de Erros

1. **Desambiguação em $O(1)$:** Todo lexema iniciado por letra é lido até o limite da palavra e consultado no dicionário `PALAVRAS_RESERVADAS` antes de ser classificado como `IDENT`.
2. **Recuperação Resiliente:** Ao encontrar um caractere inválido (`@`, `$`, `!` isolado, `_abc`, `123abc`), o `Lexer` registra `[LÉXICO] Linha L, Coluna C: ...` em `self.erros` e continua a varredura, permitindo reportar todos os erros léxicos em uma única passada.

---

## 3. Marco 2 — Análise Sintática, Gramática EBNF e AST

O analisador sintático (`minilang/parser.py`) implementa um **Parser Descendente Recursivo Preditivo (LL(1))** manual, produzindo uma **Árvore Sintática Abstrata (AST)** definida em `minilang/arvore.py`.

### 3.1 Gramática Livre de Contexto (EBNF)

```ebnf
programa        ::= "programa" IDENT { declaracoes } bloco "fim" "." ;
declaracoes     ::= "var" declaracao { declaracao } ;
declaracao      ::= lista_ids ":" tipo ";" ;
lista_ids       ::= IDENT { "," IDENT } ;
tipo            ::= "inteiro" | "booleano" ;

bloco           ::= "{" { comando } "}" ;
comando         ::= atribuicao | leitura | escrita | condicional
                  | enquanto | para | repita | bloco ;

atribuicao      ::= IDENT "=" expressao ";" ;
leitura         ::= "leia" "(" IDENT ")" ";" ;
escrita         ::= "escreva" "(" expressao { "," expressao } ")" ";" ;
condicional     ::= "se" expressao comando [ "senão" comando ] ;
enquanto        ::= "enquanto" expressao comando ;
para            ::= "para" IDENT "=" expressao "ate" expressao [ "passo" expressao ] comando ;
repita          ::= "repita" { comando } "ate" expressao ";" ;

expressao       ::= expr_ou ;
expr_ou         ::= expr_e { "ou" expr_e } ;
expr_e          ::= expr_relacional { "e" expr_relacional } ;
expr_relacional ::= expr_aditiva [ op_relacional expr_aditiva ] ;
expr_aditiva    ::= expr_multiplicativa { ( "+" | "-" ) expr_multiplicativa } ;
expr_multiplicativa ::= expr_unaria { ( "*" | "/" | "%" ) expr_unaria } ;
expr_unaria     ::= ( "-" | "não" ) expr_unaria | primaria ;
primaria        ::= NUM_INT | "verdadeiro" | "falso" | IDENT | "(" expressao ")" ;
op_relacional   ::= "==" | "!=" | "<" | "<=" | ">" | ">=" ;
```

### 3.2 Precedência, Associatividade e *Dangling Else*

* **Precedência em 6 níveis:** `ou` (menor, esquerda) $\to$ `e` (esquerda) $\to$ relacionais (`==`, `!=`, `<`, `<=`, `>`, `>=`, **não associativos**, rejeitando `a < b < c`) $\to$ `+ -` (esquerda) $\to$ `* / %` (esquerda) $\to$ `-`, `não` unários (maior, associativos à direita).
* **Resolução do *Dangling Else*:** Na construção `se a > 0 se b > 0 escreva(1); senão escreva(2);`, `senão` pertence ao conjunto `FIRST` da cláusula opcional e também ao `FOLLOW` de `condicional`. O parser adota a convenção padrão (C/Java/Pascal) por escolha gulosa em `_condicional()`, associando o `senão` ao `se` mais próximo ainda sem `senão`. Para associar ao `se` externo, o programador delimita o `se` interno com `{ ... }` (demonstrado em `exemplos/validos/dangling_else.ml`).

### 3.3 AST Navegável e Recuperação de Erros

* **AST com Padrão `Visitante`:** Nós enxutos (sem pontuação) que preservam `linha` e `coluna`, oferecem `filhos()` para navegação genérica, `formatar_arvore()` para impressão via `--ast` e o campo `tipo` preenchido na fase semântica.
* **Recuperação em Modo Pânico + Nível de Frase:** Em erro sintático, registra `[SINTÁTICO] Linha L, Coluna C: ...` e ressincroniza em `;` ou tokens de início/fim de bloco e comando. Um `;` esquecido antes de um comando em nova linha é recuperado em nível de frase sem descartar o comando seguinte, e erros repetidos na mesma posição são suprimidos.

---

## 4. Marco 3 — Análise Semântica e Tabela de Símbolos

O analisador semântico (`minilang/semantico.py`) e a tabela de símbolos (`minilang/simbolos.py`) validam todas as regras sensíveis ao contexto sobre a AST antes da execução.

### 4.1 Tabela de Símbolos e Pilha de Escopos

Cada variável declarada é registrada como `Simbolo(nome, tipo, escopo, nivel, linha, coluna, usos)`. A tabela mantém uma pilha de dicionários (`entrar_escopo()` / `sair_escopo()`), permitindo busca léxica do escopo mais interno ao externo e detecção de redeclaração no escopo atual (`buscar_local`). Ao final da análise, a lista completa `tabela.todos` é preservada para inspeção via `--symbols`.

### 4.2 Sistema de Tipos, Anti-Cascata e Bônus de Inicialização

* **Tipagem Estrita e AST Anotada:** Não há conversão implícita entre `inteiro` e `booleano`. Regras de operadores binários e unários são consultadas em tabelas (`REGRAS_BINARIAS`, `REGRAS_UNARIAS`); `==` e `!=` exigem operandos do mesmo tipo. Toda expressão recebe seu tipo inferido em `no.tipo` (`--ast`).
* **Tipo Sentinela `erro`:** Expressões envolvendo variáveis não declaradas ou subexpressões inválidas recebem o tipo interno `erro`, aceito silenciosamente por operadores pais para evitar cascata de falsos erros.
* **Erros Detectados:** Variável não declarada, `leia` em identificador não declarado, redeclaração (citando linha/coluna original), atribuição incompatível, condição não booleana em `se`/`enquanto`/`repita`, uso indevido de operadores, divisão/módulo por zero constante e restrições da Extensão D (`para` com variável/limites não inteiros ou passo constante `0`).
* **Bônus (0,5 pt) — Análise de Inicialização (*Definite Assignment*):** Rastreamento conservador por fluxo de controle: `se ... senão` usa interseção dos ramos; `se` sem `senão`, `enquanto` e `para` não garantem inicialização pós-laço; `repita` garante ao menos uma execução. Leituras potencialmente não inicializadas e variáveis não usadas emitem `aviso:` sem interromper a compilação (`exemplos/validos/avisos_inicializacao.ml`).

---

## 5. Marco 4 — Back-End, Interpretador e Otimização

O back-end executa diretamente a AST anotada e otimizável, mantendo total simetria com o padrão `Visitante`.

### 5.1 Interpretador da AST (`minilang/interpretador.py`)

* **Modelo de Memória:** Mantém `memoria: dict[str, int | bool]`, `tipos: dict[str, str]`, `linhas_saida` e `historico_trace`. Toda variável em `DeclVar` recebe inicialização determinística (`0` para `inteiro`, `False` para `booleano`).
* **Semântica Operacional:** Expressões `e` e `ou` aplicam **curto-circuito lógico**; `dividir_inteiro` e `modulo_inteiro` garantem divisão inteira consistente; `formatar_valor` checa `isinstance(valor, bool)` antes de `int` para imprimir `verdadeiro` e `falso`.
* **Erros Dinâmicos (`[EXECUÇÃO]`):** Captura divisão ou módulo por zero dinâmico, passo `0` dinâmico no `para`, entrada inválida ou `EOF` em `leia` e proteção opcional de iterações máximas via `ExecutionError`.
* **CLI Interativa e `--trace`:** `py minilang.py <arquivo>` executa o programa por padrão; `--run` combina execução com `--tokens`/`--ast`/`--symbols`; `--trace` imprime cada instrução (`[TRACE L..:C..]`) seguida da tabela **Estado Final da Memória**.

### 5.2 Otimizador de Código (`minilang/otimizador.py`, flag `--optimize`)

A função `otimizar(programa)` atua sobre `copy.deepcopy(programa)` em dois passos preservando semântica, tipos e posições:

1. **Dobradura de Constantes (*Constant Folding*):** Avalia *bottom-up* expressões unárias e binárias sobre literais (`Numero`/`Booleano`), incluindo curto-circuito lógico (`falso e <expr>` $\to$ `falso`). Divisões e módulos por zero não são dobrados para preservar o erro `[EXECUÇÃO]` em tempo de execução.
2. **Movimentação de Código Invariante de Laço (LICM):** Para laços `enquanto`, `para` e `repita`, identifica variáveis modificadas (`Atribuicao`, `Leia`, variável de controle do `Para`) e move subexpressões compostas invariantes e seguras (sem `/` ou `%` com divisor não constante/zero) para temporárias `_inv_0`, `_inv_1`, ... calculadas uma única vez antes do laço.

**Exemplo comparativo (`exemplos/validos/otimizacao.ml`):**
* **Antes:** `base = (10 + 5) * 2 - 4;` (`Binaria '-'` aninhada), `fator = 3 + 4 * 2;` e `(base * fator + 1)` recalculada em todas as 5 iterações do `para`.
* **Depois (`--optimize`):** `base = 26;`, `fator = 11;`, declaração automática de `DeclVar _inv_0: inteiro`, cálculo único `_inv_0 = base * fator + 1;` antes do `para`, e corpo reduzido a `soma = soma + _inv_0;`, preservando exatamente a mesma saída (`26 11 1435`).

---

## 6. Extensão Obrigatória — Opção D (`para` e `repita ... até`)

A Opção D foi integrada transversalmente em todos os 4 marcos:
* **M1 (Léxico):** Tokens `PARA`, `ATE` (aceita `ate` e `até`), `PASSO` e `REPITA`.
* **M2 (Sintático/AST):** Regras `para` e `repita` em EBNF e nós `Para(variavel, inicio, limite, passo, corpo)` e `Repita(corpo, condicao)`.
* **M3 (Semântico):** Exige variável de controle, início, limite e passo do tipo `inteiro` (rejeitando passo constante `0`); exige condição booleana pós-teste no `repita`.
* **M4 (Otimizador e Back-End):** O `Otimizador` aplica *Constant Folding* e *LICM* sobre `Para` e `Repita`; o `Interpretador` suporta passo positivo e negativo (`passo -1`) no `Para` e semântica *repeat-until* no `Repita`.

---

## 7. Validação, Testes Automatizados e Evidências de Execução

A suíte automatizada (`tests/`) conta com **131 testes unitários** cobrindo casos válidos, inválidos, recuperação em modo pânico, equivalência pré/pós-otimização e CLI:
* `tests/test_lexer.py`: **14 testes** (M1)
* `tests/test_parser.py`: **39 testes** (M2)
* `tests/test_semantico.py`: **37 testes** (M3)
* `tests/test_interpretador.py`: **31 testes** (M4 — Back-End)
* `tests/test_otimizador.py`: **10 testes** (M4 — Otimização)

### Evidências Visuais (Capturas Reais de Execução)

* **Figura 1 — Suíte Completa (131/131 testes):** ![Suíte de testes](evidencias/01_suite_testes.png)
* **Figura 2 — Marco 1: Tabela de Tokens (`--tokens`):** ![Tokens M1](evidencias/02_m1_tokens.png)
* **Figura 3 — Marcos 2 e 3: AST Anotada e Tabela de Símbolos (`--ast --symbols`):** ![AST e Símbolos](evidencias/03_m2_m3_ast_simbolos.png)
* **Figura 4 — Marco 4: Execução do Fatorial com `--trace` e Memória Final:** ![Trace Fatorial](evidencias/04_m4_execucao_fatorial_trace.png)
* **Figura 5 — Extensão Obrigatória (Opção D: `para`, `repita ... até` e laços aninhados):** ![Extensão D](evidencias/05_m4_extensao_d.png)
* **Figura 6 — Marco 4: Otimização Antes vs. Depois (*Constant Folding* + LICM):** ![Otimização Antes e Depois](evidencias/06_m4_otimizacao_antes_depois.png)
* **Figura 7 — Erros Léxicos e Sintáticos (Recuperação em Modo Pânico):** ![Erros Léxicos e Sintáticos](evidencias/07_erros_lexico_sintatico.png)
* **Figura 8 — Erros Semânticos e Avisos de Inicialização:** ![Erros Semânticos e Avisos](evidencias/08_erros_semantico_avisos.png)
* **Figura 9 — Erro em Tempo de Execução (`[EXECUÇÃO]`) e *Dangling Else* na AST:** ![Erro Execução e Dangling Else](evidencias/09_erro_execucao_dangling.png)

---

## 8. Limitações Conhecidas, Checklist e Declaração de IA

### 8.1 Limitações Conhecidas
1. **Escopo único global na MiniLang base:** Embora `TabelaSimbolos` implemente pilha completa de escopos aninhados, a gramática da MiniLang base declara variáveis apenas na seção `var` global, fazendo com que `Interpretador.memoria` opere como dicionário plano global.
2. **Entrada por linha:** O comando `leia(x)` consome um valor por linha (`\n`).
3. **Escopo das otimizações:** *Constant Folding* e *LICM* operam intraproceduralmente sobre subexpressões individuais, sem propagação de cópias entre comandos sequenciais ou análise de fluxo interblocos.

### 8.2 Checklist Oficial de Conformidade (Seção 11 do Edital)
* [x] Execução por linha de comando única documentada no `README.md` (`python minilang.py <arquivo>`).
* [x] Repositório Git oficial com histórico contínuo de commits por marcos.
* [x] Suíte de 131 testes válidos e inválidos incluída no repositório.
* [x] Mensagens de erro padronizadas com fase (`[LÉXICO]`, `[SINTÁTICO]`, `[SEMÂNTICO]`, `[EXECUÇÃO]`), linha, coluna e descrição.
* [x] AST navegável e inspecionável (`--ast`).
* [x] Tabela de Símbolos completa com identificador, tipo, escopo, posição e usos (`--symbols`).
* [x] Extensão D (`para` e `repita ... até`) integrada no código, testes, relatório e demonstração.
* [x] Ferramentas e uso de IA generativa declarados abaixo.
* [x] Todos os integrantes capacitados para arguição oral individual.

### 8.3 Declaração de Ferramentas e Uso de IA Generativa (Seção 8)
* **Abordagem de Implementação:** Implementação **100% manual em Python 3**, sem uso de geradores automáticos (ANTLR, Flex/Bison ou PLY).
* **Ferramentas de IA Generativa Utilizadas:** **Google Antigravity** (assistente de código e automação) e **Claude Code** (modelo Anthropic Claude Opus).
* **Finalidade e Escopo do Uso:** Estruturação inicial de esqueletos de módulos e diagramação formal (Mermaid/EBNF); apoio na ampliação de casos de teste unitários para cobertura de borda; revisão, padronização documental e automação da captura de evidências e diagramação do relatório.
* **Autoria e Validação:** Toda a lógica do AFD, gramática LL(1), recuperação em modo pânico, tabela de símbolos, regras de tipo, otimizações (Constant Folding e LICM) e interpretador foi integralmente revisada, testada e validada pelos integrantes da equipe.

---

## 9. Referências Bibliográficas

1. AHO, Alfred V. et al. **Compiladores: princípios, técnicas e ferramentas**. 2. ed. Pearson Addison Wesley, 2008.
2. MENEZES, Paulo Blauth. **Linguagens formais e autômatos**. 6. ed. Bookman, 2011.
3. SANTOS, Pedro Reis; LANGLOIS, Thibault. **Compiladores: da teoria à prática**. LTC, 2018.
4. UNIFACS. **Plano de Ensino 2026.2 — Teoria da Computação e Compiladores (0006964)**.
5. SANTANA, Daniel. **Projeto A3 MiniLang — Compilador da MiniLang**. UNIFACS, 2026.
