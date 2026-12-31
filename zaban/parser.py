"""Recursive-descent parser for زبان (Zabān).

Grammar (simplified)::

    program      := statement*
    statement    := let | func | if | while | for | return
                  | break | continue | print | expression
    block        := '{' statement* '}'
    expression   := assignment
    assignment   := logic_or (('='|'+='|'-='|'*='|'/=') assignment)?
    logic_or     := logic_and (یا|or logic_and)*
    logic_and    := equality (اور|and equality)*
    equality     := comparison (('=='|'!=') comparison)*
    comparison   := range (('<'|'>'|'<='|'>=') range)*
    range        := term ('..' term)?
    term         := factor (('+'|'-') factor)*
    factor       := unary (('*'|'/'|'%') unary)*
    unary        := (نہیں|not|'-') unary | postfix
    postfix      := primary ( '(' args? ')' | '[' expr ']' | '.' IDENT )*
    primary      := NUMBER | STRING | سچ | جھوٹ | خالی | IDENT
                  | '(' expression ')' | '[' elements? ']'
"""

from __future__ import annotations

from . import ast_nodes as ast
from .errors import ZabaanParseError
from .tokens import TT, Token
from .lexer import tokenize


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    # -- token helpers ----------------------------------------------------
    def _cur(self) -> Token:
        return self.tokens[self.pos]

    def _peek(self, offset: int = 1) -> Token:
        j = self.pos + offset
        if j >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[j]

    def _check(self, type_: str) -> bool:
        return self._cur().type == type_

    def _check_any(self, *types: str) -> bool:
        return self._cur().type in types

    def _advance(self) -> Token:
        tok = self.tokens[self.pos]
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def _match(self, *types: str) -> Token | None:
        if self._cur().type in types:
            return self._advance()
        return None

    def _expect(self, type_: str, ur_what: str) -> Token:
        tok = self._cur()
        if tok.type != type_:
            raise ZabaanParseError(
                f"{ur_what} کی توقع تھی، لیکن «{tok.value if tok.value is not None else tok.type}» ملا",
                f"Expected {type_} but found {tok.type} ({tok.value!r})",
                tok.line,
                tok.col,
            )
        return self._advance()

    def _skip_terminators(self) -> None:
        while self._cur().type in (TT.NEWLINE, TT.SEMI):
            self._advance()

    def _at_boundary(self) -> bool:
        return self._cur().type in (TT.NEWLINE, TT.SEMI, TT.RBRACE, TT.EOF)

    def _expect_statement_end(self) -> None:
        if not self._at_boundary():
            tok = self._cur()
            raise ZabaanParseError(
                "بیان کے بعد نئی سطر، سیمی کالن «؛» یا «}» درکار تھا",
                f"Expected a newline, ';', or '}}' after the statement, "
                f"but found {tok.type} ({tok.value!r})",
                tok.line,
                tok.col,
            )

    # -- entry ------------------------------------------------------------
    def parse(self) -> ast.Program:
        program = ast.Program(line=1)
        self._skip_terminators()
        while not self._check(TT.EOF):
            program.statements.append(self._statement())
            self._expect_statement_end()
            self._skip_terminators()
        return program

    # -- statements -------------------------------------------------------
    def _statement(self):
        tok = self._cur()

        if self._match(TT.LET):
            return self._let_decl(tok.line)
        if self._match(TT.FUNC):
            return self._func_def(tok.line)
        if self._match(TT.IF):
            return self._if_stmt(tok.line)
        if self._match(TT.WHILE):
            return self._while_stmt(tok.line)
        if self._match(TT.FOR):
            return self._for_stmt(tok.line)
        if self._match(TT.RETURN):
            return self._return_stmt(tok.line)
        if self._match(TT.BREAK):
            return ast.BreakStmt(line=tok.line)
        if self._match(TT.CONTINUE):
            return ast.ContinueStmt(line=tok.line)
        if self._match(TT.PRINT):
            return self._print_stmt(tok.line)
        if self._match(TT.IMPORT):
            return self._import_stmt(tok.line)
        if self._match(TT.TRY):
            return self._try_stmt(tok.line)
        if self._match(TT.CLASS):
            return self._class_def(tok.line)

        if self._match(TT.MATCH):
            line = tok.line
            subject = self._expression()
            cases = []
            while True:
                self._skip_terminators()
                if self._match(TT.CASE):
                    line = self._cur().line
                    pattern = self._expression()
                    body = self._block()
                    cases.append(ast.MatchCase(values=[pattern], body=body))
                else:
                    break
            # Check for default case (ورنہ) after all cases
            self._skip_terminators()
            if self._match(TT.ELSE):
                default_body = self._block()
                return ast.MatchStmt(line=line, subject=subject, cases=cases, default=default_body)
            # No default → no extra body
            return ast.MatchStmt(line=line, subject=subject, cases=cases, default=None)

        expr = self._expression()
        # Assignment is both a statement and an expression; when it appears
        # at statement level keep the AST clean.
        if isinstance(expr, ast.Assign):
            return expr
        return ast.ExprStmt(line=expr.line, expr=expr)

    def _let_decl(self, line: int) -> ast.VarDecl:
        # Check for destructuring pattern (list or dict) first
        if self._match(TT.LBRACKET):
            # Parse list destructuring: [name1, name2, ...]
            pattern = []
            # consume the '['
            while not self._check(TT.RBRACKET):
                if not self._check(TT.IDENT):
                    raise ZabaanParseError(
                        "فہرست میں نام لازمی ہے",
                        "Name required in list destructuring",
                        line, self._cur().col,
                    )
                name = self._advance().value
                pattern.append(('name', name))
                if not self._match(TT.COMMA) and not self._check(TT.RBRACKET):
                    raise ZabaanParseError(
                        "فہرست میں نام علیحدہ ہونی چاہئیں",
                        "List destructuring requires comma-separated names",
                        line, self._cur().col,
                    )
            self._expect(TT.RBRACKET, "فہرست کے اختتام پر «]»")
            self._expect(TT.ASSIGN, "لازمی ہے")
            value = self._expression()
            return ast.DestructureStmt(line=line, pattern=pattern, value=value)
        if self._match(TT.LBRACE):
            # Parse dict destructuring: {key1: name1, key2: name2, ...}
            pattern = []
            while not self._check(TT.RBRACE):
                key_tok = self._expect(TT.IDENT, "کلید")
                self._expect(TT.COLON, "کلید کے بعد :")
                name = self._expect(TT.IDENT, "نام لازمی").value
                pattern.append(('dict', key_tok.value, name))
                if not self._match(TT.COMMA) and not self._check(TT.RBRACE):
                    raise ZabaanParseError(
                        "ڈکشنری میں کلید: نام پارے درکار ہیں",
                        "Dict destructuring requires key: name pairs",
                        line, self._cur().col,
                    )
            self._expect(TT.RBRACE, "ڈکشنری کے اختتام پر «}»")
            self._expect(TT.ASSIGN, "لازمی ہے")
            value = self._expression()
            return ast.DestructureStmt(line=line, pattern=pattern, value=value)
        # Normal variable declaration
        name_tok = self._expect(TT.IDENT, "«رکھو» کے بعد متغیر کا نام")
        value = None
        if self._match(TT.ASSIGN):
            value = self._expression()
        return ast.VarDecl(line=line, name=name_tok.value, value=value)

    def _func_def(self, line: int) -> ast.FuncDef:
        name_tok = self._expect(TT.IDENT, "«فنکشن» کے بعد فنکشن کا نام")
        self._expect(TT.LPAREN, "فنکشن کے نام کے بعد «(»")
        params: list[str] = []
        if not self._check(TT.RPAREN):
            p = self._expect(TT.IDENT, "پیرامیٹر کا نام")
            params.append(p.value)
            while self._match(TT.COMMA):
                if self._check(TT.RPAREN):
                    break
                p = self._expect(TT.IDENT, "کوما کے بعد پیرامیٹر کا نام")
                params.append(p.value)
        self._expect(TT.RPAREN, "پیرامیٹرز کے بعد «)»")
        body = self._block()
        return ast.FuncDef(line=line, name=name_tok.value, params=params, body=body)

    def _if_stmt(self, line: int) -> ast.IfStmt:
        condition = self._expression()
        then_body = self._block()
        else_body = self._parse_else_branch()
        return ast.IfStmt(
            line=line, condition=condition, then_body=then_body, else_body=else_body
        )

    def _parse_else_branch(self):
        """Parse ``ورنہ`` / else, allowing line breaks around it.

        If no else follows, the parser position is rewound to just after the
        then-block so the normal statement-boundary logic still runs.
        """
        save = self.pos
        self._skip_terminators()
        # elif chain may start without a bare «ورنہ»: «ورنہ_اگر» directly.
        if self._match(TT.ELIF):
            elif_tok = self.tokens[self.pos - 1]
            line = elif_tok.line
            condition = self._expression()
            then_body = self._block()
            else_body = self._parse_else_branch()
            elif_node = ast.IfStmt(
                line=line, condition=condition, then_body=then_body,
                else_body=else_body,
            )
            return [elif_node]
        if not self._match(TT.ELSE):
            self.pos = save
            return None
        # Allow a line break between «ورنہ» and the block / next keyword.
        self._skip_terminators()
        if self._match(TT.IF):
            return [self._if_stmt(line=self._cur().line)]
        # regular else → block
        return self._block()

    def _while_stmt(self, line: int) -> ast.WhileStmt:
        condition = self._expression()
        body = self._block()
        return ast.WhileStmt(line=line, condition=condition, body=body)

    def _for_stmt(self, line: int) -> ast.ForStmt:
        if self._check(TT.LPAREN):
            # indexed form: ہر (i، قدر) میں iterable
            self._advance()  # (
            i_tok = self._expect(TT.IDENT, "پہلا نام (i)")
            self._expect(TT.COMMA, "دوسرے نام کے بعد ،")
            idx_tok = self._expect(TT.IDENT, "دوسرا نام (قدر)")
            self._expect(TT.RPAREN, "ایڈیکسڈ نامزوں کے بعد «)»")
            self._expect(TT.IN, "«میں» (in)")
            iterable = self._expression()
            body = self._block()
            return ast.ForStmt(
                line=line, var_name=i_tok.value, iterable=iterable,
                body=body, indexed=True, name2=idx_tok.value,
            )
        var_tok = self._expect(TT.IDENT, "«ہر» کے بعد متغیر کا نام")
        self._expect(TT.IN, "متغیر کے بعد «میں» (in)")
        iterable = self._expression()
        body = self._block()
        return ast.ForStmt(
            line=line, var_name=var_tok.value, iterable=iterable, body=body
        )

    def _class_def(self, line: int) -> ast.ClassDef:
        name_tok = self._expect(TT.IDENT, "«کلاس» کے بعد کلاس کا نام")
        body = self._block()
        return ast.ClassDef(line=line, name=name_tok.value, body=body)

    def _return_stmt(self, line: int) -> ast.ReturnStmt:
        value = None
        if not self._at_boundary():
            value = self._expression()
        return ast.ReturnStmt(line=line, value=value)

    def _print_stmt(self, line: int) -> ast.PrintStmt:
        values = []
        if not self._at_boundary():
            values.append(self._expression())
            while self._match(TT.COMMA):
                if self._at_boundary():
                    break
                values.append(self._expression())
        return ast.PrintStmt(line=line, values=values)

    def _import_stmt(self, line: int) -> ast.ImportStmt:
        path_tok = self._expect(TT.STRING, "«درآمد» کے بعد فائل کا نام (متن)")
        alias = None
        export_names = None
        if self._match(TT.AS):
            if self._check(TT.LBRACKET):
                # Explicit export list: درآمد "x.zb" بطور [a, b]
                self._advance()  # [
                export_names = []
                while not self._check(TT.RBRACKET):
                    name = self._expect(TT.IDENT, "برآمد میں نام")
                    export_names.append(name.value)
                    if not self._match(TT.COMMA) and not self._check(TT.RBRACKET):
                        raise ZabaanParseError(
                            "برآمد میں نام علیحدہ ہونی چاہئیں",
                            "Export list requires comma-separated names",
                            line, self._cur().col,
                        )
                self._expect(TT.RBRACKET, "برآمد کے اختتام پر «]»")
            else:
                alias_tok = self._expect(TT.IDENT, "«بطور» کے بعد ماڈیول کا نام")
                alias = alias_tok.value
        return ast.ImportStmt(
            line=line, path=path_tok.value, alias=alias, export_names=export_names
        )

    def _try_stmt(self, line: int) -> ast.TryStmt:
        try_body = self._block()

        catch_name = None
        catch_body = None
        finally_body = None

        # Look for «پکڑو» / catch, allowing a line break after the try block.
        save = self.pos
        self._skip_terminators()
        if self._match(TT.CATCH):
            if self._check(TT.IDENT):
                catch_name = self._advance().value
            self._skip_terminators()
            catch_body = self._block()

            # Optional «آخرکار» / finally after the catch block.
            save2 = self.pos
            self._skip_terminators()
            if self._match(TT.FINALLY):
                self._skip_terminators()
                finally_body = self._block()
            else:
                self.pos = save2
        else:
            self.pos = save
            # try/finally without catch is also valid.
            save3 = self.pos
            self._skip_terminators()
            if self._match(TT.FINALLY):
                self._skip_terminators()
                finally_body = self._block()
            else:
                self.pos = save3

        if catch_body is None and finally_body is None:
            tok = self._cur()
            raise ZabaanParseError(
                "«کوشش» کے بعد «پکڑو» (catch) یا «آخرکار» (finally) درکار ہے",
                "A try block must be followed by catch or finally",
                tok.line,
                tok.col,
            )

        return ast.TryStmt(
            line=line,
            try_body=try_body,
            catch_name=catch_name,
            catch_body=catch_body,
            finally_body=finally_body,
        )

    def _block(self) -> list:
        open_tok = self._expect(TT.LBRACE, "یہاں «{» سے بلاک شروع ہونا چاہیے")
        body: list = []
        self._skip_terminators()
        while not self._check(TT.RBRACE) and not self._check(TT.EOF):
            stmt = self._statement()
            body.append(stmt)
            self._expect_statement_end()
            self._skip_terminators()
        if self._check(TT.EOF):
            raise ZabaanParseError(
                "بلاک یہاں شروع ہوا تھا مگر اس کا اختتامی «}» نہیں ملا",
                "Unclosed block: expected '}' before end of input",
                open_tok.line,
                open_tok.col,
            )
        self._expect(TT.RBRACE, "بلاک کے اختتام پر «}»")
        return body

    # -- expressions ------------------------------------------------------
    def _expression(self):
        return self._assignment()

    _ASSIGN_OPS = {
        TT.ASSIGN: "=",
        TT.PLUS_ASSIGN: "+=",
        TT.MINUS_ASSIGN: "-=",
        TT.STAR_ASSIGN: "*=",
        TT.SLASH_ASSIGN: "/=",
    }

    def _assignment(self):
        target = self._or()
        tok = self._cur()
        if tok.type in self._ASSIGN_OPS:
            op = self._ASSIGN_OPS[tok.type]
            self._advance()
            value = self._assignment()  # right-associative
            if not isinstance(target, (ast.NameExpr, ast.IndexExpr, ast.GetExpr)):
                raise ZabaanParseError(
                    "اس طرف متغیر، فہرست کا خانہ، یا خاصیت ہونی چاہیے",
                    "Invalid assignment target; expected a variable, index, or property",
                    tok.line,
                    tok.col,
                )
            return ast.Assign(line=tok.line, target=target, value=value, op=op)
        return target

    def _or(self):
        node = self._and()
        while self._match(TT.OR):
            op_tok = self.tokens[self.pos - 1]
            right = self._and()
            node = ast.BinaryExpr(line=op_tok.line, left=node, op="or", right=right)
        return node

    def _and(self):
        node = self._equality()
        while self._match(TT.AND):
            op_tok = self.tokens[self.pos - 1]
            right = self._equality()
            node = ast.BinaryExpr(line=op_tok.line, left=node, op="and", right=right)
        return node

    def _equality(self):
        node = self._comparison()
        while self._check_any(TT.EQ, TT.NEQ):
            op_tok = self._advance()
            right = self._comparison()
            op = "==" if op_tok.type == TT.EQ else "!="
            node = ast.BinaryExpr(line=op_tok.line, left=node, op=op, right=right)
        return node

    def _comparison(self):
        node = self._range()
        while self._check_any(TT.LT, TT.GT, TT.LTE, TT.GTE, TT.IN):
            op_tok = self._advance()
            right = self._range()
            if op_tok.type == TT.IN:
                op = "in"
            else:
                op = {TT.LT: "<", TT.GT: ">", TT.LTE: "<=", TT.GTE: ">="}[op_tok.type]
            node = ast.BinaryExpr(line=op_tok.line, left=node, op=op, right=right)
        return node

    def _range(self):
        node = self._term()
        if self._match(TT.RANGE):
            op_tok = self.tokens[self.pos - 1]
            right = self._term()
            node = ast.BinaryExpr(line=op_tok.line, left=node, op="..", right=right)
        return node

    def _term(self):
        node = self._factor()
        while self._check_any(TT.PLUS, TT.MINUS):
            op_tok = self._advance()
            right = self._factor()
            op = "+" if op_tok.type == TT.PLUS else "-"
            node = ast.BinaryExpr(line=op_tok.line, left=node, op=op, right=right)
        return node

    def _factor(self):
        node = self._unary()
        while self._check_any(TT.STAR, TT.SLASH, TT.PERCENT):
            op_tok = self._advance()
            right = self._unary()
            op = {TT.STAR: "*", TT.SLASH: "/", TT.PERCENT: "%"}[op_tok.type]
            node = ast.BinaryExpr(line=op_tok.line, left=node, op=op, right=right)
        return node

    def _unary(self):
        if self._check(TT.NOT):
            tok = self._advance()
            return ast.UnaryExpr(line=tok.line, op="not", operand=self._unary())
        if self._check(TT.MINUS):
            tok = self._advance()
            return ast.UnaryExpr(line=tok.line, op="-", operand=self._unary())
        return self._postfix()

    def _postfix(self):
        node = self._primary()
        while True:
            if self._match(TT.LPAREN):
                node = self._finish_call(node)
            elif self._match(TT.LBRACKET):
                bracket = self.tokens[self.pos - 1]
                index = self._expression()
                self._expect(TT.RBRACKET, "فہرست کے انڈیکس کے بعد «]»")
                node = ast.IndexExpr(line=bracket.line, obj=node, index=index)
            elif self._match(TT.DOT):
                dot = self.tokens[self.pos - 1]
                name = self._expect(TT.IDENT, "«.» کے بعد خاصیت/طریقے کا نام")
                node = ast.GetExpr(line=dot.line, obj=node, name=name.value)
            else:
                break
        return node

    def _finish_call(self, callee):
        paren = self.tokens[self.pos - 1]
        args = []
        if not self._check(TT.RPAREN):
            args.append(self._expression())
            while self._match(TT.COMMA):
                if self._check(TT.RPAREN):
                    break
                args.append(self._expression())
        self._expect(TT.RPAREN, "دلائل کے بعد «)»")
        return ast.CallExpr(line=paren.line, callee=callee, args=args)

    def _primary(self):
        tok = self._cur()

        if tok.type == TT.NUMBER:
            self._advance()
            return ast.Literal(line=tok.line, value=tok.value)
        if tok.type == TT.STRING:
            self._advance()
            return ast.Literal(line=tok.line, value=tok.value)
        if tok.type == TT.FSTRING:
            self._advance()
            return self._build_interp(tok)
        if tok.type == TT.TRUE:
            self._advance()
            return ast.Literal(line=tok.line, value=True)
        if tok.type == TT.FALSE:
            self._advance()
            return ast.Literal(line=tok.line, value=False)
        if tok.type == TT.NULL:
            self._advance()
            return ast.Literal(line=tok.line, value=None)
        if tok.type == TT.IDENT:
            self._advance()
            return ast.NameExpr(line=tok.line, name=tok.value)
        if tok.type == TT.LPAREN:
            self._advance()
            expr = self._expression()
            self._expect(TT.RPAREN, "اظہار کے بعد «)»")
            return expr
        if tok.type == TT.LBRACKET:
            return self._list_literal(tok.line)
        if tok.type == TT.LBRACE:
            return self._dict_literal(tok.line)

        raise ZabaanParseError(
            f"یہاں اظہار (عدد، متن، نام، یا «(») ہونا چاہیے تھا، لیکن «{tok.value if tok.value is not None else tok.type}» ملا",
            f"Expected an expression but found {tok.type} ({tok.value!r})",
            tok.line,
            tok.col,
        )

    def _build_interp(self, tok: Token) -> ast.StringInterp:
        parts = []
        for kind, value in tok.value:
            if kind == "t":
                parts.append(value)
            else:
                sub = Parser(tokenize(value))
                parts.append(sub._expression())
        return ast.StringInterp(line=tok.line, parts=parts)

    def _dict_key(self):
        # Computed key: [expression]
        if self._match(TT.LBRACKET):
            key = self._expression()
            self._expect(TT.RBRACKET, "حسابی کلید کے بعد «]»")
            return key
        # Object-literal style: a bare identifier followed by ':' is its name.
        if self._check(TT.IDENT) and self._peek(1).type == TT.COLON:
            tok = self._advance()
            return ast.Literal(line=tok.line, value=tok.value)
        return self._expression()

    def _dict_literal(self, line: int) -> ast.DictExpr:
        self._advance()  # {
        entries = []
        self._skip_terminators()
        while not self._check(TT.RBRACE) and not self._check(TT.EOF):
            key = self._dict_key()
            self._expect(TT.COLON, "ڈکشنری کی کلید کے بعد «:»")
            value = self._expression()
            entries.append((key, value))

            # Entries may be separated by commas and/or newlines.
            self._skip_terminators()
            if self._match(TT.COMMA):
                self._skip_terminators()

        if self._check(TT.EOF):
            raise ZabaanParseError(
                "ڈکشنری یہاں شروع ہوئی تھی مگر اختتامی «}» نہیں ملا",
                "Unclosed dictionary literal: expected '}'",
                line,
            )
        self._expect(TT.RBRACE, "ڈکشنری کے بعد «}»")
        return ast.DictExpr(line=line, entries=entries)

    def _list_literal(self, line: int) -> ast.ListExpr:
        self._advance()  # [
        elements = []
        if not self._check(TT.RBRACKET):
            elements.append(self._expression())
            while self._match(TT.COMMA):
                if self._check(TT.RBRACKET):
                    break
                elements.append(self._expression())
        self._expect(TT.RBRACKET, "فہرست کے بعد «]»")
        return ast.ListExpr(line=line, elements=elements)


def parse_tokens(tokens: list[Token]) -> ast.Program:
    return Parser(tokens).parse()


def parse_source(source: str) -> ast.Program:
    return parse_tokens(tokenize(source))
