"""Analisador léxico para a linguagem MiniLang.

Converte uma string contendo o código-fonte em uma sequência de Tokens,
rastreando linhas, colunas e reportando erros léxicos encontrados.
"""

from minilang.errors import LexicalError
from minilang.tokens import PALAVRAS_RESERVADAS, Token, TokenType


class Lexer:
    def __init__(self, fonte: str):
        self.fonte = fonte
        self.pos = 0
        self.linha = 1
        self.coluna = 1
        self.tokens: list[Token] = []
        self.erros: list[str] = []

    def _fim(self) -> bool:
        """True se já lemos todo o código-fonte."""
        return self.pos >= len(self.fonte)

    def _peek(self, k: int = 0) -> str:
        """Espia o caractere k posições à frente SEM consumi-lo."""
        i = self.pos + k
        return self.fonte[i] if i < len(self.fonte) else "\0"

    def _avancar(self) -> str:
        """Consome o caractere atual, atualiza linha/coluna e o devolve."""
        c = self.fonte[self.pos]
        self.pos += 1
        if c == "\n":
            self.linha += 1
            self.coluna = 1
        else:
            self.coluna += 1
        return c

    _LETRAS_ACENTUADAS = frozenset("áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ")

    def _e_letra(self, c: str) -> bool:
        """Apenas letra [a-zA-ZáàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ] que pode INICIAR uma palavra ou identificador."""
        return ("a" <= c <= "z") or ("A" <= c <= "Z") or (c in self._LETRAS_ACENTUADAS)

    def _e_digito(self, c: str) -> bool:
        """Dígito decimal [0-9]."""
        return "0" <= c <= "9"

    def _e_parte_palavra(self, c: str) -> bool:
        """Caractere que pode CONTINUAR um identificador ou palavra reservada."""
        return self._e_letra(c) or self._e_digito(c) or c == "_"

    def _pular_espacos_e_comentarios(self) -> None:
        """Descarta espaços, tabulações, quebras de linha e comentários '#'."""
        while not self._fim():
            c = self._peek()
            if c in " \t\r\n":
                self._avancar()
            elif c == "#":
                while not self._fim() and self._peek() != "\n":
                    self._avancar()
            else:
                break

    # ------------------------------------------------------------------
    # Reconhecedores de token
    # ------------------------------------------------------------------

    def _ler_palavra(self, linha: int, coluna: int) -> None:
        """Lê letra (letra | dígito | _)* e decide se é palavra reservada ou identificador."""
        inicio = self.pos
        while self._e_parte_palavra(self._peek()):
            self._avancar()
        lexema = self.fonte[inicio:self.pos]
        tipo = PALAVRAS_RESERVADAS.get(lexema, TokenType.IDENT)
        valor = None
        if tipo == TokenType.VERDADEIRO:
            valor = True
        elif tipo == TokenType.FALSO:
            valor = False
        elif tipo == TokenType.IDENT:
            valor = lexema
        self.tokens.append(Token(tipo, lexema, linha, coluna, valor))

    def _ler_numero(self, linha: int, coluna: int) -> None:
        """Lê dígitos consecutivos e gera um literal inteiro, rejeitando sufixos como 123abc."""
        inicio = self.pos
        while self._e_digito(self._peek()):
            self._avancar()

        # Se após os dígitos vier imediatamente uma letra ou sublinhado, é erro léxico
        if self._e_parte_palavra(self._peek()):
            while self._e_parte_palavra(self._peek()):
                self._avancar()
            lexema_invalido = self.fonte[inicio:self.pos]
            self._adicionar_erro(linha, coluna, f"identificador ou número malformado '{lexema_invalido}'")
            return

        lexema = self.fonte[inicio:self.pos]
        valor = int(lexema)
        self.tokens.append(Token(TokenType.NUM_INT, lexema, linha, coluna, valor))

    def _adicionar_erro(self, linha: int, coluna: int, mensagem: str) -> None:
        """Registra erro léxico mantendo compatibilidade com representação em string."""
        erro = LexicalError(linha, coluna, mensagem)
        self.erros.append(str(erro))

    # ------------------------------------------------------------------
    # Laço principal
    # ------------------------------------------------------------------

    def tokenizar(self) -> list[Token]:
        """Percorre todo o código-fonte e devolve a lista de tokens."""
        while True:
            self._pular_espacos_e_comentarios()
            if self._fim():
                break
            linha, coluna = self.linha, self.coluna
            self._proximo_token(linha, coluna)

        self.tokens.append(Token(TokenType.EOF, "", self.linha, self.coluna))
        return self.tokens

    def _proximo_token(self, linha: int, coluna: int) -> None:
        """Olha o primeiro caractere e decide qual token reconhecer."""
        c = self._peek()

        if self._e_letra(c):
            self._ler_palavra(linha, coluna)
        elif self._e_digito(c):
            self._ler_numero(linha, coluna)
        elif c == "_":
            inicio = self.pos
            while self._e_parte_palavra(self._peek()):
                self._avancar()
            lexema_invalido = self.fonte[inicio:self.pos]
            self._adicionar_erro(linha, coluna, f"identificador malformado '{lexema_invalido}'")

        # --- Operadores com Lookahead (1 ou 2 caracteres) ---
        elif c == "=":
            self._avancar()
            if self._peek() == "=":
                self._avancar()
                self.tokens.append(Token(TokenType.IGUAL, "==", linha, coluna))
            else:
                self.tokens.append(Token(TokenType.ATRIB, "=", linha, coluna))
        elif c == "!":
            self._avancar()
            if self._peek() == "=":
                self._avancar()
                self.tokens.append(Token(TokenType.DIFERENTE, "!=", linha, coluna))
            else:
                self._adicionar_erro(linha, coluna, "caractere inesperado '!'")
        elif c == "<":
            self._avancar()
            if self._peek() == "=":
                self._avancar()
                self.tokens.append(Token(TokenType.MENOR_IGUAL, "<=", linha, coluna))
            else:
                self.tokens.append(Token(TokenType.MENOR, "<", linha, coluna))
        elif c == ">":
            self._avancar()
            if self._peek() == "=":
                self._avancar()
                self.tokens.append(Token(TokenType.MAIOR_IGUAL, ">=", linha, coluna))
            else:
                self.tokens.append(Token(TokenType.MAIOR, ">", linha, coluna))

        # --- Operadores de 1 caractere ---
        elif c == "+":
            self.tokens.append(Token(TokenType.MAIS, self._avancar(), linha, coluna))
        elif c == "-":
            self.tokens.append(Token(TokenType.MENOS, self._avancar(), linha, coluna))
        elif c == "*":
            self.tokens.append(Token(TokenType.MULT, self._avancar(), linha, coluna))
        elif c == "/":
            self.tokens.append(Token(TokenType.DIV, self._avancar(), linha, coluna))
        elif c == "%":
            self.tokens.append(Token(TokenType.MOD, self._avancar(), linha, coluna))

        # --- Delimitadores ---
        elif c == "(":
            self.tokens.append(Token(TokenType.ABRE_PAR, self._avancar(), linha, coluna))
        elif c == ")":
            self.tokens.append(Token(TokenType.FECHA_PAR, self._avancar(), linha, coluna))
        elif c == "{":
            self.tokens.append(Token(TokenType.ABRE_CHAVE, self._avancar(), linha, coluna))
        elif c == "}":
            self.tokens.append(Token(TokenType.FECHA_CHAVE, self._avancar(), linha, coluna))
        elif c == ";":
            self.tokens.append(Token(TokenType.PONTO_VIRGULA, self._avancar(), linha, coluna))
        elif c == ":":
            self.tokens.append(Token(TokenType.DOIS_PONTOS, self._avancar(), linha, coluna))
        elif c == ",":
            self.tokens.append(Token(TokenType.VIRGULA, self._avancar(), linha, coluna))
        elif c == ".":
            self.tokens.append(Token(TokenType.PONTO, self._avancar(), linha, coluna))

        # --- Captura de Erros Léxicos ---
        else:
            self._adicionar_erro(linha, coluna, f"caractere inesperado '{c}'")
            self._avancar()
