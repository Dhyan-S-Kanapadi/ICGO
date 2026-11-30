"""Phase 1 C parser and semantic validator backed by pycparser."""
import re
from dataclasses import dataclass
from pycparser import c_ast, c_parser
from .ast_nodes import Node

ALLOWED_FORMATS = {'"%d"', '"%d\\n"'}

@dataclass
class CompileError(ValueError):
    message: str
    line: int = 1
    column: int = 1
    def __str__(self): return self.message

def _coord(node):
    return (getattr(getattr(node, 'coord', None), 'line', 1) or 1,
            getattr(getattr(node, 'coord', None), 'column', 1) or 1)

def _error(message, node=None):
    line, column = _coord(node)
    raise CompileError(message, line, column)

def _without_preprocessor(source):
    """Keep physical line numbers while allowing only the standard stdio include."""
    def blank(match): return ''.join('\n' if char == '\n' else ' ' for char in match.group(0))
    source=re.sub(r'/\\*.*?\\*/', blank, source, flags=re.DOTALL)
    cleaned=[]
    for line_number, line in enumerate(source.splitlines(keepends=True), 1):
        if line.lstrip().startswith('#'):
            match=re.match(r'^(\\s*)#\\s*include\\s*<stdio\\.h>(.*)$', line)
            if not match:
                raise CompileError('Only #include <stdio.h> is supported', line_number, 1)
            cleaned.append(' ' * (len(line) - len(match.group(2))) + match.group(2))
        else:
            cleaned.append(line)
    return re.sub(r'//[^\\r\\n]*', blank, ''.join(cleaned))

