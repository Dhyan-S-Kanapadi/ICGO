from .ast_nodes import Node

class IRGenerator:
    def __init__(self): self.instructions=[]; self.temp=0; self.defined=set(); self.source_names=set()
    def new_temp(self):
        while True:
            self.temp += 1
            name=f"t{self.temp}"
            if name not in self.source_names: return name
    def emit(self, op, arg1=None, arg2=None, result=None): self.instructions.append({"op":op,"arg1":arg1,"arg2":arg2,"result":result})
    def expression(self, node):
        if node.kind == "Literal": return node.value
        if node.kind == "Identifier":
            if node.value not in self.defined: raise ValueError(f"Undefined variable '{node.value}' at line {node.line}, column {node.column}")
            return node.value
        if node.kind == "Unary-":
            value=self.expression(node.children[0]); result=self.new_temp(); self.emit("neg", value, result=result); return result
        left=self.expression(node.children[0]); right=self.expression(node.children[1]); result=self.new_temp(); self.emit(node.kind, left, right, result); return result
    def generate(self, root):
        self.source_names={statement.value for statement in root.children if statement.kind in {"Declaration", "Assignment"}}
        for statement in root.children:
            if statement.kind == "Declaration":
                self.defined.add(statement.value)
                if statement.children: self.emit("=", self.expression(statement.children[0]), result=statement.value)
            elif statement.kind == "Assignment":
                if statement.value not in self.defined: raise ValueError(f"Undefined variable '{statement.value}' at line {statement.line}, column {statement.column}")
                self.emit("=", self.expression(statement.children[0]), result=statement.value)
            elif statement.kind == "Print": self.emit("print", self.expression(statement.children[0]), statement.value)
            else: self.emit("return", 0)
        return self.instructions

def tac(code):
    return [f"printf({i['arg2']}, {i['arg1']});" if i['op']=='print' else "return 0;" if i['op']=='return' else f"{i['result']} = {i['arg1']};" if i['op']=='=' else f"{i['result']} = -{i['arg1']};" if i['op']=='neg' else f"{i['result']} = {i['arg1']} {i['op']} {i['arg2']};" for i in code]

def optimized_c(code):
    names=sorted({i['result'] for i in code if isinstance(i['result'],str)})
    declarations=[f"    int {name};" for name in names]
    body=["    " + line for line in tac(code)]
    return ["#include <stdio.h>", "", "int main() {", *declarations, *body, "}"]

