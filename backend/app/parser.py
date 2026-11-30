from lark import Transformer
from lark.exceptions import UnexpectedInput
from .ast_nodes import Node
from .lexer import parser_engine

class ASTBuilder(Transformer):
    def start(self, items): return Node("Program", children=list(items))
    def number(self, items):
        token=items[0]; return Node("Literal", int(token), line=token.line, column=token.column)
    def variable(self, items):
        token=items[0]; return Node("Identifier", str(token), line=token.line, column=token.column)
    def declaration(self, items):
        name=items[0]; children=list(items[1:]); return Node("Declaration", str(name), children, name.line, name.column)
    def assignment(self, items):
        name,expr=items; return Node("Assignment", str(name), [expr], name.line, name.column)
    def print_stmt(self, items): return Node("Print", str(items[0]), [items[1]])
    def return_stmt(self, items): return Node("Return")
    def add(self, items): return Node("+", children=list(items))
    def sub(self, items): return Node("-", children=list(items))
    def mul(self, items): return Node("*", children=list(items))
    def div(self, items): return Node("/", children=list(items))
    def neg(self, items): return Node("Unary-", children=list(items))

def parse(source: str) -> Node:
    root=ASTBuilder().transform(parser_engine.parse(source))
    for statement in root.children:
        if statement.kind == "Print" and statement.value not in {'"%d"','"%d\\n"'}:
            raise ValueError('Only printf("%d", expression) or printf("%d\\n", expression) is supported')
    return root

def diagnostic(exc: Exception) -> dict:
    if isinstance(exc, UnexpectedInput):
        return {"severity":"error", "message":"Unsupported or invalid C syntax: " + str(exc).split("\n")[0], "line":exc.line, "column":exc.column}
    return {"severity":"error", "message":str(exc), "line":1, "column":1}

