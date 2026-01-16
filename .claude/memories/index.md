# cython-go-to Memory Index

## Project Overview

**cython-go-to** 是一個 VSCode extension + symbol extractor，解決 Cython 程式碼中跳轉斷裂的問題，特別是 PyAV 這類 Cython + C binding 專案。

## Architecture

```
cython-go-to/
├── extractor/
│   └── build_index.py      # Symbol extractor (Python)
├── vscode-ext/
│   ├── src/extension.ts    # VSCode extension (TypeScript)
│   ├── package.json
│   └── tsconfig.json
└── .claude/
    └── memories/           # Memory System
```

## Key Components

### 1. Symbol Extractor (`extractor/build_index.py`)
- 解析 `.pyx` 和 `.pxd` 檔案
- 使用 regex 提取 symbols（cdef class, cimport, extern func 等）
- 輸出 `.cython-index.json` 到目標專案根目錄

### 2. VSCode Extension (`vscode-ext/`)
- 讀取 `.cython-index.json`
- 提供 `Cmd+Shift+F12` 跳轉到定義
- 支援 `lib.xxx` pattern 的 extern symbol 查詢

## Layer Design

| Layer | 功能 | 狀態 |
|-------|------|------|
| Layer 1 | Cython 內部跳轉 (cimport, cdef class) | ✅ 完成 |
| Layer 2 | cdef extern 跳轉 (.pxd 宣告) | ✅ 完成 |
| Layer 3 | FFmpeg C source 跳轉 | 🔄 進行中 |

## Tasks

- [[tasks/layer3-c-source]] - C source 跳轉功能
- [[tasks/improve-parser]] - 改善 regex parser
- [[tasks/publish-extension]] - 發布到 marketplace

## Related Links

- 與 ktnrg45 的 Cython VSCode extension 互補
- 目標專案: PyAV (`/Users/rickwen/code/PyAV`)
