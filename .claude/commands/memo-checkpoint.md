# /memo-checkpoint

儲存目前工作進度到 Memory System。

## 執行步驟

1. 更新 `.claude/runtime/status.md`
   - 記錄目前 active task
   - 記錄重要的 context
2. 更新相關 task 檔案的進度
3. 建議是否需要 git commit

## Usage

```
/memo-checkpoint
```

## Example Output

```
✅ Checkpoint saved

Updated:
- runtime/status.md
- memories/tasks/layer3-c-source.md

建議: 執行 git commit 保存進度
```