class SemanticBuilder:
    def __init__(self):
        self.scopes=[{}]
        self.used_names=set()
        self.scope_number=0

    def _declare(self, name, node):
        if name in self.scopes[-1]: _error(f"Redeclaration of '{name}' in the same scope", node)
        internal=name
        if internal in self.used_names:
            self.scope_number += 1
            internal=f'__cl_scope_{self.scope_number}_{name}'
        self.used_names.add(internal)
        self.scopes[-1][name]=internal
        return internal

    def _resolve(self, name, node):
        for scope in reversed(self.scopes):
            if name in scope: return scope[name]
        _error(f"Undefined variable '{name}'", node)

    def _int_declaration(self, declaration):
        type_node=declaration.type
        if not isinstance(type_node, c_ast.TypeDecl) or not isinstance(type_node.type, c_ast.IdentifierType):
            _error('Arrays, pointers, and complex declarations are not supported', declaration)
        if type_node.type.names != ['int']:
            _error('Only int declarations are supported in Phase 1', declaration)

    def expression(self, expression):
        if isinstance(expression, c_ast.Constant):
            if expression.type != 'int': _error('Only integer literals are supported', expression)
            return Node('Literal', int(expression.value, 0), line=expression.coord.line, column=expression.coord.column)
        if isinstance(expression, c_ast.ID):
            return Node('Identifier', self._resolve(expression.name, expression), line=expression.coord.line, column=expression.coord.column)
        if isinstance(expression, c_ast.BinaryOp):
            if expression.op not in {'+', '-', '*', '/'}:
                _error(f"Operator '{expression.op}' is not supported in Phase 1", expression)
            return Node(expression.op, children=[self.expression(expression.left), self.expression(expression.right)], line=expression.coord.line, column=expression.coord.column)
        if isinstance(expression, c_ast.UnaryOp):
            if expression.op != '-': _error(f"Operator '{expression.op}' is not supported in Phase 1", expression)
            return Node('Unary-', children=[self.expression(expression.expr)], line=expression.coord.line, column=expression.coord.column)
        _error(f"Expression '{type(expression).__name__}' is not supported in Phase 1", expression)

    def statement(self, statement):
        if isinstance(statement, c_ast.Decl):
            self._int_declaration(statement)
            name=self._declare(statement.name, statement)
            children=[self.expression(statement.init)] if statement.init else []
            return [Node('Declaration', name, children, statement.coord.line, statement.coord.column)]
        if isinstance(statement, c_ast.Assignment):
            if statement.op != '=': _error(f"Assignment operator '{statement.op}' is not supported in Phase 1", statement)
            if not isinstance(statement.lvalue, c_ast.ID): _error('Only scalar variable assignments are supported', statement)
            name=self._resolve(statement.lvalue.name, statement.lvalue)
            return [Node('Assignment', name, [self.expression(statement.rvalue)], statement.coord.line, statement.coord.column)]
        if isinstance(statement, c_ast.FuncCall):
            if not isinstance(statement.name, c_ast.ID) or statement.name.name != 'printf':
                _error('Only printf is supported in Phase 1; scanf and function calls are unsupported', statement)
            arguments=statement.args.exprs if isinstance(statement.args, c_ast.ExprList) else []
            if len(arguments) != 2 or not isinstance(arguments[0], c_ast.Constant) or arguments[0].type != 'string':
                _error('printf requires exactly a "%d" format and one integer expression', statement)
            if arguments[0].value not in ALLOWED_FORMATS:
                _error('Only printf("%d", expression) or printf("%d\\n", expression) is supported', arguments[0])
            return [Node('Print', arguments[0].value, [self.expression(arguments[1])], statement.coord.line, statement.coord.column)]
        if isinstance(statement, c_ast.Return):
            if not isinstance(statement.expr, c_ast.Constant) or statement.expr.type != 'int' or int(statement.expr.value, 0) != 0:
                _error('Only return 0 is supported in Phase 1', statement)
            return [Node('Return', line=statement.coord.line, column=statement.coord.column)]
        if isinstance(statement, c_ast.Compound):
            self.scopes.append({})
            output=[]
            for child in statement.block_items or []: output.extend(self.statement(child))
            self.scopes.pop()
            return output
        if isinstance(statement, (c_ast.If, c_ast.For, c_ast.While, c_ast.DoWhile, c_ast.Switch)):
            _error(f"Control flow '{type(statement).__name__}' is not supported in Phase 1", statement)
        if isinstance(statement, (c_ast.Break, c_ast.Continue)):
            _error(f"Loop control '{type(statement).__name__}' is not supported in Phase 1", statement)
        _error(f"Statement '{type(statement).__name__}' is not supported in Phase 1", statement)

    def program(self, file_ast):
        if len(file_ast.ext) != 1 or not isinstance(file_ast.ext[0], c_ast.FuncDef):
            _error('Phase 1 accepts exactly one int main() definition')
        function=file_ast.ext[0]
        if function.decl.name != 'main': _error('Only int main() is supported in Phase 1', function)
        func_type=function.decl.type
        if not isinstance(func_type, c_ast.FuncDecl) or not isinstance(func_type.type, c_ast.TypeDecl) or func_type.type.type.names != ['int']:
            _error('main must return int', function)
        parameters=func_type.args.params if func_type.args else []
        accepts_void= len(parameters) == 1 and isinstance(parameters[0], c_ast.Typename) and parameters[0].type.type.names == ['void']
        if parameters and not accepts_void:
            _error('main parameters are not supported in Phase 1', function)
        statements=[]
        body=function.body.block_items or []
        for statement in body: statements.extend(self.statement(statement))
        if not statements or statements[-1].kind != 'Return': _error('main must end with return 0', function)
        return Node('Program', children=statements, line=function.coord.line, column=function.coord.column)

def parse(source):
    try:
        file_ast=c_parser.CParser().parse(_without_preprocessor(source))
    except c_parser.ParseError as exc:
        match=re.search(r':(\\d+):(\\d+):\\s*(.*)', str(exc))
        if match: raise CompileError('Invalid C syntax: ' + match.group(3), int(match.group(1)), int(match.group(2))) from exc
        raise CompileError('Invalid C syntax: ' + str(exc)) from exc
    return SemanticBuilder().program(file_ast)

def diagnostic(exc):
    return {'severity':'error', 'message':str(exc), 'line':getattr(exc, 'line', 1), 'column':getattr(exc, 'column', 1)}
