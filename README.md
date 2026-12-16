# 公开视频研究阅读站

此仓库只放公开发布内容。代码、审稿 PR、原始数据与研究资产仍在独立的私有主仓。公开站无需也不应获得读取私有仓的凭据。

## 开通网站

新建公开仓库后，在 Settings → Pages → Build and deployment 选择 Deploy from a branch，然后选 `main` 与 `/docs`。首页含周报归档和视频上下文压缩图解（工作区副本，非线上最新版本验证）。

## 导入一期周报

先在私有仓审阅稿件、确认该内容可对外公开并合并。然后从本地读取合并后的远程跟踪分支；不会读取待审 PR 或复制整个私有仓：

```sh
git -C /path/to/harness-lab-github fetch origin main
python3 scripts/import_reviewed.py --private-repo /path/to/harness-lab-github --date 2026-12-16 --confirm-public
git add -- weekly/2026-12-16.md docs/weekly/
git diff --cached --check
git commit -m 'Publish reviewed research weekly 2026-12-16'
git push origin main
```

发布前核查待提交文件。脚本的检查不能判断所有隐私风险，不会自动提交或推送。合并到私有仓不等于授权公开。不设置从私有仓自动向公开仓写入的凭据。私有仓只需按普通公开 URL 读取 Pages 或公开仓即可。

## 一步发布已审阅周报

在私有仓库 PR **读过摘要和来源后**，用 GitHub CLI 执行一条命令。此命令明确授权将指定 PR 公开到 Pages，并在成功后合并该 PR。它会校验 PR 作者、来源分支和仅修改当天周报文件；不会复制整个私有仓库。运行命令本身就是你对该 PR 的明确公开授权。

```sh
python3 scripts/publish_reviewed.py --pr 12 --date 2026-12-16 --confirm-public
```

脚本先将中文摘要和可折叠来源发布到 Pages，再归档私有审稿 PR。若步骤失败会停止并说明，不要假设已发布。仓库 Pages 需要从 `main /docs` 发布。发布站是公开互联网内容；审阅内容未确认可公开时，不运行该命令。
