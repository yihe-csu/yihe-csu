# GitHub README 成稿维护说明

本目录保存2026年12月2日整理的紧凑学术README成稿，后续以此处的README.md和配图为修改对象。

## 文件

- `README.md`：GitHub个人主页正文。直接修改此文件即可；没有后台生成器覆盖它。
- `assets/research/`：SAGE、stEDGE、CoProjNet的三组缩略图与放大图。保留相对路径，随README一同上传。
- `data/papers.json`：12条公开展示题录的参考数据，便于核对。修改该文件不会自动改写README。
- `_local/preview.html`：当前成稿的本地渲染快照，双击可看；修改README后，该快照不会自动同步。
- `_local/`中的浅色、深色和手机截图：本地审阅材料。`.gitignore`已排除此目录。

## 维护方式

修改简介、代表成果、工具介绍或链接时，直接编辑README.md。更新论文状态时，同时核对代表成果区和折叠的完整题录；如保留参考JSON，也同步修改对应记录。

四篇展示署名按已确认口径使用`Yi He et al.`：CoProjNet、QuietPath、IteraPred、StepStagger。其余论文保留真实作者顺序。会议版与期刊扩展版分别维护。

当前口径：SAGE已发表；stEDGE为预印本；CoProjNet准备投稿；CLB、RLB会议及期刊版、TaLB会议版已发表；TaLB期刊扩展二审；CoLB已录用；QuietPath、IteraPred、StepStagger在投。教育和奖项不展示。

## 后续上传

个人主页README对应公开仓库`yihe-csu/yihe-csu`：README.md应位于仓库根目录，assets目录与它同级。文件夹的本地名称不必等于仓库名称。

上传README.md和assets/即可展示当前主页；EDITING.md、data/及MANIFEST.json可一同保留为维护资料。手动网页上传时，跳过_local目录；Git会按.gitignore忽略它。

独立学术主页获得实际公开地址后，再在README顶部加入Academic homepage链接；目前未填入任何假定地址。

本次仅整理本地文件，没有创建仓库、提交、推送或发布。

参考：[GitHub个人主页README要求](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/managing-your-profile-readme)。
