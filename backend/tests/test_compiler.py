import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
from app.parser import parse
from app.ir_generator import IRGenerator, tac, optimized_c
from app.optimizer import optimize, constant_folding, constant_propagation, algebraic_simplification, common_subexpressions, copy_propagation, dead_code_elimination

SOURCE='''#include <stdio.h>
int main() { int a = 10 + 20; int b = a * 2; int c = b + 0; int unused = 100; printf("%d\\n", c); return 0; }'''
def compile(source=SOURCE): return IRGenerator().generate(parse(source))

def test_generates_tac_and_optimized_c():
    optimized,_,_=optimize(compile())
    assert tac(compile())[0] == 't1 = 10 + 20;'
    assert tac(optimized) == ['printf("%d\\n", 60);', 'return 0;']
    assert optimized_c(optimized)[0] == '#include <stdio.h>'

def test_precedence_parentheses_unary_and_reassignment():
    source='''#include <stdio.h>
int main() { int a = -(2 + 3 * 4); a = a + 1; printf("%d", a); return 0; }'''
    code=compile(source)
    assert any(i['op']=='neg' for i in code)
    assert code[-2]['op']=='print'

def test_expected_tac_nested_expression_and_temp_collision():
    source='''#include <stdio.h>
int main() { int t1 = 7; int a = 10 + 20; int b = a * (2 + 3); printf("%d", b); return 0; }'''
    assert tac(compile(source)) == [
        't1 = 7;', 't2 = 10 + 20;', 'a = t2;', 't3 = 2 + 3;',
        't4 = a * t3;', 'b = t4;', 'printf("%d", b);', 'return 0;'
    ]

def test_rejects_unsupported_c_and_undefined_names():
    for source in ['#include <stdio.h> int main() { while (1) {} return 0; }']:
        try: compile(source)
        except Exception: pass
        else: assert False
    try: compile('#include <stdio.h> int main() { printf("%d", missing); return 0; }')
    except ValueError as exc: assert 'Undefined' in str(exc)
    else: assert False

def test_pycparser_accepts_standard_header_and_main_void():
    source='''#include <stdio.h>
// Header line numbers are preserved.
int main(void) { int value = 4; printf("%d", value); return 0; }'''
    assert tac(compile(source)) == ['value = 4;', 'printf("%d", value);', 'return 0;']

def test_scoped_variables_are_resolved_without_collision():
    source='''int main() {
int value = 1;
{ int value = 2; printf("%d", value); }
printf("%d", value);
return 0;
}'''
    code=tac(compile(source))
    assert code == ['value = 1;', '__cl_scope_1_value = 2;', 'printf("%d", __cl_scope_1_value);', 'printf("%d", value);', 'return 0;']

def test_phase_one_rejects_unsupported_nodes_with_location():
    unsupported=[
        'int main() { float x = 1.0; return 0; }',
        'int main() { int a[2]; return 0; }',
        'int main() { int x = 0; x++; return 0; }',
        'int main() { int x = 0; if (x) { x = 1; } return 0; }',
        'int main() { int x = 0; scanf("%d", x); return 0; }',
    ]
    for source in unsupported:
        try: compile(source)
        except Exception as exc:
            assert getattr(exc, 'line', 0) >= 1
        else: assert False

def test_constant_folding_and_safe_division():
    assert constant_folding([{'op':'+','arg1':2,'arg2':3,'result':'t1'}])[0]['arg1'] == 5
    division={'op':'/','arg1':5,'arg2':0,'result':'t1'}
    assert constant_folding([division]) == [division]

def test_constant_propagation_and_reassignment():
    code=[{'op':'=','arg1':4,'arg2':None,'result':'a'},{'op':'+','arg1':'a','arg2':1,'result':'t1'},
          {'op':'=','arg1':9,'arg2':None,'result':'a'},{'op':'+','arg1':'a','arg2':1,'result':'t2'}]
    optimized=constant_propagation(code)
    assert (optimized[1]['arg1'],optimized[3]['arg1']) == (4,9)

def test_algebraic_simplification():
    code=[{'op':'+','arg1':'a','arg2':0,'result':'t1'},{'op':'*','arg1':'a','arg2':0,'result':'t2'}]
    assert algebraic_simplification(code)[0]['op'] == '='
    assert algebraic_simplification(code)[1]['op'] == '*'

def test_common_subexpression_elimination_and_invalidation():
    code=[{'op':'*','arg1':'a','arg2':'b','result':'t1'},{'op':'*','arg1':'a','arg2':'b','result':'t2'},
          {'op':'=','arg1':7,'arg2':None,'result':'a'},{'op':'*','arg1':'a','arg2':'b','result':'t3'}]
    optimized=common_subexpressions(code)
    assert optimized[1] == {'op':'=','arg1':'t1','arg2':None,'result':'t2'}
    assert optimized[3]['op'] == '*'

def test_copy_propagation_and_dead_code_elimination():
    copied=copy_propagation([{'op':'=','arg1':'a','arg2':None,'result':'b'},{'op':'+','arg1':'b','arg2':1,'result':'t1'}])
    assert copied[1]['arg1'] == 'a'
    code=[{'op':'=','arg1':1,'arg2':None,'result':'unused'},{'op':'print','arg1':4,'arg2':None,'result':None},{'op':'return','arg1':0,'arg2':None,'result':None}]
    assert [item['op'] for item in dead_code_elimination(code)] == ['print','return']

def test_optimizer_reports_actual_statistics_and_history():
    optimized,history,statistics=optimize(compile())
    assert len(optimized) == statistics['optimized_instruction_count']
    assert statistics['instructions_eliminated'] > 0
    assert history and {'technique','original_instruction','modified_instruction','explanation'} <= history[0].keys()

def test_optimized_c_preserves_format_and_declarations():
    code=[{'op':'=','arg1':3,'arg2':None,'result':'a'}, {'op':'+','arg1':'a','arg2':2,'result':'t2'}, {'op':'=','arg1':'t2','arg2':None,'result':'answer'},
          {'op':'print','arg1':'answer','arg2':'"%d"','result':None}, {'op':'return','arg1':0,'arg2':None,'result':None}]
    output=optimized_c(code)
    assert output == ['#include <stdio.h>', '', 'int main() {', '    int a;', '    int answer;', '    int t2;', '    a = 3;', '    t2 = a + 2;', '    answer = t2;', '    printf("%d", answer);', '    return 0;', '}']
