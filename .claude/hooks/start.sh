#!/bin/bash
# Memory System - Session Start Hook
# 在 session 開始時讀取狀態

echo "📚 Loading Memory System..."
echo ""

# 顯示 runtime status
if [ -f ".claude/runtime/status.md" ]; then
    echo "=== Last Session Status ==="
    cat .claude/runtime/status.md
    echo ""
fi

# 顯示 active tasks
echo "=== Active Tasks ==="
for task in .claude/memories/tasks/*.md; do
    if grep -q "Status: 🔄 In Progress" "$task" 2>/dev/null; then
        basename "$task" .md
    fi
done
echo ""
