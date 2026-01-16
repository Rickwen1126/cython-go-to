# Task: 改善 Regex Parser

## Status: 📋 Planned

## Goal

處理目前 regex parser 漏掉的 edge cases。

## Known Limitations

| 情況 | 問題 |
|------|------|
| 多行宣告 | `cdef class Foo(\n    Bar):` 會漏掉 |
| 條件編譯 | `IF UNAME_SYSNAME == "Windows":` 內的宣告 |
| 巢狀 scope | 同名 symbol 在不同 class 內的區分 |
| Type inference | `cdef auto x = func()` 這種推斷 |

## Potential Solutions

1. **增強 regex** - 處理常見 edge cases
2. **使用 Cython parser** - `Cython.Compiler.TreeFragment`
3. **LLM 輔助** - 處理無法用 regex 解決的情況

## Priority

Low - 目前對 PyAV 已夠用（2232 symbols）

## Related

- [[../index]] - Memory Index
