# Yi He (何熠)

Ph.D. student at **Central South University**. I develop interpretable computational methods for spatial transcriptomics and work on datacenter networking and communication optimization for distributed training.

<p>
  <a href="https://yihe-csu.github.io"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/badges/website-dark.svg"><img src="./assets/badges/website-light.svg" height="36" alt="Academic Website · yihe-csu.github.io"></picture></a>&nbsp;
  <a href="https://yihe-csu.github.io/zh.html"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/badges/website-zh-dark.svg"><img src="./assets/badges/website-zh-light.svg" height="36" alt="中文主页"></picture></a>&nbsp;
  <a href="https://orcid.org/0009-0005-7430-428X"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/badges/orcid-dark.svg"><img src="./assets/badges/orcid-light.svg" height="36" alt="ORCID"></picture></a>&nbsp;
  <a href="mailto:yihe_csu@csu.edu.cn"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/badges/email-dark.svg"><img src="./assets/badges/email-light.svg" height="36" alt="Email"></picture></a>
</p>

<p>
  <img src="https://komarev.com/ghpvc/?username=yihe-csu&amp;label=Profile+views&amp;color=64748b&amp;style=flat-square" alt="Profile views" align="absmiddle">&nbsp;&nbsp;·&nbsp;&nbsp;<a href="#research">Research</a> · <a href="#research-software">Research software</a> · <a href="#developer-tools">Developer tools</a> · <a href="#publications-and-manuscripts">Full paper list</a>
</p>

