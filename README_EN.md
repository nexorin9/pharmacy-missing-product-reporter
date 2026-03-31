# Pharmacy Missing Product Reporter

## Project Overview

**pharmacy-missing-product-reporter** is a discrepancy analysis tool for hospital pharmacies. It reads pharmacy inventory (stock in/out) and physical check data, automatically calculates missing medications, and uses LLM to generate humanized "missing medication notices" — making the management and tracking of missing drugs more intuitive and efficient.

## Core Features

- **Data Loading**: Supports reading stock and inventory check data from CSV/Excel files
- **Discrepancy Analysis**: Automatically calculates differences between book quantities and actual counts, generating a discrepancy ledger
- **Statistical Analysis**: Summarizes missing items by department, drug type, and other dimensions
- **LLM Generation**: Calls LLM API to generate humanized missing medication notices (three styles: news, social media, classic notice)
- **Report Output**: Supports Markdown and HTML format reports with tables and visualizations
- **Batch Processing**: Supports batch processing of multiple inventory check datasets
- **Caching Mechanism**: Generated notices are cached to avoid repeated API calls
- **Fallback Strategy**: Automatically falls back to template generation when API is unavailable

## Use Cases

- Discrepancy notifications after regular pharmacy inventory checks
- Department head reports on missing medications
- Pharmacy inventory management assistance
- Supporting materials for drug traceability and recovery processes

## Tech Stack

- Python 3.10+
- pandas + openpyxl (data processing)
- Anthropic API (LLM generation)
- HTML + Bootstrap + ECharts (report display)

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Configure API Key

Method 1: Environment variable
```bash
export ANTHROPIC_API_KEY="your-api-key"
```

Method 2: .env file
```bash
cp .env.example .env
# Edit .env and fill in your API key
```

### Run Demo

```bash
# Run with sample data
python cli.py --stock data/sample_stock.csv --check data/sample_check.csv --output ./output
```

### Command Line Arguments

| Argument | Description | Default |
|----------|-------------|---------|
| `--stock` | Stock data file path | Required |
| `--check` | Inventory check data file path | Required |
| `--discrepancy` | Discrepancy data file path (optional) | - |
| `--output` | Output directory path | ./output |
| `--style` | Missing notice style | news |
| `--api-key` | Anthropic API key | Environment variable |
| `--model` | Model to use | claude-sonnet-4-20250514 |
| `--concurrency` | Number of concurrent generations | 5 |
| `--no-cache` | Disable caching | False |
| `--verbose` | Enable verbose logging | False |

### Missing Notice Styles

- `news`: News report style, formal and objective
- `social`: Social media style, casual and lively
- `classic`: Traditional missing person notice style, formal and elegant

## Usage Examples

### Basic Usage

**Method 1: Pass stock and check data separately**

```bash
python cli.py \
  --stock data/sample_stock.csv \
  --check data/sample_check.csv \
  --output ./output \
  --style news
```

**Method 2: Pass discrepancy data directly**

```bash
python cli.py \
  --discrepancy data/sample_discrepancy.csv \
  --output ./output \
  --style social
```

**Output Example**

```
[2026-03-31 14:30:15] Loading stock data...
[2026-03-31 14:30:15] Successfully loaded 45 drug records
[2026-03-31 14:30:15] Loading inventory check data...
[2026-03-31 14:30:15] Successfully loaded 45 check records
[2026-03-31 14:30:16] Discrepancy analysis complete: 12 drugs found with differences
[2026-03-31 14:30:16] Generating missing notice (news style)...
[2026-03-31 14:30:20] Generation complete, report saved to ./output/report_20260331.html
```

Generated report includes:
- Discrepancy statistics summary (total count, total missing quantity, summary by department)
- TOP 5 missing drugs by quantity
- Humanized missing notice for each missing drug

### Advanced Usage

**1. Batch Process Multiple Inventory Check Datasets**

Place multiple batch files in the same directory:

```bash
# Directory structure
# data/batch/
#   ├── 2026-01_batch.csv
#   ├── 2026-02_batch.csv
#   └── 2026-03_batch.csv

python cli.py --batch data/batch --output ./output_batch --style news
```

