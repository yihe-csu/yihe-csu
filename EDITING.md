# GitHub个人主页README维护

正式目录：`F:/GitHub_Item/yihe-csu-readme`。远端：`https://github.com/yihe-csu/yihe-csu`，分支`main`。

## 内容入口

- `README.md`：手工维护简介、代表成果、科研软件及完整题录。`ACTIVITY:START/END`之间的活动表由脚本自动更新。
- `data/papers.json`：题录参考数据；更改论文信息时，与README及独立主页的同名记录同步。
- `assets/research/`：SAGE、stEDGE、CoProjNet原有缩略图和放大图。
- `scripts/update_activity.py`：从GitHub读取仓库活动；没有Release时显示默认分支，不虚构版本号。
- `.github/workflows/update-readme.yml`：每日02:00 UTC（北京时间10:00）更新活动表，也可手动触发；README和文件清单一并提交。
- `MANIFEST.json`：公开文件快照；自动活动更新会刷新现有条目哈希。新增文件时应先加入清单。
- `_local/`：本地备份、预览与QA，已被Git忽略；旧预览不会随README自动刷新。

## CoProjNet展示口径

论文状态仍为**Preparing for submission／投稿准备中**。公开资源：

- Code：https://github.com/yihe-csu/CoProjNet
- Docs：https://coprojnet-tutorials.readthedocs.io/en/latest/
- Data：https://doi.org/10.6084/m9.figshare.35214241

Figshare链接属于数据，不作为论文链接或论文DOI。CoProjNet、QuietPath、IteraPred、StepStagger保留已确认的`Yi He et al.`展示署名；其他论文保留真实作者顺序。

## 修改与发布

1. 先检查工作区并同步远端，保留GitHub Actions自动提交。
2. 手改README正文，同时更新题录JSON；`python scripts/update_activity.py`只更新活动表和现有清单条目。
3. 检查浅色/深色和移动端显示、图片及链接，更新公开文件清单后提交并推送。

独立学术主页：https://yihe-csu.github.io/（英文）和https://yihe-csu.github.io/zh.html（中文）；源码另在`F:/GitHub_Item/yihe-csu-profile`维护。两项目不共用生成器。
