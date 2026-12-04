# GitHub个人主页README维护

正式目录：`F:/GitHub_Item/yihe-csu-readme`。远端：`https://github.com/yihe-csu/yihe-csu`，分支`main`。

## 内容入口

- `README.md`：手工维护简介、代表成果、科研软件及完整题录。`ACTIVITY:START/END`之间的活动表由脚本自动更新。
- `data/papers.json`：题录参考数据；更改论文信息时，与README及独立主页的同名记录同步。
- `assets/research/`：SAGE、stEDGE、CoProjNet原有缩略图和放大图。
- `assets/logos/`：两张项目表的官方 logo；科研项目保留横向字标，工具图标以48px展示。来源与缩略规则见`docs/project-logos.md`；新增项目时同步维护图片、表格和文件清单。
- `scripts/update_activity.py`：从GitHub读取仓库活动；没有Release时显示默认分支，不虚构版本号。
- `scripts/update_analytics.py`：采集项目级统计并按日期覆盖历史；`render_analytics.py`生成原生数字表格、克隆量细条及浅色/深色趋势图。统计区只保留榜单与图表，指标说明放在文档。
- 文末`Project analytics`默认折叠；自动采集本人全部公开非Fork仓库，表格与图表共用历史累计Clones降序前7名。`Cumulative clones`图展示已保存历史范围内的累计克隆量，不再使用每日值或7天限制；未上榜项目继续采集和保存历史。
- 每个有效日期的点为截至该日已保存日增量之和，缺失日期断开、不补零或虚构水平段，下一有效日期继续累计；包含最新暂定记录，与总表口径一致。每条曲线末个有效点和图例数值均对应总表累计Clones。
- 图例项目名和“· 累计值”位于同一SVG文字元素，间距4px，长名称适度缩略并保留完整标题。七色实线、PCHIP、醒目采样点和紧凑布局保持；横轴随历史跨度自动选择日期刻度。
- 榜单展示历史累计Clones、Views及当前Stars、Downloads。流量按已保存每日记录求和，同日期覆盖，不叠加API窗口或独立人数；最新已观测的当日部分数据也计入，API修订可使总数调整。Cloners/visitors/Forks仍保存但不展示。未知指标为破折号，已知零值为0，缺失日期不补零。
- `Recorded traffic totals · since 日期`标记当前在跟踪项目的最早已保存流量日期，不代表每个项目都有相同起点或已恢复建仓以来的全部历史。起点之前不可恢复的数据不作估算。
- `render_bar_assets`生成7个排名的浅深色细条，共14个固定路径，每次全部刷新。Clones单元格左对齐，让各条形起点固定；长度与累计榜首成比例，零值不画长度。
- `scripts/analytics_style.py`保存趋势图的七色高对比色盘；所有曲线为实线。`scripts/smooth_curve.py`用PCHIP保形插值平滑绘制，各真实点与缺失断点保留，不写入虚构数据。
- `scripts/project_catalog.py`：自动发现、分类和展示数量；新仓库无需再写入固定名单。未知项目归入Other projects，分类不影响采集。活动表仍保留单独的精选名单。
- 简介下的`Profile views`徽章使用Komarev第三方计数服务，无需Token，表示近似页面访问次数，不代表独立访客。
- `data/traffic_history.json`：公开的项目汇总历史，不含访问来源或页面细节。
- `.github/workflows/update-readme.yml`：每小时第17分钟更新活动和统计，也可手动触发；README、统计历史、SVG和文件清单一并提交。
- `docs/analytics.md`：Token配置、指标口径、异常处理及维护说明。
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
2. 手改README正文，同时更新题录JSON。两个自动更新脚本分别只改`ACTIVITY`和`ANALYTICS`标记区块及其数据、素材和清单。
3. 检查浅色/深色和移动端显示、图片及链接，更新公开文件清单后提交并推送。

独立学术主页：https://yihe-csu.github.io/（英文）和https://yihe-csu.github.io/zh.html（中文）；源码另在`F:/GitHub_Item/yihe-csu-profile`维护。两项目不共用生成器。
