# /memo-status

顯示 Memory System 目前狀態。

## 執行步驟

1. 讀取 `.claude/runtime/status.md`
2. 列出所有 tasks 及其狀態
3. 顯示最近的 git commits

## Usage

```
/memo-status
```

## Example Output

```
=== Memory System Status ===

Active Task: layer3-c-source
Last Checkpoint: 2025-01-16

Tasks:
- 🔄 layer3-c-source (In Progress)
- 📋 improve-parser (Planned)
- 📋 publish-extension (Future)

Recent Commits:
- 6943afa Initial commit: Cython Go To Definition MVP
```
