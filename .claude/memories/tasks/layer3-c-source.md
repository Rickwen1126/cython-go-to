# Task: Layer 3 - C Source 跳轉

## Status: 🔄 In Progress

## Goal

讓 extern function 可以跳轉到 FFmpeg C source 實作位置。

```
lib.av_frame_alloc()
    ↓ 目前可以跳到
include/libavutil/frame.pxd:3  (cdef extern 宣告)
    ↓ 新功能
ffmpeg/libavutil/frame.c:實際實作
```

## Implementation Plan

### 1. 擴充 `build_index.py`
- 新增 `--c-source` 參數指定 C source 目錄
- 掃描 C 檔案建立函數定義 index
- 將 `c_source` 和 `c_line` 加入 symbol 資訊

### 2. 更新 VSCode Extension
- 支援第二層跳轉（從 .pxd 跳到 .c）
- 或提供選單讓使用者選擇跳轉目標

## Technical Notes

- FFmpeg source 已下載到 `/Users/rickwen/code/PyAV/src/ffmpeg`
- C 函數定義 pattern: `ReturnType function_name(params...) {`
- Header 到 Source 對應: `libavutil/frame.h` → `libavutil/frame.c`

## Progress

- [x] 下載 FFmpeg source
- [ ] 擴充 extractor 支援 C source
- [ ] 更新 VSCode extension
- [ ] 測試跳轉功能

## Related

- [[../index]] - Memory Index
