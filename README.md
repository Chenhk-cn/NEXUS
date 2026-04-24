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
- **AI 文献搜索** — 基于 Crossref + AI 大模型，自动补全缺失的 DOI 和文献引用信息
- **文献导出** — 将选中数据的参考文献导出为 BibTeX 或 TXT 格式

## AI 文献搜索

NEXUS 集成了 AI 辅助文献搜索功能，解决 EXFOR 数据库中大量实验数据缺少 DOI 的问题。

### 工作原理

1. **Crossref 优先** — 通过 Crossref 搜索 API，利用论文标题、作者、年份直接查询，获取经过验证的真实 DOI 和完整引用信息（期刊、卷号、页码）
2. **AI 兜底** — 对于 Crossref 中找不到的非正式出版物（会议摘要、技术报告等），调用 AI 大模型补全文献类型和出处信息
3. **DOI 验证** — AI 返回的 DOI 通过 Crossref 二次验证，未通过验证的标记为 "unverified"

### 使用方式

1. 在单反应搜索页面勾选 **"启用AI文献搜索"**
2. 点击 **⚙** 按钮配置 AI 服务（API URL、API Key、模型名称）
3. 正常搜索，系统自动补全缺失 DOI
4. 勾选数据后点击 **"导出文献"** 按钮导出引用

### 支持的 AI 服务

所有 OpenAI 兼容 API 均可使用：

| 服务商 | API URL | 模型示例 |
|--------|---------|----------|
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat` |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o` |
| 通义千问 | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` |
| Moonshot | `https://api.moonshot.cn/v1` | `moonshot-v1-8k` |
| SiliconFlow | `https://api.siliconflow.cn/v1` | 多模型可选 |

### 安全说明

- API Key 存储在项目根目录的 `nexus_ai_config.json` 中，该文件已加入 `.gitignore`
- API Key **不会**被提交到版本控制系统
- 非 AI 设置（URL、模型名称等）存储在系统配置目录中

## 项目结构

```
NEXUS/
├── main.py                  # 程序入口
├── requirements.txt         # Python 依赖
├── nexus_ai_config.json     # AI API 配置（自动生成，已 gitignore）
├── app/
│   ├── application.py       # 应用主类，窗口与页面管理
│   └── styles/
│       └── theme.qss        # QSS 主题样式
├── core/
│   ├── ai_client.py         # AI/Crossref 文献搜索客户端
│   ├── api_client.py        # IAEA API 客户端（单例）
│   ├── data_processor.py    # 数据解析、归一化与去重
│   ├── reaction_formatter.py # 核反应标签格式化
│   ├── ref_exporter.py      # 文献引用导出（BibTeX / TXT）
│   ├── settings.py          # 持久化配置管理
│   └── unit_converter.py    # 能量与截面单位转换
├── models/
│   ├── nuclear_data.py      # NuclearDataSet / CustomData 数据模型
│   └── search_params.py     # 检索参数模型
├── resources/
│   └── NEXUS.jpg            # 模式选择页背景图
├── ui/
│   ├── components/          # 可复用 UI 组件
│   ├── dialogs/             # 对话框（自定义数据 / 误差对比 / AI设置）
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
- [Crossref API](https://api.crossref.org/) — 学术文献 DOI 查询

## 许可证

MIT License
