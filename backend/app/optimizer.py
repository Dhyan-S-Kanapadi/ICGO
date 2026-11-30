"""Small, conservative optimization passes over CompilerLab TAC."""
from copy import deepcopy

INT_MIN, INT_MAX = -(2**31), 2**31 - 1
ARITHMETIC = {'+', '-', '*', '/', 'neg'}

def _is_int(value): return isinstance(value, int)
def _safe_int(value): return INT_MIN <= value <= INT_MAX

def _fold(op, left, right=None):
    """Return a folded value, or None when C arithmetic makes folding unsafe."""
    if op == 'neg': value = -left
    elif op == '+': value = left + right
    elif op == '-': value = left - right
    elif op == '*': value = left * right
    elif op == '/':
        if right == 0 or (left == INT_MIN and right == -1): return None
        value = abs(left) // abs(right) * (1 if (left >= 0) == (right >= 0) else -1)
    else: return None
    return value if _safe_int(value) else None

def constant_folding(code):
    result=[]
    for item in code:
        current=dict(item)
        if current['op'] == 'neg' and _is_int(current['arg1']):
            value=_fold('neg', current['arg1'])
            if value is not None: current={'op':'=','arg1':value,'arg2':None,'result':current['result']}
        elif current['op'] in {'+','-','*','/'} and _is_int(current['arg1']) and _is_int(current['arg2']):
            value=_fold(current['op'], current['arg1'], current['arg2'])
            if value is not None: current={'op':'=','arg1':value,'arg2':None,'result':current['result']}
        result.append(current)
    return result

def constant_propagation(code):
    constants, result = {}, []
    for item in code:
        current=dict(item)
        for field in ('arg1','arg2'):
            if isinstance(current.get(field), str) and current[field] in constants: current[field]=constants[current[field]]
        if current['result']:
            constants.pop(current['result'], None)
            if current['op'] == '=' and _is_int(current['arg1']): constants[current['result']]=current['arg1']
        result.append(current)
    return result

def algebraic_simplification(code):
    result=[]
    for item in code:
        current=dict(item); op,left,right=current['op'],current['arg1'],current['arg2']
        # Only identities that do not suppress a possible division or overflow are used.
        if (op in {'+','-'} and right == 0) or (op in {'*','/'} and right == 1):
            current={'op':'=','arg1':left,'arg2':None,'result':current['result']}
        elif (op == '+' and left == 0) or (op == '*' and left == 1):
            current={'op':'=','arg1':right,'arg2':None,'result':current['result']}
        result.append(current)
    return result

def copy_propagation(code):
    copies, result = {}, []
    def resolve(value):
        visited=set()
        while isinstance(value, str) and value in copies and value not in visited:
            visited.add(value); value=copies[value]
        return value
    for item in code:
        current=dict(item); current['arg1']=resolve(current['arg1']); current['arg2']=resolve(current['arg2'])
        if current['result']:
            copies={name:value for name,value in copies.items() if name != current['result'] and value != current['result']}
            if current['op'] == '=': copies[current['result']]=current['arg1']
        result.append(current)
    return result

def common_subexpressions(code):
    expressions, result = {}, []
    for item in code:
        current=dict(item)
        if current['result']:
            expressions={key:value for key,value in expressions.items() if current['result'] not in key[1] and value != current['result']}
        if current['op'] in ARITHMETIC:
            args=(current['arg1'], current['arg2'])
            if current['op'] in {'+','*'}: args=tuple(sorted(args, key=str))
            key=(current['op'],args)
            if key in expressions:
                current={'op':'=','arg1':expressions[key],'arg2':None,'result':current['result']}
            else: expressions[key]=current['result']
        result.append(current)
    return result

def dead_code_elimination(code):
    live, kept = set(), []
    for item in reversed(code):
        uses={value for value in (item['arg1'],item['arg2']) if isinstance(value,str)}
        if item['op'] in {'print','return'} or not item['result'] or item['result'] in live:
            kept.append(item); live.discard(item['result']); live |= uses
    return list(reversed(kept))

PASSES=[
    ('Constant Folding',constant_folding,'Evaluated a compile-time integer expression.'),
    ('Constant Propagation',constant_propagation,'Replaced a known constant variable with its value.'),
    ('Algebraic Simplification',algebraic_simplification,'Applied a safe arithmetic identity.'),
    ('Common Subexpression Elimination',common_subexpressions,'Reused an unchanged earlier expression.'),
    ('Copy Propagation',copy_propagation,'Replaced a copied variable with its source.'),
    ('Dead Code Elimination',dead_code_elimination,'Removed an assignment with no observable use.'),
]

def _records(name, before, after, explanation):
    records=[]; after_by_result={item['result']:item for item in after if item['result']}
    for original in before:
        if original['result'] and original['result'] not in after_by_result:
            records.append({'technique':name,'original_instruction':original,'modified_instruction':None,'explanation':explanation})
        elif original['result'] and after_by_result[original['result']] != original:
            records.append({'technique':name,'original_instruction':original,'modified_instruction':after_by_result[original['result']],'explanation':explanation})
    return records

def optimize(instructions):
    current=deepcopy(instructions); history=[]
    for _ in range(3):
        changed=False
        for name, transformation, explanation in PASSES:
            before=deepcopy(current); current=transformation(current)
            if current != before:
                history.extend(_records(name,before,current,explanation)); changed=True
        if not changed: break
    statistics={'original_instruction_count':len(instructions),'optimized_instruction_count':len(current),
                'instructions_eliminated':len(instructions)-len(current),
                'instruction_reduction_percentage':round((len(instructions)-len(current))*100/len(instructions),1) if instructions else 0}
    return current, history, statistics

