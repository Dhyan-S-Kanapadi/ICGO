import {useEffect, useMemo, useRef, useState} from 'react';
import {createRoot} from 'react-dom/client';
import Editor, {OnMount} from '@monaco-editor/react';
import {Braces, Check, ChevronRight, Clipboard, Code2, Play, RotateCcw, Sparkles, TriangleAlert} from 'lucide-react';
import {compile} from './services/api';
import './styles.css';
import './diff.css';
import './presentation.css';

const examples:Record<string,string>={
  'Combined optimization':`#include <stdio.h>

int main() {
    int a = 10 + 20;
    int b = a * 2;
    int c = b + 0;
    int unused = 100;
    printf("%d", c);
    return 0;
}`,
  'Basic arithmetic':`#include <stdio.h>

int main() {
    int result = (4 + 6) * 3;
    printf("%d", result);
    return 0;
}`,
  'Shopping bill calculator':`#include <stdio.h>

int main() {
    int price = 125;
    int quantity = 4;
    int subtotal = price * quantity;
    int tax = subtotal * 18 / 100;
    int total = subtotal + tax;
    printf("%d", total);
    return 0;
}`,
  'Student marks calculator':`#include <stdio.h>

int main() {
    int math = 85;
    int science = 92;
    int english = 88;
    int average = (math + science + english) / 3;
    printf("%d", average);
    return 0;
}`,
  'Salary calculator':`#include <stdio.h>

int main() {
    int basic = 50000;
    int allowance = basic * 20 / 100;
    int salary = basic + allowance;
    printf("%d", salary);
    return 0;
}`,
  'Redundant expressions':`#include <stdio.h>

int main() {
    int a = 12;
    int b = 8;
    int first = a * b;
    int second = a * b;
    int result = second + 0;
    printf("%d", result);
    return 0;
}`,
  'Invalid syntax':`#include <stdio.h>

int main() {
    int value = 10 + ;
    printf("%d", value);
    return 0;
}`
};

type Instruction={op:string;arg1:any;arg2:any;result:any};
type Change={technique:string;original_instruction:Instruction;modified_instruction:Instruction|null;explanation:string};
type Result={status:string;original_tac?:string[];optimized_tac?:string[];optimized_c?:string[];optimization_history?:Change[];statistics?:{original_instruction_count:number;optimized_instruction_count:number;instructions_eliminated:number;instruction_reduction_percentage:number};diagnostics?:{message:string;line?:number;column?:number}[]};
const stages=['Source Code','Intermediate Code Generation','Optimization','Optimized C Code'];

