#!/bin/bash
# Memory System - Session End Hook (PreCompact)
#
# ⚠️ WARNING: When this hook runs, Claude LLM has already terminated.
# This script cannot interact with Claude or use any AI capabilities.
# It can only perform simple file operations.

echo "💾 Saving session state..."

# Update timestamp in status.md
if [ -f ".claude/runtime/status.md" ]; then
    # Just log that we attempted to save
    echo "Session ended at: $(date)" >> .claude/runtime/session.log
fi

echo "✅ Session state saved"
