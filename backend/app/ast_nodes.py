"""Small JSON-friendly AST nodes used by the compiler stages."""
from dataclasses import dataclass, field
from typing import Any

@dataclass
class Node:
    kind: str
    value: Any = None
    children: list["Node"] = field(default_factory=list)
    line: int = 1
    column: int = 1

    def to_dict(self):
        return {"kind": self.kind, "value": str(self.value) if self.value is not None else None,
                "children": [child.to_dict() for child in self.children], "line": self.line, "column": self.column}