> **Recent (2026):** **CoProjNet** [preprint](https://doi.org/10.64898/2026.12.20.775671) on *bioRxiv* ([code](https://github.com/yihe-csu/CoProjNet), [docs](https://coprojnet-tutorials.readthedocs.io/en/latest/), [data](https://doi.org/10.6084/m9.figshare.35214241)) · **QuietPath** published in *Computer Networks* · **SAGE** published in *Advanced Science* · **CoLB** accepted at *ISPA 2026* · **stEDGE** preprint on *bioRxiv* · Released **AgentBar**, **GravityHUD**, **CodexHUD** & **AgentNotifier**.

### Research

- **Spatial transcriptomics & computational biology:** spatial domains, tissue hierarchies, transition interfaces and neuronal projection prediction.
- **Datacenter networks & distributed training:** PFC-aware load balancing, RDMA and synchronization-sensitive communication.

#### Spatial transcriptomics

<table>
  <tr>
    <td width="176"><a href="./assets/research/sage-full.webp"><img src="./assets/research/sage.webp" width="176" alt="SAGE method overview"></a></td>
    <td><strong><a href="https://doi.org/10.1002/advs.202520333">SAGE: Spatially Aware Gene Selection and Dual-View Embedding Fusion for Domain Identification in Spatial Transcriptomics</a></strong><br><em>Advanced Science, 2026</em> · Published<br><a href="https://doi.org/10.1002/advs.202520333">Paper</a> · <a href="https://github.com/yihe-csu/SAGE">Code</a> · <a href="./assets/research/sage-full.webp">Figure</a></td>
  </tr>
  <tr>
    <td width="176"><a href="./assets/research/stedge-full.webp"><img src="./assets/research/stedge.webp" width="176" alt="stEDGE method overview"></a></td>
    <td><strong><a href="https://doi.org/10.64898/2026.09.15.751915">stEDGE enables edge-guided multiscale reconstruction of hierarchical spatial domains and transition interfaces in spatial transcriptomics</a></strong><br><em>bioRxiv, 2026</em> · Preprint<br><a href="https://doi.org/10.64898/2026.09.15.751915">Paper</a> · <a href="https://github.com/yihe-csu/stEDGE">Code</a> · <a href="https://stedge-tutorials.readthedocs.io/en/latest/">Docs</a> · <a href="./assets/research/stedge-full.webp">Figure</a></td>
  </tr>
  <tr>
    <td width="176"><a href="./assets/research/coprojnet-full.webp"><img src="./assets/research/coprojnet.webp" width="176" alt="CoProjNet method overview"></a></td>
    <td><strong><a href="https://doi.org/10.64898/2026.12.20.775671">Inferring multi-target neuronal projection patterns from spatial transcriptomics with CoProjNet</a></strong><br><em>bioRxiv, 2026</em> · Preprint · Shuqi Chen, <strong>Yi He</strong><sup>*</sup>, Jianxin Wang<br><a href="https://doi.org/10.64898/2026.12.20.775671">Paper</a> · <a href="https://github.com/yihe-csu/CoProjNet">Code</a> · <a href="https://coprojnet-tutorials.readthedocs.io/en/latest/">Docs</a> · <a href="https://doi.org/10.6084/m9.figshare.35214241">Data</a> · <a href="./assets/research/coprojnet-full.webp">Figure</a></td>
  </tr>
</table>

#### Datacenter networks

| Paper | Venue / status |
| --- | --- |
| **RLB** · [Enhancing Load Balancing With In-Network Recirculation to Prevent Packet Reordering in Lossless Data Centers](https://doi.org/10.1109/TNET.2024.3403671) | ToN 2024 · Published; [ICPP 2023 version](https://doi.org/10.1145/3605573.3605617) |
| **TaLB** · [Tensor-aware Load Balancing for Distributed DNN Training Acceleration](https://ieeexplore.ieee.org/document/10682910/) | IWQoS 2024 · Published |
| **CLB** · [A Novel Load Balancing Scheme Based on PFC Prediction in Lossless Datacenter Networks](https://doi.org/10.22967/HCIS.2024.14.059) | HCIS 2024 · Published |
| **CoLB** · Collective-Aware Load Balancing for RDMA Networks | [ISPA 2026 · ANS Special Session · Accepted](https://ieee-ai-for-science.org/2026/ispa/ISPA_Accepted_Paper_List.php) |
| **QuietPath** · [Synchronization-Aware Path Exposure Control for Distributed Training](https://doi.org/10.1016/j.comnet.2026.113040) | Computer Networks 2026 · Published |

**Under review:** IteraPred and StepStagger. The **TaLB journal extension** is in second-round review. Full titles and author lists are included below, or browse the [interactive paper gallery & BibTeX](https://yihe-csu.github.io/#yp-spatial).

### Research software

| Logo | Project | What it does |
| :---: | --- | --- |
| [<img src="./assets/logos/coprojnet.png" width="112" alt="CoProjNet logo">](https://github.com/yihe-csu/CoProjNet) | **CoProjNet**<br>[Code](https://github.com/yihe-csu/CoProjNet) · [Docs](https://coprojnet-tutorials.readthedocs.io/en/latest/) · [Data](https://doi.org/10.6084/m9.figshare.35214241) | Neuronal projection prediction, spatial mapping and unmeasured-target candidate prioritization |
| [<img src="./assets/logos/sage.png" width="112" alt="SAGE logo">](https://github.com/yihe-csu/SAGE) | **SAGE**<br>[Code](https://github.com/yihe-csu/SAGE) | Spatially aware gene selection and dual-view spatial domain identification |
| [<img src="./assets/logos/stedge.png" width="112" alt="stEDGE logo">](https://github.com/yihe-csu/stEDGE) | **stEDGE**<br>[Code](https://github.com/yihe-csu/stEDGE) · [Docs](https://stedge-tutorials.readthedocs.io/en/latest/) | Boundary-guided tissue hierarchies and transition interfaces |
| [<img src="./assets/logos/nichemap.png" width="112" alt="NicheMap logo">](https://github.com/yihe-csu/NicheMap) | **NicheMap**<br>[Code](https://github.com/yihe-csu/NicheMap) · [Docs](https://nichemap-tutorials.readthedocs.io/en/latest/) | Spatial niche identification and cell-type neighborhood analysis |

### Developer tools

| Logo | Project | What it does |
| :---: | --- | --- |
| [<img src="./assets/logos/agentbar.png" width="48" alt="AgentBar logo">](https://github.com/yihe-csu/AgentBar) | **AgentBar**<br>[Code](https://github.com/yihe-csu/AgentBar) · [Releases](https://github.com/yihe-csu/AgentBar/releases) | Windows taskbar monitor for Antigravity and Codex quotas and task status |
| [<img src="./assets/logos/gravityhud.png" width="48" alt="GravityHUD logo">](https://github.com/yihe-csu/GravityHUD) | **GravityHUD**<br>[Code](https://github.com/yihe-csu/GravityHUD) · [Releases](https://github.com/yihe-csu/GravityHUD/releases) | Lightweight Antigravity title-bar HUD for local quota and usage visibility |
| [<img src="./assets/logos/codexhud.png" width="48" alt="CodexHUD logo">](https://github.com/yihe-csu/CodexHUD) | **CodexHUD**<br>[Code](https://github.com/yihe-csu/CodexHUD) · [Releases](https://github.com/yihe-csu/CodexHUD/releases) | Native Windows Codex HUD for quota and session usage visibility |
| [<img src="./assets/logos/agentnotifier.svg" width="48" alt="AgentNotifier logo">](https://github.com/yihe-csu/AgentNotifier) | **AgentNotifier**<br>[Code](https://github.com/yihe-csu/AgentNotifier) | Mobile notifications for Codex and Antigravity progress, completion, approval prompts and quota status |

### Latest releases & activity

<!-- ACTIVITY:START -->
| Repository | Category | Latest | Updated | Stars |
| --- | --- | --- | --- | ---: |
| [**SAGE**](https://github.com/yihe-csu/SAGE) | Research software | [`v1.2.0`](https://github.com/yihe-csu/SAGE/releases/tag/v1.2.0) | `2026-12-24` | 1 |
| [**stEDGE**](https://github.com/yihe-csu/stEDGE) | Research software | [`v1.1.2`](https://github.com/yihe-csu/stEDGE/releases/tag/v1.1.2) | `2026-12-17` | 2 |
| [**CoProjNet**](https://github.com/yihe-csu/CoProjNet) | Research software | [`v0.1.0`](https://github.com/yihe-csu/CoProjNet/releases/tag/v0.1.0) | `2026-12-06` | 0 |
| [**AgentNotifier**](https://github.com/yihe-csu/AgentNotifier) | AI developer tool | `main` | `2026-12-03` | 1 |
| [**AgentBar**](https://github.com/yihe-csu/AgentBar) | AI developer tool | [`v1.0.0`](https://github.com/yihe-csu/AgentBar/releases/tag/v1.0.0) | `2026-12-03` | 1 |
| [**GravityHUD**](https://github.com/yihe-csu/GravityHUD) | AI developer tool | [`v1.3.0`](https://github.com/yihe-csu/GravityHUD/releases/tag/v1.3.0) | `2026-12-03` | 1 |
| [**CodexHUD**](https://github.com/yihe-csu/CodexHUD) | AI developer tool | [`v1.1.1`](https://github.com/yihe-csu/CodexHUD/releases/tag/v1.1.1) | `2026-12-02` | 1 |

<sub>Updated automatically via GitHub Actions · 2026-12-25 UTC</sub>
<!-- ACTIVITY:END -->

### Publications and manuscripts

<details>
<summary>Full list — 12 publication and manuscript entries</summary>

#### Spatial transcriptomics and computational biology

1. **[SAGE: Spatially Aware Gene Selection and Dual-View Embedding Fusion for Domain Identification in Spatial Transcriptomics](https://doi.org/10.1002/advs.202520333)**  
   **Yi He**, Yunpei Xu, Liqing Ding, Hong-Dong Li, Yaohang Li, Shaokai Wang.  
   *Advanced Science, 2026* · **Published**. [Code](https://github.com/yihe-csu/SAGE).

2. **[stEDGE enables edge-guided multiscale reconstruction of hierarchical spatial domains and transition interfaces in spatial transcriptomics](https://doi.org/10.64898/2026.09.15.751915)**  
   **Yi He**, Shuqi Chen, Liqing Ding, Ruimin He, Xiaoqing Peng, Guihua Duan, Honglin Zhu, Hong-Dong Li, Shaokai Wang, Jianxin Wang.  
   *bioRxiv, 2026* · **Preprint**. [Code](https://github.com/yihe-csu/stEDGE) · [Docs](https://stedge-tutorials.readthedocs.io/en/latest/).

3. **[Inferring multi-target neuronal projection patterns from spatial transcriptomics with CoProjNet](https://doi.org/10.64898/2026.12.20.775671)**  
   Shuqi Chen, **Yi He**<sup>\*</sup>, Jianxin Wang.  
   *bioRxiv, 2026* · **Preprint**. [Code](https://github.com/yihe-csu/CoProjNet) · [Docs](https://coprojnet-tutorials.readthedocs.io/en/latest/) · [Data](https://doi.org/10.6084/m9.figshare.35214241).

#### Datacenter networks and distributed training

1. **[A Novel Load Balancing Scheme Based on PFC Prediction in Lossless Datacenter Networks](https://doi.org/10.22967/HCIS.2024.14.059)**  
   Jin Wang, **Yi He**, Wangqing Luo, Shuying Rao, Jinbin Hu.  
   *Human-centric Computing and Information Sciences, 2024* · **Published**.

2. **[RLB: Reordering-Robust Load Balancing in Lossless Datacenter Networks](https://doi.org/10.1145/3605573.3605617)**  
   Jinbin Hu, **Yi He**, Jin Wang, Wangqing Luo, Jiawei Huang.  
   *ICPP, 2023* · **Published**.

3. **[Enhancing Load Balancing With In-Network Recirculation to Prevent Packet Reordering in Lossless Data Centers](https://doi.org/10.1109/TNET.2024.3403671)**  
   Jinbin Hu, **Yi He**, Wangqing Luo, Jiawei Huang, Jin Wang.  
   *IEEE/ACM Transactions on Networking, 2024* · **Published**. Journal extension of the ICPP 2023 paper.

4. **[TaLB: Tensor-aware Load Balancing for Distributed DNN Training Acceleration](https://ieeexplore.ieee.org/document/10682910/)**  
   Jinbin Hu, **Yi He**, Wangqing Luo, Jiawei Huang, Jianxin Wang, Jin Wang.  
   *IEEE/ACM IWQoS, 2024* · **Published**.

5. **Enhanced Tensor-aware Load Balancing with BRT-driven Bandwidth Allocation to Accelerate Distributed DNN Training**  
   Jinbin Hu, **Yi He**, Wangqing Luo, Jiawei Huang, Jianxin Wang, Jin Wang.  
   *IEEE/ACM Transactions on Networking* · **Under review (second round)**. Journal extension of the IEEE/ACM IWQoS 2024 paper.

6. **CoLB: Collective-Aware Load Balancing for RDMA Networks**  
   Wangqing Luo, Jinbin Hu, **Yi He**, Pradip Kumar Sharma, Jin Wang.  
   *ISPA 2026 · ANS Special Session* · **Accepted**. [Acceptance notice](https://ieee-ai-for-science.org/2026/ispa/ISPA_Accepted_Paper_List.php).

7. **[QuietPath: Synchronization-Aware Path Exposure Control for Distributed Training](https://doi.org/10.1016/j.comnet.2026.113040)**  
   Jifang Rong, Chengke Ran, Fengjuan Zhang, **Yi He**, Xuchong Liu, Qiangying Xiao, Hua Sun.  
   *Computer Networks, 2026* · **Published**.

8. **IteraPred: Iteration-Aware Predictive Load Balancing for Distributed DNN Training**  
   **Yi He** et al.  
   **Under review**.

9. **StepStagger: Proactive Sender-side Burst Shaping for Synchronous Distributed Training**  
   **Yi He** et al.  
   **Under review**.

</details>

### Collaboration

I welcome discussions on interpretable spatial transcriptomics, neuronal projection prediction, RDMA load balancing and communication optimization for distributed training. Reach me at [yihe_csu@csu.edu.cn](mailto:yihe_csu@csu.edu.cn), visit my [academic website](https://yihe-csu.github.io), or explore my projects on [GitHub](https://github.com/yihe-csu).

<details>
<summary><strong>Project analytics</strong></summary>

<!-- ANALYTICS:START -->
<sub>Recorded traffic totals · since 2026-11-19</sub>

| Repository | Clones | Views | Stars | Downloads |
| --- | :--- | ---: | ---: | ---: |
| [yihe-csu](https://github.com/yihe-csu/yihe-csu) | <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/analytics/clones-1-dark.svg"><img src="./assets/analytics/clones-1-light.svg" width="48" height="4" alt=""></picture> **936** | 26 | 1 | 0 |
| [yihe-csu.github.io](https://github.com/yihe-csu/yihe-csu.github.io) | <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/analytics/clones-2-dark.svg"><img src="./assets/analytics/clones-2-light.svg" width="48" height="4" alt=""></picture> **315** | 11 | 1 | 0 |
| [stEDGE](https://github.com/yihe-csu/stEDGE) | <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/analytics/clones-3-dark.svg"><img src="./assets/analytics/clones-3-light.svg" width="48" height="4" alt=""></picture> **128** | 36 | 2 | 0 |
| [GravityHUD](https://github.com/yihe-csu/GravityHUD) | <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/analytics/clones-4-dark.svg"><img src="./assets/analytics/clones-4-light.svg" width="48" height="4" alt=""></picture> **127** | 42 | 1 | 2 |
| [CoProjNet_Tutorials](https://github.com/yihe-csu/CoProjNet_Tutorials) | <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/analytics/clones-5-dark.svg"><img src="./assets/analytics/clones-5-light.svg" width="48" height="4" alt=""></picture> **123** | 52 | 1 | 0 |
| [SAGE](https://github.com/yihe-csu/SAGE) | <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/analytics/clones-6-dark.svg"><img src="./assets/analytics/clones-6-light.svg" width="48" height="4" alt=""></picture> **117** | 51 | 1 | 3 |
| [CodexHUD](https://github.com/yihe-csu/CodexHUD) | <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/analytics/clones-7-dark.svg"><img src="./assets/analytics/clones-7-light.svg" width="48" height="4" alt=""></picture> **113** | 17 | 1 | 2 |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/analytics/traffic-dark.svg">
  <img src="./assets/analytics/traffic-light.svg" alt="Recorded cumulative clones across saved history for the top repositories; legend values match the cumulative table; gaps mark unobserved dates" width="760">
</picture>
<!-- ANALYTICS:END -->

</details>