Batch processing automatically generates cross-batch summary reports for quarterly or annual comparative analysis.

**2. Custom API Key and Model**

```bash
# Specify directly via command line
python cli.py \
  --stock data/sample_stock.csv \
  --check data/sample_check.csv \
  --api-key "sk-ant-xxxxx" \
  --model "claude-sonnet-4-20250514"
```

**3. Control Concurrent Generation Speed**

```bash
# Reduce concurrency (useful when hitting API rate limits)
python cli.py \
  --stock data/sample_stock.csv \
  --check data/sample_check.csv \
  --concurrency 2
```

**4. Disable Cache to Force Regeneration**

```bash
python cli.py \
  --stock data/sample_stock.csv \
  --check data/sample_check.csv \
  --no-cache
```

**5. Enable Verbose Logging for Debugging**

```bash
python cli.py \
  --stock data/sample_stock.csv \
  --check data/sample_check.csv \
  --verbose
```

**6. Use Different Missing Notice Styles**

```bash
# Social media style (casual and lively)
python cli.py --discrepancy data/sample_discrepancy.csv --style social

# Classic notice style (formal and elegant)
python cli.py --discrepancy data/sample_discrepancy.csv --style classic
```

### Report Output Description

After running, the following files are generated in the specified output directory:

| File | Description |
|------|-------------|
| `report_YYYYMMDD_HHMMSS.md` | Markdown format summary report, plain text for easy email |
| `report_YYYYMMDD_HHMMSS.html` | HTML format report with visualizations and sortable tables |

HTML report features:
- Bootstrap responsive layout, mobile-friendly
- ECharts visualizations for department distribution and TOP 5 missing items
- Sortable tables (click column headers)
- Missing notice sections are screenshot-friendly for sharing

## Project Structure

```
pharmacy-missing-product-reporter/
├── README.md              # This file
├── .gitignore             # Git ignore configuration
├── requirements.txt       # Python dependencies
├── pyproject.toml         # Project metadata
├── .env.example           # Environment variable example
├── buymeacoffee.png       # Donation image
├── cli.py                 # CLI entry point
├── config.py              # Configuration management
├── logger.py              # Logging module
├── data_loader.py         # Data loading module
├── analyzer.py            # Discrepancy analysis module
├── llm_generator.py       # LLM generation module
├── report_builder.py      # Report building module
├── cache.py               # Caching module
├── templates/             # Prompt template directory
│   ├── missing_notice_news.txt
│   ├── missing_notice_social.txt
│   ├── missing_notice_classic.txt
│   └── report_template.html
├── data/                  # Sample data directory
│   ├── sample_stock.csv
│   ├── sample_check.csv
│   └── sample_discrepancy.csv
├── tests/                 # Test directory
│   ├── __init__.py
│   ├── test_data_loader.py
│   ├── test_analyzer.py
│   └── test_llm_generator.py
└── output/                # Output directory (generated at runtime)
```

## Output Examples

### Statistical Summary

```
=== Pharmacy Inventory Discrepancy Statistics ===
Total drugs with discrepancy: 12
Total missing quantity: 156
Summary by department:
  - Internal Medicine: 3 types, 45 boxes
  - Surgery: 5 types, 67 boxes
  - Emergency: 4 types, 44 boxes
TOP 5 Missing by Quantity:
  1. Amoxicillin Capsules 0.25g × 24s - 30 boxes missing
  2. Ibuprofen Sustained-Release Capsules 0.3g × 20s - 25 boxes missing
  ...
```

### Missing Notice Example (News Style)

```
【Missing Medication Notice】
Drug Name: Amoxicillin Capsules 0.25g × 24s
Specification: 0.25g/capsule, 24 capsules/box
Missing Quantity: 30 boxes
Last Known Location: Pharmacy Shelf 2, Section A
Discovery Time: 2026-03-31 during inventory check

This medication was found missing during the inventory check. If you have any information, please contact the pharmacy office.
Contact: 0571-xxxx-xxxx
```

## Notes

1. The missing notices generated by this tool are for internal management communication only and do not replace formal drug traceability procedures
2. LLM-generated content is for reference only; final confirmation still requires manual verification
3. Please keep your API key secure and do not share it with others

## License

MIT License
