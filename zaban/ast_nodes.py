"""Abstract syntax tree nodes for زبان (Zabān).

Each node is a small dataclass.  ``line`` records where the node began so
runtime errors can point the learner at the right line.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Node:
    line: int = 1


# ---- Program -------------------------------------------------------------
@dataclass
class Program(Node):
    statements: list[Any] = field(default_factory=list)


# ---- Statements ----------------------------------------------------------
@dataclass
class VarDecl(Node):
    name: str = ""
    value: Any = None


@dataclass
class Assign(Node):
    target: Any = None       # NameExpr | IndexExpr | GetExpr
    value: Any = None
    op: str = "="            # one of = += -= *= /=


@dataclass
class PrintStmt(Node):
    values: list[Any] = field(default_factory=list)


@dataclass
class IfStmt(Node):
    condition: Any = None
    then_body: list[Any] = field(default_factory=list)
    else_body: list[Any] | None = None


@dataclass
class WhileStmt(Node):
    condition: Any = None
    body: list[Any] = field(default_factory=list)


@dataclass
class ForStmt(Node):
    var_name: str = ""
    iterable: Any = None
    body: list[Any] = field(default_factory=list)
    # indexed form: ہر (i، قدر) میں فہرست
    indexed: bool = False
    name2: "str | None" = None


@dataclass
class DestructureStmt(Node):
    # pattern is a nested tuple tree:
    #   ("name", name) | ("list", [patterns]) | ("dict", [(key, name), ...])
    pattern: Any = None
    value: Any = None
    declare: bool = True   # True: رکھو (define), False: assign existing names


@dataclass
class MatchCase(Node):
    # values == None means the default case (ورنہ)
    values: "list | None" = None
    body: list[Any] = field(default_factory=list)


@dataclass
class MatchStmt(Node):
    subject: Any = None
    cases: list[Any] = field(default_factory=list)


@dataclass
class FuncDef(Node):
    name: str = ""
    params: list[str] = field(default_factory=list)
    body: list[Any] = field(default_factory=list)


@dataclass
class ReturnStmt(Node):
    value: Any | None = None


@dataclass
class BreakStmt(Node):
    pass


@dataclass
class ContinueStmt(Node):
    pass


@dataclass
class ExprStmt(Node):
    expr: Any = None


# ---- Expressions ---------------------------------------------------------
@dataclass
class Literal(Node):
    value: Any = None


@dataclass
class NameExpr(Node):
    name: str = ""


@dataclass
class ListExpr(Node):
    elements: list[Any] = field(default_factory=list)


@dataclass
class BinaryExpr(Node):
    left: Any = None
    op: str = ""
    right: Any = None


@dataclass
class UnaryExpr(Node):
    op: str = ""
    operand: Any = None


@dataclass
class CallExpr(Node):
    callee: Any = None
    args: list[Any] = field(default_factory=list)


@dataclass
class IndexExpr(Node):
    obj: Any = None
    index: Any = None


@dataclass
class GetExpr(Node):
    obj: Any = None
    name: str = ""


@dataclass
class DictExpr(Node):
    # list of (key_expression, value_expression)
    entries: list = field(default_factory=list)


@dataclass
class StringInterp(Node):
    # parts are either literal strings or expression AST nodes
    parts: list = field(default_factory=list)


@dataclass
class TryStmt(Node):
    try_body: list = field(default_factory=list)
    catch_name: "str | None" = None
    catch_body: "list | None" = None
    finally_body: "list | None" = None


@dataclass
class DestructureStmt(Node):
    # pattern: ('name', name) for list element, ('dict', key, var) for dict entry
    pattern: Any = None
    value: Any = None


@dataclass
class MatchCase(Node):
    values: "list | None" = None
    body: list = field(default_factory=list)


@dataclass
class MatchStmt(Node):
    subject: Any = None
    cases: list = field(default_factory=list)
    default: "list | None" = None


@dataclass
class ClassDef(Node):
    name: str = ""
    body: list = field(default_factory=list)


@dataclass
class ImportStmt(Node):
    path: str = ""
    alias: "str | None" = None
    export_names: "list | None" = None
