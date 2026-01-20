# CLAUDE.md - cython-go-to

## Project Overview

VSCode extension for Cython symbol navigation. Parses `.pyx`/`.pxd` files and jumps to definitions including C source.

## Architecture

- `src/extension.ts` - TypeScript VSCode extension
- `extractor/build_index.py` - Python symbol extractor (bundled in .vsix)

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
