# 平台之下 · 东南亚六国平台经济与劳动治理观察站

面向**泰国、越南、菲律宾、柬埔寨、老挝、缅甸**的平台经济与劳动治理研究看板：每日自动采集公开新闻与政策动态，沉淀研究资料、政策事件与官方法律文本，提供检索、时间轴、法律库与 AI 政策简报。

> ## 👉 在线看板（无需安装，直接打开）
>
> **<https://aubadeiovo912-gif.github.io/platform-work-monitor/>**
>
> 公开访问、每日云端自动更新；建议用 Chrome / Edge / Safari 打开，可直接保存到浏览器书签。

[![Pages](https://img.shields.io/badge/GitHub%20Pages-在线看板-f0932b)](https://aubadeiovo912-gif.github.io/platform-work-monitor/)
[![Actions](https://img.shields.io/github/actions/workflow/status/aubadeiovo912-gif/platform-work-monitor/daily-monitor.yml?branch=main&label=每日采集)](https://github.com/aubadeiovo912-gif/platform-work-monitor/actions)
[![Visibility](https://img.shields.io/badge/仓库-public-3aa76d)](https://github.com/aubadeiovo912-gif/platform-work-monitor)

---

## 一、看板有哪些功能

打开在线看板后，左侧导航共 **6 个页面**（进入页点击「点击了解」即可进入）：

| 页面 | 能做什么 |
|---|---|
| **研究总览** | 全站首页。顶部展示覆盖国家数与**收录条目总量**；六国卡片按全量口径显示各国条目数及「研究 · 新闻 · 事件」构成；另有研究与事件时间趋势、研究议题环形图、最新平台动态、最新研究资料、最近政策事件，以及「六国覆盖与相关法律」统计表。 |
| **研究资料库** | 统一检索**研究资料 + 新闻动态 + 政策事件**，支持关键词、国家、议题、类型筛选；每条保留原始来源链接；可一键**导出 CSV**。 |
| **相关法律** | 仅收录各国及区域层面的官方法律文本：已通过法律、立法草案、行政法规与规章、司法裁判文书、政府劳动咨询、国际劳工标准（公约/建议书）。按国家 Tab 与类型筛选，展示颁布/生效/修订时间与官方原文链接；新闻报道、律所解读、研究报告不进入本页。 |
| **政策事件时间轴** | 按年份与国家浏览历史政策事件，支持议题筛选，点击卡片可跳转该国时间轴。 |
| **动态监测** | 展示每日自动采集的新闻候选与官方/权威信息源目录；顶部绿色圆点显示**最近一次自动采集更新时间**（按访客所在时区），用于确认当天任务是否运行。 |
| **政策简报** | 选择国家、议题、报告类型（国别简报 / 专题简报 / 企业出海风险提示 / 六国比较）与时间范围，基于库内证据生成中文简报。支持 **AI 生成并打印/另存为 PDF**（OpenAI 兼容接口，Key 仅保存在本机浏览器）、复制文本、下载 TXT；不使用 AI 时也可生成结构化证据底稿并导出 Word。 |

> **数量口径说明**：全站「收录条目总量 / 六国卡片 / 覆盖表收录总量」均为**全量口径 = 研究资料 + 新闻动态 + 政策事件**；「相关法律」页的数字是独立的官方法律文本口径，不与上述总量混算。

## 二、数据从哪里来，多久更新一次

- **自动采集**：GitHub Actions 每天定时运行（UTC 00:15 ≈ 北京/新加坡 08:15），并由外部免费定时服务 **cron-job.org 每天 08:30（UTC+8）通过 `workflow_dispatch` 再叫醒一次**作为兜底；两条触发链路都做幂等去重，重复运行不会产生重复数据。
- **采集方式**：Google News RSS 定向检索 + 官方 RSS/Atom 直连 + 源目录域名驱动；经规则过滤、去重、分类后写入 SQLite，再重建静态看板并自动部署到 GitHub Pages。
- **更新可见性**：采集完成后，动态监测页的「最近自动采集更新时间」与各页面数量会自动刷新；看板所有数字均由数据库实时计算，无写死数值。
- **人工核验边界**：自动发现的新闻候选一律标记为「待人工核实」，不会自动等同于已核验事件；法律效力、适用范围、生效日期与司法结论须核对原始文件。

## 三、本地运行（Python 3.10+）

```bash
git clone https://github.com/aubadeiovo912-gif/platform-work-monitor.git
cd platform-work-monitor
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python seed_v4_materials.py        # 信息源目录 + 研究资料播种（幂等，CSV 缺失时跳过资料表）
python seed_history.py            # 政策事件时间轴（events.csv，缺失时用内置基线）
python seed_verified.py           # 已核验基线候选（articles_seed.csv）
python monitor.py --days 14 --dry-run   # 采集测试（不写库）
python monitor.py --days 7              # 正式采集并写入 data/monitor.sqlite3
python build_dashboard.py               # 生成 docs/index.html（单文件，可直接双击打开）
```

运行测试：

```bash
python -m pytest -q
```

> 政策简报的 Word 底稿由 `generate_brief.py` 生成（可选，依赖 `python-docx`，已在 requirements 中）；网页版 AI 简报无需本地 Key 之外的服务，Key 仅存于浏览器 localStorage。

## 四、目录结构

```
platform-work-monitor/
├── README.md                     # 本说明
├── requirements.txt              # Python 依赖
├── .gitignore
├── .github/workflows/
│   └── daily-monitor.yml         # 每日采集 + 重建 + 提交 + 部署工作流
├── monitor.py                    # 采集器：RSS/搜索 → 过滤去重分类 → SQLite
├── build_dashboard.py            # SQLite → docs/index.html 静态看板（前端全部内联）
├── generate_brief.py             # 政策简报 Word 证据底稿生成器（可选）
├── seed_v4_materials.py          # 播种：研究资料 + 信息源目录（工作流每次运行）
├── seed_history.py               # 播种：政策事件时间轴（工作流每次运行）
├── seed_verified.py              # 播种：已核验基线候选（工作流每次运行）
├── source_catalog.csv            # 60 条官方/权威信息源目录（含监测方式与备注）
├── research_materials.csv       # 研究资料种子数据
├── events.csv                    # 政策事件种子数据
├── articles_seed.csv             # 已核验新闻基线种子
├── gen_sea_map.py                # 由 assets/world.geo.json 生成东南亚矢量地图（工具脚本）
├── update_myanmar_laws.py        # 缅甸法律双链接一次性迁移脚本（已执行，保留备查）
├── data/
│   └── monitor.sqlite3           # 运行数据库（Actions 自动更新并提交）
├── docs/
│   ├── index.html                # 看板成品（GitHub Pages 入口，Actions 重建并提交）
│   └── archive/                  # 历史版本文档（旧 README、V4 导入与部署记录）
├── assets/
│   ├── bg-sea.jpg                # 看板背景图
│   ├── sea-map-full.svg          # 看板使用的东南亚地图（内联进 HTML）
│   ├── sea-map.svg               # 地图源文件
│   └── world.geo.json            # 地图底图数据
└── tests/
    └── test_monitor.py           # 单元测试
```

> 为保证每日自动采集稳定，`monitor.py`、`build_dashboard.py`、三个 `seed_*.py` 与根目录 CSV 均保留在仓库根目录（脚本按自身所在目录定位数据与资产）；历史文档统一归档到 `docs/archive/`。

## 五、GitHub Actions 与 Pages 部署

- **定时**：工作流 `daily-monitor.yml` 内置 `cron: '15 0 * * *'`（UTC，GitHub 定时可能延迟）；外部 cron-job.org 每天 08:30（UTC+8）调用 `workflow_dispatch` 兜底。
- **手动触发**：仓库 **Actions → Daily six-country platform-work monitor → Run workflow**。
- **工作流步骤**：安装依赖 → 播种资料/信息源/事件/基线 → 采集去重（部分源失败仍重建看板）→ 重建看板 → 上传日志与数据库 artifact（保留 14 天）→ 提交数据库与 `docs/index.html`（带重试与 rebase）→ 写运行摘要。
- **Pages**：`Settings → Pages → Deploy from a branch → main / /docs`，部署后访问 <https://aubadeiovo912-gif.github.io/platform-work-monitor/>。
- **权限**：`Settings → Actions → General → Workflow permissions → Read and write permissions`。

## 六、数据来源与合规边界

- 自动采集以公开 RSS / 搜索发现为主，不等同于直连所有政府 API；`source_registry` 中的 URL 不代表每个网站都已接入实时 RSS。
- 多语种关键词提升召回，但不保证覆盖全部本土语言材料；候选内容须人工核验。
- 公开展示以必要摘要与原始链接为主，遵守来源网站条款，不批量复制受版权保护的全文。
- AI 政策简报为基于库内证据的辅助草稿，Key 仅保存在使用者本地浏览器，不写入仓库或服务器；正式政策判断与法律结论需结合原始文件与专业意见。

## 七、技术栈

Python 3.10+ · SQLite · 原生 HTML/CSS/JavaScript 单文件看板 · GitHub Actions · GitHub Pages · Google News RSS / 官方 RSS · OpenAI 兼容接口（可选）。
