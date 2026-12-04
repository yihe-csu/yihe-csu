# Project logos

The Research software and Developer tools tables use existing official artwork, stored locally in `assets/logos/`. Each logo links to its project's repository. Project names and resource links remain native text in the next column.

Research wordmarks are proportionally downsampled to at most 448 pixels, with white backing to keep their dark lettering readable in both GitHub themes. Tool PNGs are proportionally downsampled to at most 192 pixels; AgentNotifier's original SVG is copied unchanged. No artwork is cropped or stretched. The README displays research logos at 112 pixels wide and tool icons at 48 pixels wide. These static assets require no runtime image library or external image host.

The originals were checked against these public Git blob IDs on 2026-12-04. Matching local copies were used where available; the remaining originals came from the same official repositories.

| Project | Official source | Original Git blob | Local asset |
| --- | --- | --- | --- |
| CoProjNet | [docs/logo.png](https://github.com/yihe-csu/CoProjNet/blob/main/docs/logo.png) | `af03c68f16a6ac9efccbb6bb61baa263a3adff44` | `assets/logos/coprojnet.png` |
| SAGE | [docs/imgs/SAGE_Logo.png](https://github.com/yihe-csu/SAGE/blob/main/docs/imgs/SAGE_Logo.png) | `e5fd357f7fda70bb84b82a00f0c1f75b9813b711` | `assets/logos/sage.png` |
| stEDGE | [docs/Logo.png](https://github.com/yihe-csu/stEDGE/blob/main/docs/Logo.png) | `ee5914ac6368d4f4a871d2f162b8c6c2d12b8f5b` | `assets/logos/stedge.png` |
| NicheMap | [docs/imgs/NicheMap_logo.png](https://github.com/yihe-csu/NicheMap/blob/main/docs/imgs/NicheMap_logo.png) | `dd0f524a14008bb4361bf857f94e2bcef0c71cf1` | `assets/logos/nichemap.png` |
| AgentBar | [docs/logo.jpg](https://github.com/yihe-csu/AgentBar/blob/main/docs/logo.jpg) | `d3e2be2788db46c9d0db9f4936a981332ac922e4` | `assets/logos/agentbar.png` |
| GravityHUD | [docs/logo.png](https://github.com/yihe-csu/GravityHUD/blob/main/docs/logo.png) | `a5861b86719ee5cbd3ac85a6f188c5313d3494fa` | `assets/logos/gravityhud.png` |
| CodexHUD | [docs/logo.png](https://github.com/yihe-csu/CodexHUD/blob/main/docs/logo.png) | `323857da841336c9220496b8465880652b788222` | `assets/logos/codexhud.png` |
| AgentNotifier | [docs/logo.svg](https://github.com/yihe-csu/AgentNotifier/blob/main/docs/logo.svg) | `29036dd0990bdc25fdf8a797515f8e8d14eca094` | `assets/logos/agentnotifier.svg` |

When a logo changes upstream, review the replacement, regenerate a small proportional asset, update this source record and refresh `MANIFEST.json`. Keep the logo assets committed before publishing README references to them. The activity/analytics updaters do not manage these manually maintained project tables.
