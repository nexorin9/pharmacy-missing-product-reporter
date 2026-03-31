# 药房寻药启事生成器

## 项目简介

**pharmacy-missing-product-reporter** 是一款面向医院药房的账实差异分析工具。它能够读取药房进销存和盘点数据，自动计算药品缺失情况，并利用 LLM 生成拟人化的"寻药启事"，让缺失药品的管理和追踪变得更加直观和高效。

## 核心功能

- **数据加载**：支持从 CSV/Excel 文件读取进销存数据和盘点数据
- **差异分析**：自动计算账面数量与实盘数量的差异，生成差异台账
- **统计分析**：按科室、药品类型等维度汇总缺失情况
- **LLM 生成**：调用 LLM API 生成拟人化寻药启事（三种风格：新闻体、朋友圈体、传统启事体）
- **报告输出**：支持 Markdown 和 HTML 格式报告，包含表格和可视化图表
- **批量处理**：支持多批次盘点数据的批量处理
- **缓存机制**：已生成的寻药启事会缓存，避免重复调用 API
- **降级策略**：API 不可用时自动降级为模板生成

## 适用场景

- 药房定期盘点后的差异通报
- 科室药品缺失情况的科主任汇报
- 药房库存管理的辅助工具
- 药品追溯和追回流程的辅助材料

## 技术栈

- Python 3.10+
- pandas + openpyxl（数据处理）
- Anthropic API（LLM 生成）
- HTML + Bootstrap + ECharts（报告展示）

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置 API 密钥

方式一：环境变量
```bash
export ANTHROPIC_API_KEY="your-api-key"
```

方式二：.env 文件
```bash
cp .env.example .env
# 编辑 .env 文件填入 API 密钥
```

### 运行演示

```bash
# 使用示例数据运行
python cli.py --stock data/sample_stock.csv --check data/sample_check.csv --output ./output
```

### 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--stock` | 进销存数据文件路径 | 必填 |
| `--check` | 盘点数据文件路径 | 必填 |
| `--discrepancy` | 直接传入差异数据文件（可选） | - |
| `--output` | 输出目录路径 | ./output |
| `--style` | 寻药启事风格 | news |
| `--api-key` | Anthropic API 密钥 | 环境变量 |
| `--model` | 使用的模型 | claude-sonnet-4-20250514 |
| `--concurrency` | 并发生成数量 | 5 |
| `--no-cache` | 禁用缓存 | False |
| `--verbose` | 输出详细日志 | False |

### 寻药启事风格

- `news`：新闻报道风格，正式客观
- `social`：朋友圈风格，轻松活泼
- `classic`：传统寻人启事风格，正式典雅

## 使用示例

### 基础使用

**方式一：分别传入进销存和盘点数据**

```bash
python cli.py \
  --stock data/sample_stock.csv \
  --check data/sample_check.csv \
  --output ./output \
  --style news
```

**方式二：直接传入差异数据文件**

```bash
python cli.py \
  --discrepancy data/sample_discrepancy.csv \
  --output ./output \
  --style social
```

**输出示例**

```
[2026-03-31 14:30:15] 开始加载进销存数据...
[2026-03-31 14:30:15] 成功加载 45 条药品记录
[2026-03-31 14:30:15] 开始加载盘点数据...
[2026-03-31 14:30:15] 成功加载 45 条盘点记录
[2026-03-31 14:30:16] 差异分析完成：发现 12 种药品存在差异
[2026-03-31 14:30:16] 正在生成寻药启事（新闻体）...
[2026-03-31 14:30:20] 生成完成，输出报告至 ./output/report_20260331.html
```

生成的报告包含：
- 差异统计摘要（总差异数、总缺失量、按科室汇总）
- 缺失量 TOP 5 药品排行
- 每种缺失药品的拟人化寻药启事

### 高级用法

**1. 批量处理多批次盘点数据**

将多批次数据放入同一目录：

```bash
# 目录结构
# data/batch/
#   ├── 2026-01_batch.csv
#   ├── 2026-02_batch.csv
#   └── 2026-03_batch.csv

python cli.py --batch data/batch --output ./output_batch --style news
```

