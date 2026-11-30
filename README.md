# CompilerLab

CompilerLab is a local, single-page playground for inspecting how a small C program becomes three-address code (TAC), how conservative compiler optimizations change it, and how equivalent optimized C is regenerated.

## Architecture

```mermaid
flowchart LR
  A[C source in Monaco] --> B[FastAPI parser]
  B --> C[Structured TAC generator]
  C --> D[Six optimization passes]
  D --> E[Optimized TAC]
  E --> F[Optimized C generator]
  D --> G[Statistics and transformation log]
  E & F & G --> H[React compiler playground]
```

## Supported C syntax

A program must use `#include <stdio.h>` and `int main()`. CompilerLab supports integer declarations and assignments, `+`, `-`, `*`, `/`, parentheses, unary minus, `printf("%d", expression)` or `printf("%d\\n", expression)`, and final `return 0;`.

Loops, conditions, arrays, pointers, user-defined functions, other headers, and other format strings are intentionally rejected.

## Optimizations

The optimizer applies constant folding, constant propagation, algebraic simplification, common subexpression elimination, copy propagation, and dead-code elimination. It uses conservative 32-bit integer rules: division by zero, overflow-prone constant calculations, and unsafe transformations are left intact.

The interface reports actual instruction counts and transformations. Instruction-count reduction is an intermediate-code size metric, not a measurement of runtime performance.

## Run locally

```powershell
cd compilerlab/backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
cd compilerlab/frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173`.

## Test

```powershell
cd compilerlab/backend
python -m pytest -p no:cacheprovider
```

```powershell
cd compilerlab/frontend
npm run build
```

No screenshots are checked into the repository; the interface is available locally after startup.

