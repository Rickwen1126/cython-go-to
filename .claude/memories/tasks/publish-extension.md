# Task: 發布到 GitHub Releases

## Status: ✅ Complete

## Goal

將 extension 打包成 .vsix 並透過 GitHub Releases 發布。

## Completed

- [x] 目錄結構 flatten（vscode-ext/ → root）
- [x] extractor bundled in extension
- [x] Rebuild Index command 實作
- [x] .cython-goto.json config 支援
- [x] package.json 加入 repository URL
- [x] README.md 撰寫完成
- [x] CLAUDE.md 精簡（只保留 coding principles）
- [x] GitHub Actions workflow 設定

## Release Flow

```bash
# 1. 更新 package.json version
# 2. git commit & push
# 3. git tag v0.x.x && git push origin v0.x.x
# 4. CI 自動 build 並上傳 .vsix 到 Releases
```

## Key Files

- `.github/workflows/release.yml` - CI workflow
- `package.json` - version & repository
- `extractor/build_index.py` - bundled Python script

## Related

- [[../index]] - Memory Index