批量处理会自动生成跨批次汇总报告，便于季度或年度对比分析。

**2. 自定义 API 密钥和模型**

```bash
# 通过命令行直接指定
python cli.py \
  --stock data/sample_stock.csv \
  --check data/sample_check.csv \
  --api-key "sk-ant-xxxxx" \
  --model "claude-sonnet-4-20250514"
```

**3. 控制并发生成速度**

```bash
# 减少并发数（适用于 API 限流时）
python cli.py \
  --stock data/sample_stock.csv \
  --check data/sample_check.csv \
  --concurrency 2
```

**4. 禁用缓存强制重新生成**

```bash
python cli.py \
  --stock data/sample_stock.csv \
  --check data/sample_check.csv \
  --no-cache
```

**5. 启用详细日志调试**

```bash
python cli.py \
  --stock data/sample_stock.csv \
  --check data/sample_check.csv \
  --verbose
```

**6. 使用不同风格的寻药启事**

```bash
# 朋友圈风格（轻松活泼）
python cli.py --discrepancy data/sample_discrepancy.csv --style social

# 传统启事体（正式典雅）
python cli.py --discrepancy data/sample_discrepancy.csv --style classic
```

### 报告输出说明

运行后在指定输出目录生成以下文件：

| 文件 | 说明 |
|------|------|
| `report_YYYYMMDD_HHMMSS.md` | Markdown 格式汇总报告，纯文本便于邮件发送 |
| `report_YYYYMMDD_HHMMSS.html` | HTML 格式报告，可视化图表和可排序表格 |

HTML 报告特性：
- Bootstrap 响应式布局，支持手机查看
- ECharts 图表展示科室分布和 TOP 5 缺失
- 点击表格表头可排序
- 寻药启事区块便于截图分享

## 项目结构

```
pharmacy-missing-product-reporter/
├── README.md              # 本文件
├── .gitignore             # Git 忽略配置
├── requirements.txt       # Python 依赖
├── pyproject.toml         # 项目元数据
├── .env.example           # 环境变量示例
├── buymeacoffee.png       # 打赏图片
├── cli.py                 # 命令行入口
├── config.py              # 配置管理
├── logger.py              # 日志模块
├── data_loader.py         # 数据加载模块
├── analyzer.py            # 差异分析模块
├── llm_generator.py       # LLM 生成模块
├── report_builder.py      # 报告构建模块
├── cache.py               # 缓存模块
├── templates/             # Prompt 模板目录
│   ├── missing_notice_news.txt
│   ├── missing_notice_social.txt
│   ├── missing_notice_classic.txt
│   └── report_template.html
├── data/                  # 示例数据目录
│   ├── sample_stock.csv
│   ├── sample_check.csv
│   └── sample_discrepancy.csv
├── tests/                 # 测试目录
│   ├── __init__.py
│   ├── test_data_loader.py
│   ├── test_analyzer.py
│   └── test_llm_generator.py
└── output/                # 输出目录（运行时生成）
```

## 输出示例

### 统计摘要

```
=== 药房盘点差异统计 ===
总差异药品数：12
总缺失数量：156
按科室汇总：
  - 内科：3 种，45 盒
  - 外科：5 种，67 盒
  - 急诊：4 种，44 盒
缺失量 TOP 5：
  1. 阿莫西林胶囊 0.25g × 24s - 缺失 30 盒
  2. 布洛芬缓释胶囊 0.3g × 20s - 缺失 25 盒
  ...
```

### 寻药启事示例（新闻体）

```
【寻药启事】
药品名称：阿莫西林胶囊 0.25g × 24s
规格型号：0.25g/粒，24粒/盒
缺失数量：30 盒
最后一次出现位置：药房 2 号货架 A 层
发现时间：2026-03-31 盘点时

该药品于盘点时下落不明，若有线索请联系药房办公室。
联系电话：0571-xxxx-xxxx
```

## 注意事项

1. 本工具生成的寻药启事仅用于内部管理沟通，不替代正式药品追溯流程
2. LLM 生成的内容仅供参考，最终确认仍需人工核实
3. 请确保 API 密钥安全，不要泄露给他人

## 许可证

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8qaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
