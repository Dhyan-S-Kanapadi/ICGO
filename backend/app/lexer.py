from lark import Lark

GRAMMAR = r'''
start: "#include" "<stdio.h>" "int" "main" "(" ")" "{" statement* return_stmt "}"
?statement: "int" NAME ("=" expr)? ";" -> declaration
          | NAME "=" expr ";"            -> assignment
          | "printf" "(" STRING "," expr ")" ";" -> print_stmt
return_stmt: "return" "0" ";"
?expr: expr "+" term -> add | expr "-" term -> sub | term
?term: term "*" unary -> mul | term "/" unary -> div | unary
?unary: "-" unary -> neg | atom
?atom: NUMBER -> number | NAME -> variable | "(" expr ")"
NAME: /[a-zA-Z_][a-zA-Z0-9_]*/
NUMBER: /0|[1-9][0-9]*/
STRING: /"([^"\\]|\\.)*"/
COMMENT: /\/\/[^\n]*/
%import common.WS
%import common.NEWLINE
%ignore WS
%ignore NEWLINE
%ignore COMMENT
'''

parser_engine = Lark(GRAMMAR, parser="lalr", propagate_positions=True)

def tokenize(source: str) -> list[dict]:
    return [{"type": token.type, "value": str(token), "line": token.line, "column": token.column}
            for token in parser_engine.lex(source)]

