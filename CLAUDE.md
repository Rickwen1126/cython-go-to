# CLAUDE.md - cython-go-to

## Project Overview

VSCode extension + symbol extractor，解決 Cython 程式碼中跳轉斷裂的問題。

## Quick Start

```bash
# 建立 symbol index
python extractor/build_index.py /path/to/cython/project

# 開發 extension
cd vscode-ext && npm install && npm run compile
```

## Architecture

- `extractor/build_index.py` - Python script，解析 .pyx/.pxd 建立 symbol index
- `vscode-ext/` - TypeScript VSCode extension
- `.cython-index.json` - 生成的 symbol index（放在目標專案根目錄）

## Memory Protocol

本專案使用 Memory System 追蹤跨 session 的工作進度。

### Commands

| Command | 說明 |
|---------|------|
| `/memo-start` | 開始 session，載入上次進度 |
| `/memo-checkpoint` | 儲存目前進度 |
| `/memo-status` | 顯示 Memory System 狀態 |

### Files

- `.claude/memories/index.md` - 專案知識索引
- `.claude/memories/tasks/` - Task 追蹤
- `.claude/runtime/status.md` - Runtime 狀態

### Workflow

1. Session 開始時執行 `/memo-start`
2. 工作中適時執行 `/memo-checkpoint`
3. 查看狀態執行 `/memo-status`

## Development Notes

- 使用 regex 解析 Cython，足夠處理大部分情況
- 與 ktnrg45 的 Cython VSCode extension 互補
- Layer 1-2 已完成，Layer 3 (C source) 開發中