function renderInstruction(item:Instruction|null){if(!item)return 'Removed';if(item.op==='print')return `printf(${item.arg2}, ${item.arg1});`;if(item.op==='return')return 'return 0;';if(item.op==='=')return `${item.result} = ${item.arg1};`;if(item.op==='neg')return `${item.result} = -${item.arg1};`;return `${item.result} = ${item.arg1} ${item.op} ${item.arg2};`}
function CodePanel({title,lines,kind,onCopy}:{title:string;lines?:string[];kind:'original'|'optimized'|'c';onCopy:()=>void}){return <article className={`code-panel ${kind}`}><header><span>{title}</span><button aria-label={`Copy ${title}`} onClick={onCopy}><Clipboard size={14}/>Copy</button></header><pre>{lines?.length?lines.map((line,index)=><code key={`${line}-${index}`} className={kind==='original'?'removed':''}><i>{String(index+1).padStart(2,'0')}</i>{line}</code>):<em>Compile a program to view this output.</em>}</pre></article>}
function OptimizationDiff({changes}:{changes:Change[]}){
 const groups=changes.reduce<Record<string,Change[]>>((all,change)=>{(all[change.technique]??=[]).push(change);return all},{});
 return <section className="optimization-diff"><div className="section-heading"><div><p className="eyebrow">OPTIMIZATION DIFF</p><h2>What changed, grouped by pass</h2></div><span>Red = removed or before Ã‚Â· Green = replacement</span></div>{Object.keys(groups).length?<div className="diff-groups">{Object.entries(groups).map(([technique,items])=><article className="diff-group" key={technique}><header><span>{technique}</span><b>{items.length} change{items.length===1?'':'s'}</b></header>{items.map((change,index)=><div className="diff-row" key={index}><code className="before">- {renderInstruction(change.original_instruction)}</code><code className={change.modified_instruction?'after':'removed'}>{change.modified_instruction?`+ ${renderInstruction(change.modified_instruction)}`:'- removed'}</code><small>{change.explanation}</small></div>)}</article>)}</div>:<div className="empty">Compile a program to inspect its optimization diff.</div>}</section>
}
function App(){
 const [source,setSource]=useState(examples['Combined optimization']);const [selected,setSelected]=useState('Combined optimization');const [result,setResult]=useState<Result>();const [busy,setBusy]=useState(false);const [copied,setCopied]=useState('');const [stage,setStage]=useState(-1);const [presenting,setPresenting]=useState(false);const editorRef=useRef<any>();
 const compileSource=async()=>{setBusy(true);setResult(undefined);setStage(-1);try{const response=await compile(source);if(response.status!=='success'){setResult(response);return}setPresenting(true);for(let index=0;index<stages.length;index++){setStage(index);await new Promise(resolve=>setTimeout(resolve,1500))}setResult(response)}catch{setResult({status:'error',diagnostics:[{message:'Compiler service is unavailable. Start the FastAPI server on port 8000.'}]})}finally{setPresenting(false);setBusy(false)}};
 const copy=(label:string,lines?:string[])=>{if(!lines)return;navigator.clipboard.writeText(lines.join('\n')).then(()=>{setCopied(label);setTimeout(()=>setCopied(''),1300)})};
 const onMount:OnMount=(editor,monaco)=>{editorRef.current={editor,monaco};};
 useEffect(()=>{const marker=editorRef.current;if(!marker)return;const diagnostic=result?.diagnostics?.[0];marker.monaco.editor.setModelMarkers(marker.editor.getModel(),'compilerlab',diagnostic?[{severity:marker.monaco.MarkerSeverity.Error,message:diagnostic.message,startLineNumber:diagnostic.line||1,startColumn:diagnostic.column||1,endLineNumber:diagnostic.line||1,endColumn:(diagnostic.column||1)+1}]:[])},[result]);
 useEffect(()=>{const shortcut=(event:KeyboardEvent)=>{if(event.ctrlKey&&event.key==='Enter'){event.preventDefault();compileSource()}};addEventListener('keydown',shortcut);return()=>removeEventListener('keydown',shortcut)},[source]);
 const changes=result?.optimization_history||[];const stats=result?.statistics;const pipelineState=result?.status==='success';
 const chart=useMemo(()=>stats?[{label:'Original',value:stats.original_instruction_count},{label:'Optimized',value:stats.optimized_instruction_count}]:[],[stats]);
 return <main><header className="topbar"><div className="brand"><span className="brand-mark"><Braces size={21}/></span><strong>CompilerLab</strong><span>Optimization Playground</span></div><div className="actions"><select aria-label="Example program" value={selected} onChange={event=>{setSelected(event.target.value);setSource(examples[event.target.value]);setResult(undefined)}}>{Object.keys(examples).map(name=><option key={name}>{name}</option>)}</select><button className="secondary" onClick={()=>{setSource(examples['Combined optimization']);setSelected('Combined optimization');setResult(undefined)}}><RotateCcw size={15}/>Reset</button><button className="primary" onClick={compileSource} disabled={busy}><Sparkles size={16}/>{busy?'Compiling...':'Compile & Optimize'}</button></div></header>
 <section className="intro"><div><p className="eyebrow">C INTERMEDIATE REPRESENTATION</p><h1>See what your compiler <em>really</em> does.</h1><p>Generate TAC, apply conservative optimizations, and inspect the equivalent C output.</p></div><div className="shortcut"><kbd>Ctrl</kbd><span>+</span><kbd>Enter</kbd><small>Compile</small></div></section>
 <section className="pipeline" aria-label="Compilation pipeline">{stages.map((stageName,index)=>{const complete=pipelineState||stage>=index;return <div className={complete?'complete':''} key={stageName}><span>{complete?<Check size={13}/>:index+1}</span><b>{stageName}</b>{index<stages.length-1&&<ChevronRight size={16}/>}</div>})}<small>{presenting?'Presentation pacing: revealing completed stages...':'Presentation pacing: a 6-second visual walkthrough after successful compilation.'}</small></section>
 <section className="editor-layout"><article className="editor-panel"><header><span><Code2 size={15}/>SOURCE.C</span><span className={result?.status==='success'?'status success':'status'}>{result?.status==='success'?'Compiled successfully':'Ready'}</span></header><Editor height="430px" language="cpp" theme="vs-dark" value={source} onMount={onMount} onChange={value=>setSource(value||'')} options={{minimap:{enabled:false},fontSize:14,fontFamily:'JetBrains Mono, monospace',lineNumbers:'on',padding:{top:14},scrollBeyondLastLine:false}}/></article><aside className="compiler-note"><span className="note-icon"><Sparkles size={16}/></span><h2>Supported C subset</h2><p><code>#include &lt;stdio.h&gt;</code>, <code>int main()</code>, integer declarations and assignments, arithmetic expressions, <code>printf</code>, and <code>return 0</code>.</p><p className="muted">No loops, conditions, arrays, pointers, or functions.</p></aside></section>
 {result?.status==='error'&&<section className="error-state"><TriangleAlert size={20}/><div><strong>Compilation failed</strong><p>{result.diagnostics?.[0]?.message}</p></div></section>}
 <section className="section-heading"><div><p className="eyebrow">COMPILATION OUTPUT</p><h2>Generated representations</h2></div>{copied&&<span className="copied"><Check size={14}/>{copied} copied</span>}</section>
 <section className="code-grid"><CodePanel title="Original Three Address Code" lines={result?.original_tac} kind="original" onCopy={()=>copy('Original TAC',result?.original_tac)}/><CodePanel title="Optimized Three Address Code" lines={result?.optimized_tac} kind="optimized" onCopy={()=>copy('Optimized TAC',result?.optimized_tac)}/><CodePanel title="Optimized C Program" lines={result?.optimized_c} kind="c" onCopy={()=>copy('Optimized C',result?.optimized_c)}/></section>
 <section className="report"><div className="report-title"><p className="eyebrow">OPTIMIZATION REPORT</p><h2>Actual instruction reduction</h2><p>Instruction reduction measures intermediate-code size, not runtime performance.</p></div><div className="metrics"><Metric label="Original instructions" value={stats?.original_instruction_count}/><Metric label="Optimized instructions" value={stats?.optimized_instruction_count}/><Metric label="Instructions eliminated" value={stats?.instructions_eliminated}/><Metric label="Reduction" value={stats?`${stats.instruction_reduction_percentage}%`:undefined} accent/></div><div className="bars">{chart.length?chart.map(item=><div className="bar-row" key={item.label}><span>{item.label}</span><div><i style={{width:`${Math.max(8,item.value/(stats?.original_instruction_count||1)*100)}%`}}/></div><b>{item.value}</b></div>):<p>Compile a program to calculate actual instruction counts.</p>}</div></section>
 <OptimizationDiff changes={changes}/><section className="explanations"><div className="section-heading"><div><p className="eyebrow">OPTIMIZATION EXPLANATIONS</p><h2>Transformation log</h2></div><span>{changes.length} transformations</span></div>{changes.length?<div className="change-list">{changes.map((change,index)=><article key={`${change.technique}-${index}`}><div className="badge">{change.technique}</div><div className="transform"><code>{renderInstruction(change.original_instruction)}</code><ChevronRight size={15}/><code className={change.modified_instruction?'after':'removed'}>{renderInstruction(change.modified_instruction)}</code></div><p>{change.explanation}</p></article>)}</div>:<div className="empty">No transformations yet. Compile an example to inspect the optimizerÃ¢â‚¬â„¢s work.</div>}</section>
 </main>;
}
function Metric({label,value,accent=false}:{label:string;value?:string|number;accent?:boolean}){return <div className={accent?'metric accent':'metric'}><span>{label}</span><strong>{value??'Ã¢â‚¬â€'}</strong></div>}
createRoot(document.getElementById('root')!).render(<App/>);

