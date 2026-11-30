from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .schemas import CompileRequest
from .parser import parse, diagnostic
from .ir_generator import IRGenerator, tac, optimized_c
from .optimizer import optimize

app=FastAPI(title="CompilerLab")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173","http://127.0.0.1:5173"], allow_methods=["*"], allow_headers=["*"])

@app.get('/health')
def health(): return {"status":"ok"}

@app.post('/api/compile')
def compile_source(request: CompileRequest):
    try:
        original=IRGenerator().generate(parse(request.source))
        optimized,history,statistics=optimize(original)
        return {"status":"success", "original_tac":tac(original), "optimized_tac":tac(optimized), "optimized_c":optimized_c(optimized), "optimization_history":history, "optimization_explanations":history, "statistics":statistics, "diagnostics":[]}
    except Exception as exc:
        return {"status":"error", "diagnostics":[diagnostic(exc)]}

