# CLAUDE.md - cython-go-to

## Project Overview

VSCode extension + symbol extractor，解決 Cython 程式碼中跳轉斷裂的問題。

## Quick Start

```bash
# 開發
npm install && npm run compile

# 打包 .vsix
npx @vscode/vsce package --allow-missing-repository

# 安裝
code --install-extension cython-go-to-0.1.0.vsix
```

## Architecture

- `src/extension.ts` - TypeScript VSCode extension
- `extractor/build_index.py` - Python script，解析 .pyx/.pxd 建立 symbol index（bundled in .vsix）
- `.cython-index.json` - 生成的 symbol index（放在目標專案根目錄）
- `.cython-goto.json` - 使用者設定檔（可選，放在目標專案根目錄）

---

## Development Philosophy

| 原則 | 說明 |
|------|------|
| **Regex 優先，夠用就好** | 不需要完整 parser，能解決 80% 問題就足夠 |
| **與現有工具互補** | 不重造輪子，補足 ktnrg45 的缺口 |
| **Index 是 source of truth** | 跳轉邏輯完全依賴 `.cython-index.json` |

## Hard Rules

| 禁止 | 理由 |
|------|------|
| **禁止在 extension 內解析 Cython** | 解析邏輯只在 Python extractor |
| **禁止修改使用者的 source files** | 我們只讀取，從不寫入目標專案 |
| **禁止 silent failure** | 找不到 symbol 要顯示訊息，不能無聲失敗 |

## Code Style

| 風格 | 說明 |
|------|------|
| **Python: Type hints** | `build_index.py` 使用 type hints |
| **TypeScript: Strict mode** | `tsconfig.json` 已啟用 strict |
| **JSON schema 明確** | `.cython-index.json` 結構要有版本號 |

## Scope & Boundaries

| 邊界 | 我們負責 | 我們不負責 |
|------|----------|------------|
| **Cython 語法** | cimport, cdef class, extern | Python 語法 (交給 Pylance) |
| **跳轉目標** | .pxd, .pyx, .c/.h | .py 檔案 |
| **目標專案** | PyAV-style 專案 | 非標準 Cython 專案 |

## Current Limitations

| 限制 | 說明 |
|------|------|
| **需手動重建 index** | 檔案變動後執行 "Cython: Rebuild Index" |
| **多行宣告可能漏掉** | Regex 不處理跨行的 `cdef class` |
| **同名 symbol 會覆蓋** | 後出現的定義會覆蓋前面的 |
| **需要 Python 3** | Rebuild Index 需要 `python3` 在 PATH |

---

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

---

## Development Notes

- 使用 regex 解析 Cython，足夠處理大部分情況
- 與 ktnrg45 的 Cython VSCode extension 互補
- Layer 1-2 已完成，Layer 3 (C source) 開發中
