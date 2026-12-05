from __future__ import annotations
import re
from dataclasses import dataclass
from .logic import And,BoolConst,Formula, Implies, Or, Not, Var

class ParseError(ValueError):
    """Raised when a source string is not a formula in the supported grammer."""

_TOKEN_RE = re.compile(r"\s*(->|[()~!&|]|¬|∧|∨|→|⊤|⊥|[A-Za-z_][A-Za-z0-9_]*)")

@dataclass(frozen=True, slots=True)
class Token:
    text: str
    position: int


def _tokenize(source:str) -> list[Token]:
    tokens: list[Token] = []
    position = 0
    while position < len(source):
        
        if source[position].isspace():
            position += 1
            continue
        
        match = _TOKEN_RE.match(source, position)
        if match is None:
           raise ParseError(f"Unexpected character {source[position]!r} at position {position}.")

        token_text = match.group(1)
        token_position = match.start(1)
        tokens.append(Token(token_text, token_position))
        position = match.end()
    tokens.append(Token("<EOF>", len(source)))
    return tokens


class _Parser:
    def __init__(self, source: str) -> None:
        self.source = source
        self.tokens = _tokenize(source)
        self.index = 0

    @property
    def current(self)-> Token:
        return self.tokens[self.index]

    def _accept(self, *spellings: str) -> Token | None:
        if self.current.text in spellings:
            token = self.current
            self.index += 1
            return token
        return None

    def _expect(self, spelling: str) -> Token:
        token = self._accept(spelling)
        if token is None:
            raise ParseError(
                f"Expected {spelling!r} at position {self.current.position},"
                f"found {self.current.text!r}."
            )
        return token

    def parse(self) -> Formula:
        if self.current.text == "<EOF>":
            raise ParseError("An empty string is not a formula.")
        formula = self._implication()
        if self.current.text != "<EOF>":
            raise ParseError(
                f"Unexpected token {self.current.text!r} at position {self.current.position}."
            )
        return formula

    def _implication(self) -> Formula:
        left = self._disjunction()
        if self._accept("->","→" ):
            return Implies(left, self._implication())
        return left

    def _disjunction(self) -> Formula:
        result = self._conjuction()
        while self._accept("|","∨"):
            result = Or(result, self._conjuction())
        return result

    def _conjuction(self) -> Formula:
        result = self._unary()
        while self._accept("&","∧"):
            result = And(result , self._unary())
        return result

    def _unary(self)-> Formula:
        if self._accept("~", "!", "¬"):
            return Not(self._unary())
        return self._atom()

    def _atom(self) -> Formula:
        token = self.current
        if self._accept("("):
            nasted = self._implication()
            self._expect(")")
            return nasted
        if self._accept("T"):
            return BoolConst(True)
        if self._accept("⊥"):
            return BoolConst(False)
        if token.text.upper() == "TRUE":
            self.index += 1
            return BoolConst(True)
        if token.text.upper() == "FALSE":
            self.index += 1
            return BoolConst(False)
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", token.text):
            self.index += 1
            return Var(token.text)
        raise ParseError(
            f"Expected a variable, constant, negation, or oarenthesized formula "
            f"at position {token.position}, found {token.text!r}."        
        )


def parse_formula(source: str) -> Formula:
    if not isinstance(source , str):
        raise TypeError("Formula source must be a string.")
    return _Parser(source).parse()