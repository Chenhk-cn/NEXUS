# NEXUS

**Nuclear EXFOR/ENDF Xplorer Unified Suite**

NEXUS 是一款桌面端核截面数据检索与可视化工具，用于查询、对比和导出 IAEA EXFOR（实验）与 ENDF（评价）数据库中的核反应截面数据。

NEXUS is a desktop-based nuclear cross-section data retrieval and visualization tool for querying, comparing, and exporting nuclear reaction cross-section data from the IAEA EXFOR (experimental) and ENDF (evaluated) databases.

## 功能特性

- **单反应检索** — 输入靶核、反应道、物理量，检索 EXFOR 实验数据或 ENDF 评价数据
- **批量检索** — 一次提交多条反应道，批量获取 ENDF 评价截面
- **交互式绘图** — 基于 Matplotlib 的科学绘图，支持误差棒、对数/线性坐标切换、图例拖拽
- **单位转换** — 能量单位（eV / keV / MeV）与截面单位（b / mb / μb / nb）自由切换
- **数据表格** — 分页展示数值数据，支持按作者/年份分组
- **多格式导出** — 数据表导出为 CSV / TXT / Markdown / LaTeX；图表导出为 PNG / SVG / PDF
- **自定义数据** — 手动输入截面数据，与检索结果叠加对比
- **误差对比分析** — 实验数据与评价数据（或评价与评价）之间的相对/绝对误差分析，含插值与统计摘要
- **智能补全** — 靶核、反应道、物理量输入框支持 API 驱动的自动补全

## 项目结构

```
NEXUS/
├── main.py                  # 程序入口
├── requirements.txt         # Python 依赖
├── app/
│   ├── application.py       # 应用主类，窗口与页面管理
│   └── styles/
│       └── theme.qss        # QSS 主题样式
├── core/
│   ├── api_client.py        # IAEA API 客户端（单例）
│   ├── data_processor.py    # 数据解析、归一化与去重
│   ├── reaction_formatter.py # 核反应标签格式化
│   └── unit_converter.py    # 能量与截面单位转换
├── models/
│   ├── nuclear_data.py      # NuclearDataSet / CustomData 数据模型
│   └── search_params.py     # 检索参数模型
├── resources/
│   └── NEXUS.jpg            # 模式选择页背景图
├── ui/
│   ├── components/          # 可复用 UI 组件
│   ├── dialogs/             # 对话框（自定义数据 / 误差对比）
│   ├── pages/               # 页面（模式选择 / 单检索 / 批量检索 / 结果页）
│   └── plotting/            # Matplotlib 绑定与绘图逻辑
└── workers/                 # QThread 异步检索工作线程
```

## 安装与运行

### 环境要求

- Python >= 3.10
- 网络连接（需访问 IAEA NDS API）

### 安装依赖

```bash
pip install -r requirements.txt
```

### 启动应用

```bash
python main.py
```

## 依赖说明

| 依赖包 | 用途 |
|--------|------|
| PySide6 >= 6.5.0 | Qt GUI 框架 |
| matplotlib >= 3.7.0 | 科学绘图 |
| numpy >= 1.24.0 | 数值计算 |
| pandas >= 2.0.0 | 数据处理 |
| requests >= 2.28.0 | HTTP 请求 |
| beautifulsoup4 >= 4.12.0 | HTML/XML 解析 |
| lxml >= 4.9.0 | XML 解析后端 |

## 数据来源

- [IAEA NDS EXFOR](https://www-nds.iaea.org/exfor/) — 实验核反应截面数据库
- [IAEA NDS ENDF](https://www-nds.iaea.org/endf/) — 评价核反应截面数据库

## 许可证

MIT License
