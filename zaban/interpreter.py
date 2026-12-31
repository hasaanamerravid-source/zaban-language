"""Tree-walking interpreter for زبان (Zabān)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from . import ast_nodes as ast
from .builtins import get_member, install_builtins
from .errors import (
    BreakSignal,
    ContinueSignal,
    ReturnSignal,
    ZabaanRuntimeError,
    ZabaanThrow,
)
from .parser import parse_source
from .urdu import fold_word
from .values import (
    BuiltinFunction,
    ClassValue,
    Environment,
    UserFunction,
    ZDict,
    as_int,
    display_value,
    is_integer,
    is_number,
    is_truthy,
    type_name,
    values_equal,
)


def _default_input(prompt: str = "") -> str:
    try:
        return input(prompt)
    except EOFError:
        return ""


class Interpreter:
    def __init__(
        self,
        output: Callable[[str], None] | None = None,
        input_fn: Callable[[str], str] | None = None,
    ):
        self.output = output or print
        self.input_fn = input_fn or _default_input
        # Built-ins live in their own scope so module environments can share
        # exactly the standard library without inheriting main-program globals.
        self.builtins_env = Environment()
        install_builtins(self.builtins_env)
        self.global_env = Environment(parent=self.builtins_env)
        # Module system state.
        self.module_cache: dict[str, ZDict] = {}
        self._loading_modules: set[str] = set()
        self.current_file: str | None = None

    # ------------------------------------------------------------------ run
    def run(self, source: str):
        program = parse_source(source)
        return self.execute(program)

    def execute(self, program: ast.Program):
        return self._execute_top_level(program, self.global_env)

    def _execute_top_level(self, program: ast.Program, env: Environment):
        try:
            for stmt in program.statements:
                self._exec_stmt(stmt, env)
        except ReturnSignal:
            raise ZabaanRuntimeError(
                "«واپس» (return) صرف فنکشن کے اندر استعمال ہو سکتا ہے",
                "A return statement outside of a function",
            )
        except BreakSignal:
            raise ZabaanRuntimeError(
                "«توڑو» (break) صرف لوپ کے اندر استعمال ہو سکتا ہے",
                "A break statement outside of a loop",
            )
        except ContinueSignal:
            raise ZabaanRuntimeError(
                "«چھوڑو» (continue) صرف لوپ کے اندر استعمال ہو سکتا ہے",
                "A continue statement outside of a loop",
            )
        except ZabaanThrow as thrown:
            value = thrown.value
            if isinstance(value, ZDict) and value.has("پیغام"):
                message = value.get("پیغام")
            else:
                message = display_value(value)
            raise ZabaanRuntimeError(
                f"پھینکی گئی غلطی پکڑی نہیں گئی: {message}",
                f"Uncaught throw: {message}",
            )
        return env

    # ------------------------------------------------------------- statements
    def _exec_statements(self, statements: list, env: Environment) -> None:
        for stmt in statements:
            self._exec_stmt(stmt, env)

    def _exec_block(self, statements: list, parent: Environment) -> None:
        env = Environment(parent=parent)
        self._exec_statements(statements, env)

    def _exec_stmt(self, stmt, env: Environment) -> None:
        if isinstance(stmt, ast.VarDecl):
            value = self._eval(stmt.value, env) if stmt.value is not None else None
            env.define(stmt.name, value)
            return

        if isinstance(stmt, ast.DestructureStmt):
            value = self._eval(stmt.value, env)
            if isinstance(value, (dict, ZDict)):
                for entry in stmt.pattern:
                    # entry is ('dict', key, var)
                    key, var = entry[1], entry[2]
                    if key in value:
                        if isinstance(value, ZDict):
                            env.define(var, value.get(key))
                        else:
                            env.define(var, value[key])
                    else:
                        raise ZabaanRuntimeError(
                            f"کلید «{key}» موجود نہیں ہے",
                            f"Key {key!r} not found in destructuring target",
                            stmt.line,
                        )
            elif isinstance(value, (list, tuple)):
                for i, entry in enumerate(stmt.pattern):
                    if entry[0] == "name":
                        var = entry[1]
                        if i < len(value):
                            env.define(var, value[i])
                        else:
                            raise ZabaanRuntimeError(
                                f"دوردری تھا: صرف {i} عناصر موجود ہیں لیکن {len(stmt.pattern)} نام",
                                f"Destructuring had {len(stmt.pattern)} names but the list has only {i} items",
                                stmt.line,
                            )
            else:
                raise ZabaanRuntimeError(
                    "دوردری لیے ایک فہرست یا ڈکشنری چاہیے",
                    "Destructuring requires a list or dict on the right",
                    stmt.line,
                )
            return

        if isinstance(stmt, ast.MatchStmt):
            subject = self._eval(stmt.subject, env)
            matched = False
            for case in stmt.cases:
                for pat_node in case.values:
                    pat_val = self._eval(pat_node, env)
                    if values_equal(subject, pat_val):
                        self._exec_block(case.body, env)
                        matched = True
                        break
                if matched:
                    break
            if not matched and stmt.default is not None:
                self._exec_block(stmt.default, env)
            return

        if isinstance(stmt, ast.Assign):
            self._exec_assign(stmt, env)
            return

        if isinstance(stmt, ast.PrintStmt):
            parts = [display_value(self._eval(v, env)) for v in stmt.values]
            self.output(" ".join(parts))
            return

        if isinstance(stmt, ast.IfStmt):
            if is_truthy(self._eval(stmt.condition, env)):
                self._exec_block(stmt.then_body, env)
            elif stmt.else_body is not None:
                self._exec_block(stmt.else_body, env)
            return

        if isinstance(stmt, ast.WhileStmt):
            while is_truthy(self._eval(stmt.condition, env)):
                try:
                    self._exec_block(stmt.body, env)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
            return

        if isinstance(stmt, ast.ForStmt):
            iterable = self._eval(stmt.iterable, env)
            items = self._as_iterable(iterable, stmt.line)
            for i, item in enumerate(items):
                loop_env = Environment(parent=env)
                loop_env.define(stmt.var_name, item)
                if stmt.indexed and stmt.name2 is not None:
                    loop_env.define(stmt.name2, i)
                try:
                    self._exec_block(stmt.body, loop_env)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
            return

        if isinstance(stmt, ast.FuncDef):
            fn = UserFunction(
                name=stmt.name,
                params=stmt.params,
                body=stmt.body,
                closure=env,
                line=stmt.line,
            )
            env.define(stmt.name, fn)
            return

        if isinstance(stmt, ast.ReturnStmt):
            value = self._eval(stmt.value, env) if stmt.value is not None else None
            raise ReturnSignal(value)

        if isinstance(stmt, ast.BreakStmt):
            raise BreakSignal()

        if isinstance(stmt, ast.ContinueStmt):
            raise ContinueSignal()

        if isinstance(stmt, ast.TryStmt):
            self._exec_try(stmt, env)
            return

        if isinstance(stmt, ast.ImportStmt):
            self._exec_import(stmt, env)
            return

        if isinstance(stmt, ast.ExprStmt):
            self._eval(stmt.expr, env)
            return

        if isinstance(stmt, ast.ClassDef):
            self._exec_class(stmt, env)
            return

        raise ZabaanRuntimeError(
            f"نامعلوم بیان کی قسم: {type(stmt).__name__}",
            f"Unknown statement node {type(stmt).__name__}",
            getattr(stmt, "line", None),
        )

    def _exec_class(self, stmt: ast.ClassDef, env: Environment) -> None:
        """Execute a `کلاس` block.

        Only variable declarations (class fields) and function definitions
        (methods) are allowed in a class body.  Instances are ZDicts that
        carry the field defaults; inside a method, `یہ` (this) refers to
        the instance.
        """
        class_env = Environment(parent=env)
        fields: dict[str, Any] = {}
        methods: dict[str, UserFunction] = {}
        for s in stmt.body:
            if isinstance(s, ast.VarDecl):
                value = self._eval(s.value, class_env) if s.value is not None else None
                class_env.define(s.name, value)
                fields[s.name] = value
            elif isinstance(s, ast.FuncDef):
                fn = UserFunction(
                    name=s.name,
                    params=s.params,
                    body=s.body,
                    closure=class_env,
                    line=s.line,
                )
                class_env.define(s.name, fn)
                methods[s.name] = fn
            else:
                raise ZabaanRuntimeError(
                    "کلاس کی بلاک میں صرف رکھو اور فنکشن تعریف کیے جا سکتے ہیں",
                    "A class body may only contain variable declarations and function definitions",
                    stmt.line,
                )
        class_value = ClassValue(
            name=stmt.name, fields=fields, methods=methods, line=stmt.line
        )
        env.define(stmt.name, class_value)

    def _instantiate_class(self, class_value: ClassValue) -> ZDict:
        """Create an instance (a ZDict) from a ClassValue."""
        instance = ZDict()
        for k, v in class_value.fields.items():
            instance.set(k, v)
        for mname, fn in class_value.methods.items():
            # Bind `یہ` to the instance inside the method's closure.
            m_env = Environment(parent=fn.closure)
            m_env.define(fold_word("یہ"), instance)
            bound = UserFunction(
                name=fn.name,
                params=fn.params,
                body=fn.body,
                closure=m_env,
            )
            instance.set(mname, bound)
        return instance

    def _exec_assign(self, stmt: ast.Assign, env: Environment) -> None:
        target = stmt.target
        op = stmt.op

        # Compound assignment: read current value once, then write back.
        if op != "=":
            if isinstance(target, ast.NameExpr):
                current = env.get(target.name)
            elif isinstance(target, ast.IndexExpr):
                obj = self._eval(target.obj, env)
                idx = self._eval(target.index, env)
                current = self._index_get(obj, idx, stmt.line)
            elif isinstance(target, ast.GetExpr):
                obj = self._eval(target.obj, env)
                current = self._get_property(obj, target.name, stmt.line)
            else:  # pragma: no cover - parser prevents this
                raise ZabaanRuntimeError("غلط تفویض کا ہدف", "Invalid assignment target", stmt.line)

            right = self._eval(stmt.value, env)
            new_value = self._apply_binary(op[:-1], current, right, stmt.line)
        else:
            new_value = self._eval(stmt.value, env)

        if isinstance(target, ast.NameExpr):
            env.set(target.name, new_value)
        elif isinstance(target, ast.IndexExpr):
            obj = self._eval(target.obj, env)
            idx = self._eval(target.index, env)
            self._index_set(obj, idx, new_value, stmt.line)
        elif isinstance(target, ast.GetExpr):
            obj = self._eval(target.obj, env)
            if isinstance(obj, ZDict):
                obj.set(target.name, new_value)
            else:
                raise ZabaanRuntimeError(
                    "صرف ڈکشنری کی خاصیت (property) کو براہِ راست تفویض کیا جا سکتا ہے",
                    "Property assignment is only supported on dictionaries",
                    stmt.line,
                )
        return new_value

    # ------------------------------------------------------------- properties
    def _get_property(self, obj, name: str, line: int):
        # Dictionary data keys take precedence over built-in methods.
        if isinstance(obj, ZDict) and obj.has(name):
            return obj.get(name)
        return get_member(self, obj, name, line)

    # ------------------------------------------------------------- exceptions
    def _error_value(self, ex: Exception) -> ZDict:
        if isinstance(ex, ZabaanThrow):
            value = ex.value
            if isinstance(value, ZDict):
                return value
            return ZDict([
                ("قسم", "throw"),
                ("پیغام", display_value(value)),
                ("قدر", value),
            ])
        assert isinstance(ex, ZabaanRuntimeError)
        return ZDict([
            ("قسم", "runtime"),
            ("پیغام", ex.ur),
            ("انگریزی", ex.en or ""),
            ("سطر", ex.line or 0),
            ("کالم", ex.col or 0),
        ])

    def _exec_try(self, stmt: ast.TryStmt, env: Environment) -> None:
        try:
            try:
                self._exec_block(stmt.try_body, env)
            except (ZabaanRuntimeError, ZabaanThrow) as ex:
                if stmt.catch_body is None:
                    raise
                catch_env = Environment(parent=env)
                if stmt.catch_name:
                    catch_env.define(stmt.catch_name, self._error_value(ex))
                self._exec_statements(stmt.catch_body, catch_env)
        finally:
            if stmt.finally_body is not None:
                self._exec_block(stmt.finally_body, env)

    # ------------------------------------------------------------- modules
    def _resolve_module_path(self, raw: str) -> Path:
        path = Path(raw)
        candidates: list[Path] = []
        if path.is_absolute():
            candidates.append(path)
        else:
            if self.current_file:
                candidates.append(Path(self.current_file).parent / path)
            candidates.append(Path.cwd() / path)

        # Allow omitting the .zb extension.
        expanded: list[Path] = []
        for c in candidates:
            expanded.append(c)
            if c.suffix == "":
                expanded.append(c.with_suffix(".zb"))

        for c in expanded:
            if c.is_file():
                return c.resolve()

        searched = ", ".join(str(c) for c in expanded[:4])
        raise ZabaanRuntimeError(
            f"ماڈیول فائل نہیں ملی: «{raw}»",
            f"Cannot find module {raw!r}; looked in: {searched}",
        )

    def _load_module(self, raw_path: str, line: int) -> ZDict:
        resolved = self._resolve_module_path(raw_path)
        key = str(resolved)
        if key in self.module_cache:
            return self.module_cache[key]
        if key in self._loading_modules:
            raise ZabaanRuntimeError(
                f"گردشی درآمد: ماڈیول «{raw_path}» اپ لوڈ ہو رہا ہے",
                f"Circular import of module {raw_path!r}",
                line,
            )

        self._loading_modules.add(key)
        try:
            try:
                source = resolved.read_text(encoding="utf-8")
            except OSError as err:
                raise ZabaanRuntimeError(
                    f"ماڈیول پڑھنے میں ناکامی: «{raw_path}»",
                    f"Could not read module {raw_path!r}: {err}",
                    line,
                )

            program = parse_source(source)
            module_env = Environment(parent=self.builtins_env)
            previous_file = self.current_file
            self.current_file = key
            try:
                self._execute_top_level(program, module_env)
            finally:
                self.current_file = previous_file

            namespace = ZDict()
            for name, value in module_env.vars.items():
                namespace.set(name, value)
            self.module_cache[key] = namespace
            return namespace
        finally:
            self._loading_modules.discard(key)

    def _exec_import(self, stmt: ast.ImportStmt, env: Environment) -> None:
        namespace = self._load_module(stmt.path, stmt.line)
        if stmt.alias:
            env.define(stmt.alias, namespace)
        elif stmt.export_names is not None:
            # Explicit export list: only the listed names become visible.
            for name in stmt.export_names:
                if namespace.has(name):
                    env.define(name, namespace.get(name))
        else:
            for name in namespace.keys():
                env.define(name, namespace.get(name))

    # ------------------------------------------------------------- evaluation
    def _eval(self, node, env: Environment):
        if isinstance(node, ast.Literal):
            return node.value

        if isinstance(node, ast.NameExpr):
            return env.get(node.name)

        if isinstance(node, ast.Assign):
            return self._exec_assign(node, env)

        if isinstance(node, ast.ListExpr):
            return [self._eval(e, env) for e in node.elements]

        if isinstance(node, ast.DictExpr):
            result = ZDict()
            for key_node, value_node in node.entries:
                key = self._eval(key_node, env)
                value = self._eval(value_node, env)
                result.set(key, value)
            return result

        if isinstance(node, ast.StringInterp):
            out = []
            for part in node.parts:
                if isinstance(part, str):
                    out.append(part)
                else:
                    out.append(display_value(self._eval(part, env)))
            return "".join(out)

        if isinstance(node, ast.UnaryExpr):
            value = self._eval(node.operand, env)
            if node.op == "not":
                return not is_truthy(value)
            if node.op == "-":
                if not is_number(value):
                    raise ZabaanRuntimeError(
                        f"منفی صرف عدد پر لگ سکتا ہے، ملا {type_name(value)}",
                        f"Unary - expects a number, got {type_name(value)}",
                        node.line,
                    )
                return -value
            raise ZabaanRuntimeError(f"نامعلوم یک طرفہ عمل {node.op}", f"Unknown unary op {node.op}", node.line)

        if isinstance(node, ast.BinaryExpr):
            return self._eval_binary(node, env)

        if isinstance(node, ast.CallExpr):
            return self._eval_call(node, env)

        if isinstance(node, ast.IndexExpr):
            obj = self._eval(node.obj, env)
            idx = self._eval(node.index, env)
            return self._index_get(obj, idx, node.line)

        if isinstance(node, ast.GetExpr):
            obj = self._eval(node.obj, env)
            return self._get_property(obj, node.name, node.line)

        raise ZabaanRuntimeError(
            f"نامعلوم اظہار کی قسم: {type(node).__name__}",
            f"Unknown expression node {type(node).__name__}",
            getattr(node, "line", None),
        )

    def _eval_binary(self, node: ast.BinaryExpr, env: Environment):
        # Short-circuit logical operators.
        if node.op == "and":
            left = self._eval(node.left, env)
            if not is_truthy(left):
                return left
            return self._eval(node.right, env)

        if node.op == "or":
            left = self._eval(node.left, env)
            if is_truthy(left):
                return left
            return self._eval(node.right, env)

        left = self._eval(node.left, env)
        right = self._eval(node.right, env)
        return self._apply_binary(node.op, left, right, node.line)

    def _eval_call(self, node: ast.CallExpr, env: Environment):
        callee = self._eval(node.callee, env)
        args = [self._eval(a, env) for a in node.args]

        if isinstance(callee, ClassValue):
            # Calling a class name creates an instance.
            return self._instantiate_class(callee)

        if isinstance(callee, UserFunction):
            if len(args) != len(callee.params):
                raise ZabaanRuntimeError(
                    f"فنکشن «{callee.name}» کو {len(callee.params)} دلائل درکار ہیں، "
                    f"لیکن {len(args)} دیے گئے",
                    f"{callee.name}() expects {len(callee.params)} arguments, got {len(args)}",
                    node.line,
                )
            call_env = Environment(parent=callee.closure)
            for param, arg in zip(callee.params, args):
                call_env.define(param, arg)
            try:
                self._exec_block(callee.body, call_env)
            except ReturnSignal as ret:
                return ret.value
            return None

        if isinstance(callee, BuiltinFunction):
            self._check_builtin_arity(callee, len(args), node.line)
            try:
                return callee.fn(self, args)
            except ZabaanRuntimeError as err:
                if err.line is None:
                    err.line = node.line
                raise

        raise ZabaanRuntimeError(
            f"صرف فنکشن کو «()» سے چلایا جا سکتا ہے، یہ {type_name(callee)} ہے",
            f"Attempted to call a non-function value of type {type_name(callee)}",
            node.line,
        )

    # ------------------------------------------------------------- operators
    def _apply_binary(self, op: str, left, right, line: int):
        if op == "+":
            if isinstance(left, str) or isinstance(right, str):
                return display_value(left) + display_value(right)
            if isinstance(left, list) and isinstance(right, list):
                return left + right
            if is_number(left) and is_number(right):
                return left + right
            raise ZabaanRuntimeError(
                f"«+» اعداد، متن، یا فہرستوں پر چلتا ہے، نہ کہ {type_name(left)} اور {type_name(right)}",
                f"Unsupported + for {type_name(left)} and {type_name(right)}",
                line,
            )

        if op == "-":
            self._require_numbers(op, left, right, line)
            return left - right

        if op == "*":
            if is_number(left) and is_number(right):
                return left * right
            if isinstance(left, str) and is_integer(right):
                return left * int(right)
            if isinstance(right, str) and is_integer(left):
                return right * int(left)
            if isinstance(left, list) and is_integer(right):
                return left * int(right)
            if isinstance(right, list) and is_integer(left):
                return right * int(left)
            raise ZabaanRuntimeError(
                f"«*» اعداد کو ضرب دیتا ہے، یا متن/فہرست کو دہراتا ہے",
                f"Unsupported * for {type_name(left)} and {type_name(right)}",
                line,
            )

        if op == "/":
            self._require_numbers(op, left, right, line)
            if right == 0:
                raise ZabaanRuntimeError(
                    "صفر سے تقسیم نہیں کی جا سکتی", "Division by zero", line
                )
            if isinstance(left, int) and isinstance(right, int) and left % right == 0:
                return left // right
            return left / right

        if op == "%":
            self._require_numbers(op, left, right, line)
            if right == 0:
                raise ZabaanRuntimeError(
                    "صفر پر ماڈیولو نہیں ہو سکتا", "Modulo by zero", line
                )
            return left % right

        if op == "==":
            return values_equal(left, right)
        if op == "!=":
            return not values_equal(left, right)

        if op in ("<", ">", "<=", ">="):
            if is_number(left) and is_number(right):
                pass
            elif isinstance(left, str) and isinstance(right, str):
                pass
            else:
                raise ZabaanRuntimeError(
                    f"موازنہ «{op}» صرف دو اعداد یا دو متن کے درمیان ہو سکتا ہے",
                    f"Cannot compare {type_name(left)} and {type_name(right)} with {op}",
                    line,
                )
            return {
                "<": left < right,
                ">": left > right,
                "<=": left <= right,
                ">=": left >= right,
            }[op]

        if op == "..":
            a = as_int(left, "حد کی ابتدا")
            b = as_int(right, "حد کی انتہا")
            return list(range(a, b + 1))  # inclusive on both ends

        if op == "in":
            return self._membership(left, right, line)

        raise ZabaanRuntimeError(f"نامعلوم عمل «{op}»", f"Unknown operator {op!r}", line)

    def _require_numbers(self, op, left, right, line):
        if not (is_number(left) and is_number(right)):
            raise ZabaanRuntimeError(
                f"عمل «{op}» کے لیے دونوں اعداد ہونے چاہییں، ملا {type_name(left)} اور {type_name(right)}",
                f"Operator {op} requires numbers, got {type_name(left)} and {type_name(right)}",
                line,
            )

    def _membership(self, needle, container, line):
        if isinstance(container, list):
            return any(values_equal(needle, item) for item in container)
        if isinstance(container, ZDict):
            return container.has(needle)
        if isinstance(container, str):
            if not isinstance(needle, str):
                raise ZabaanRuntimeError(
                    "متن میں صرف ایک متن (substring) تلاش کیا جا سکتا ہے",
                    "The left side of «میں/in» for a string must be a string",
                    line,
                )
            return needle in container
        raise ZabaanRuntimeError(
            "«میں» (in) کا دایاں طرف فہرست، ڈکشنری یا متن ہونا چاہیے",
            "Membership «in» requires a list, dict or string on the right",
            line,
        )

    # ------------------------------------------------------------- indexing
    def _index_key(self, idx, length: int, line: int) -> int:
        k = as_int(idx, "انڈیکس")
        if k < -length or k >= length:
            raise ZabaanRuntimeError(
                f"انڈیکس {k} حد سے باہر ہے (طول {length})",
                f"Index {k} out of range for length {length}",
                line,
            )
        return k

    def _index_get(self, obj, idx, line: int):
        if isinstance(obj, list):
            k = self._index_key(idx, len(obj), line)
            return obj[k]
        if isinstance(obj, str):
            k = self._index_key(idx, len(obj), line)
            return obj[k]
        if isinstance(obj, ZDict):
            try:
                return obj.get(idx)
            except KeyError:
                raise ZabaanRuntimeError(
                    f"ڈکشنری میں کلید «{display_value(idx)}» موجود نہیں",
                    f"Key {idx!r} not found in dictionary",
                    line,
                )
        raise ZabaanRuntimeError(
            f"انڈیکس «[]» صرف فہرست، ڈکشنری یا متن پر لگ سکتا ہے، یہ {type_name(obj)} ہے",
            f"Cannot index {type_name(obj)}",
            line,
        )

    def _index_set(self, obj, idx, value, line: int):
        if isinstance(obj, ZDict):
            obj.set(idx, value)
            return
        if not isinstance(obj, list):
            raise ZabaanRuntimeError(
                "صرف فہرست یا ڈکشنری کے خانے تبدیل کیے جا سکتے ہیں (متن غیر قابلِ تبدیلی ہے)",
                "Item assignment is only supported on lists and dictionaries",
                line,
            )
        k = self._index_key(idx, len(obj), line)
        obj[k] = value

    # ------------------------------------------------------------- iteration
    def _as_iterable(self, value, line: int):
        if isinstance(value, list):
            return value
        if isinstance(value, ZDict):
            return value.keys()
        if isinstance(value, str):
            return list(value)
        if is_integer(value):
            return list(range(as_int(value)))
        raise ZabaanRuntimeError(
            "«ہر ... میں» کے بعد فہرست، ڈکشنری، متن، یا عدد ہونا چاہیے",
            f"for-in expects a list, dict, string, or integer, got {type_name(value)}",
            line,
        )

    # ------------------------------------------------------------- arity
    def _check_builtin_arity(self, fn: BuiltinFunction, n: int, line: int):
        arity = fn.arity
        if isinstance(arity, int):
            if n != arity:
                raise ZabaanRuntimeError(
                    f"بلٹ ان فنکشن «{fn.name}» کو {arity} دلائل درکار ہیں، لیکن {n} دیے گئے",
                    f"{fn.name}() expects {arity} arguments, got {n}",
                    line,
                )
            return
        lo, hi = arity
        if n < lo or (hi is not None and n > hi):
            if hi is None:
                expected = f"کم از کم {lo}"
                en = f"at least {lo}"
            else:
                expected = f"{lo} سے {hi} کے درمیان"
                en = f"between {lo} and {hi}"
            raise ZabaanRuntimeError(
                f"فنکشن «{fn.name}» کو {expected} دلائل درکار ہیں، لیکن {n} دیے گئے",
                f"{fn.name}() expects {en} arguments, got {n}",
                line,
            )


# ---------------------------------------------------------------------------
# Convenience helper
# ---------------------------------------------------------------------------
def run_source(
    source: str,
    output: Callable[[str], None] | None = None,
    input_fn: Callable[[str], str] | None = None,
    argv: list[str] | None = None,
) -> Interpreter:
    interp = Interpreter(output=output, input_fn=input_fn)
    if argv is not None:
        interp.global_env.define(fold_word("دلائل"), list(argv))
        interp.global_env.define("args", list(argv))
    interp.run(source)
    return interp
