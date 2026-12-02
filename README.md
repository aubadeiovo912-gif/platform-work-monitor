# 平台之下 · 东南亚六国平台经济与劳动治理观察站（V4.3）

面向泰国、越南、菲律宾、柬埔寨、老挝、缅甸的**平台经济与劳动治理**研究资料库与自动监测系统。
链路：**GitHub Actions 定时任务 → Google News RSS 定向检索 + 官方 RSS 直连 → 规则过滤/去重/分类 → SQLite → 重建静态看板 → GitHub Pages**。

> 自动发现的新闻候选一律标记为「待人工核实」，不会自动变成已核验事件；法律效力、适用范围、生效日期与司法结论必须核对原始文件。

## 本版本（V4.3）做了什么

- **六国官方信息源扩充**：`source_catalog.csv` 由 42 条增至 60 条，补齐各国劳动主管部门、社保机构、交通/网约车监管、立法机构、官方新闻机构与本土媒体（详见下表）。
- **采集器源驱动**：`monitor.py` 运行时把 `source_registry` 中活跃的非候选源域名自动合并进 `site:` 定向查询；新增 **官方 RSS/Atom 直连通道**（已验证菲律宾 DOLE 官方 RSS），并支持 RSS/Atom 自动解析。
- **定时采集可靠性加固**：
  - 工作流增加 `workflow_dispatch` 手动触发与 `push: main` 触发（bot 自身提交不递归触发）；
  - 采集步骤 `continue-on-error`，**部分源失败仍重建看板并提交**，全部源失败才让任务变红；
  - 提交/推送带 3 次重试与 `git pull --rebase`；
  - 每次运行上传 `monitor_run.log` 与数据库为 artifact（保留 14 天），并把采集摘要写入 Actions Step Summary；
  - 任务超时 30 分钟、`concurrency` 防并发、`PYTHONUNBUFFERED` 日志实时输出。
- **种子可复现**：`seed_history.py` 从 `events.csv` 幂等导入（缺失时用内置基线兜底）；`seed_verified.py` 从 `articles_seed.csv` 导入；`seed_v4_materials.py` 在 `research_materials.csv` 缺失时跳过资料表但仍播种信息源，保证全新仓库 Actions 不中断。
- **建表兜底**：`monitor.connect()` 现在会创建 `events` 表，全新数据库也能正常构建看板。

## 六国官方/权威信息源（节选，完整见 `source_catalog.csv`）

| 国家 | 劳动/社保主管 | 交通/监管/立法/官方媒体 |
|---|---|---|
| 泰国 | MOL `mol.go.th`、SSO `sso.go.th` | NHRC、国会、皇家公报、PRD |
| 越南 | MOLISA `molisa.gov.vn`、VSS `vss.gov.vn`、VBPL `vbpl.vn` | 政府门户 `news.gov.vn`、国会 `quochoi.vn` |
| 菲律宾 | DOLE `dole.gov.ph`（**官方 RSS 直连**）、OSHC、SSS、PhilHealth | LTFRB（网约车/配送监管）、DOTr、Radyo Pilipinas |
| 柬埔寨 | MLVT `mlvt.gov.kh`、NSSF `nssf.gov.kh` | CDC、Khmer Times |
| 老挝 | MLSW `molsw.gov.la`、LSSO `lsso.gov.la` | KPL 通讯社、国会 |
| 缅甸 | MOL `mol.gov.mm`、MSWRR | MNA 官方新闻局、BNI、Eleven Myanmar |
| 区域 | ILO、Fairwork、ITUC、e-Conomy SEA | — |

> 监测方式分两类并在目录中如实标注：**官方 RSS 直连**（已验证可解析）与 **Google News `site:` 定向检索**（搜索引擎索引，不等于直连该网站数据库）。缅甸 BNI 等站点 robots 禁止自动抓取，仅走搜索引擎定向检索，不做直连抓取。

## 本地运行（Python 3.10+）

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python seed_v4_materials.py        # 信息源目录 + 研究资料（CSV 存在时）
python seed_history.py             # 政策事件时间轴
python seed_verified.py           # 已核验基线候选
python monitor.py --days 14 --dry-run   # 采集测试（不写库）
python monitor.py --days 7               # 正式采集
python build_dashboard.py          # 生成 docs/index.html
```

运行测试：`python -m pytest -q`

## GitHub Actions 定时采集

- 定时：`cron: '15 0 * * *'`（UTC 00:15 ≈ 北京/新加坡 08:15；GitHub 定时可能延迟，不保证精确到分钟）。
- 手动：仓库 **Actions → Daily six-country platform-work monitor → Run workflow**。
- 工作流步骤：安装依赖 → 播种资料/信息源/事件/基线 → 采集去重 → 重建看板 → 上传日志与数据库 artifact → 提交数据库与 `docs/index.html` → 写摘要 → 采集全失败时标记失败。

### 首次部署清单

1. 仓库已推送，确认 `.github/workflows/daily-monitor.yml` 存在。
2. **Settings → Actions → General → Workflow permissions → Read and write permissions**，保存。
3. **Actions** 页手动运行一次，检查各步骤与 `monitor_run.log` artifact。
4. **Settings → Pages → Build and deployment → Deploy from a branch → main / /docs**，保存后访问生成的 Pages 网址。
5. 连续观察一周：任务成功率、各国查询返回、扫描量、有效候选率、重复率、人工核验通过率（见 `自动监测部署说明_V4.2.md`）。

## 目录结构

```
monitor.py                 # 采集器：GNews RSS + 官方直连 feed + 源目录驱动
build_dashboard.py         # SQLite → docs/index.html 静态看板
seed_v4_materials.py       # 研究资料 + 信息源目录播种（幂等）
seed_history.py            # 政策事件播种（events.csv / 内置基线）
seed_verified.py           # 已核验基线候选播种
source_catalog.csv         # 信息源目录（60 条，含监测方式与备注）
research_materials.csv     # 143 条用户导入研究资料（代码优先仓库待同步）
events.csv                 # 27 条事件导出（代码优先仓库待同步）
data/monitor.sqlite3       # 运行数据库（Actions 自动生成并提交）
docs/index.html            # 看板（Actions 重建并提交）
.github/workflows/         # 定时工作流
tests/                     # 单元测试
```

## 数据同步说明（代码优先仓库）

本次在云主机代码优先建仓时，以下**仅存于原 Mac 工作副本的文件**待 Mac 恢复后补传，补传后 Actions 会自动播种并重建看板：

- `research_materials.csv`（143 条研究资料）、`events.csv`（27 条事件）；
- `app.py`（Streamlit 本地看板，可选）、根目录历史 HTML 快照与 V4.0 文档；
- 原始 `data/monitor.sqlite3`（非必须，Actions 可由 CSV 重建）。

## 边界与合规

- 自动采集以公开 RSS/搜索发现为主，不等同于直连所有政府 API；`source_registry` 中的 URL 不代表每个网站已接入实时 RSS。
- 多语种关键词提升召回，但不保证覆盖全部本土语言材料；候选须人工核验。
- 公开展示以必要摘要与原始链接为主，遵守来源网站条款，不批量复制受版权保护全文。
- 本系统不接入 AI API；自动分类/摘要为规则层面的初步处理，AI 简报需后续服务端接入并保持「待核验建议」定位。
