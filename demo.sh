#!/bin/bash
# 药房寻药启事生成器 - 演示脚本
# 运行完整流程：加载数据 -> 分析差异 -> 生成寻药启事 -> 输出报告

set -e  # 遇到错误立即退出

echo "=============================================="
echo "药房寻药启事生成器 - 演示流程"
echo "=============================================="
echo ""

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 确保 Python 环境可用
PYTHON_CMD="${PYTHON_CMD:-python}"

# 检查依赖
echo "[1/4] 检查依赖..."
$PYTHON_CMD -c "import pandas, openpyxl" 2>/dev/null || {
    echo "错误: 缺少必要依赖，请运行: pip install -r requirements.txt"
    exit 1
}
echo "依赖检查通过"
echo ""

# 创建演示输出目录
DEMO_OUTPUT="$SCRIPT_DIR/output_demo"
mkdir -p "$DEMO_OUTPUT"

# 清理旧数据
echo "[2/4] 准备示例数据..."
# 使用项目自带的示例数据（无需复制）

# 运行干运行模式演示（不调用 LLM API）
echo "[3/4] 运行干运行模式演示..."
echo "----------------------------------------------"
$PYTHON_CMD "$SCRIPT_DIR/cli.py" \
    --stock "$SCRIPT_DIR/data/sample_stock.csv" \
    --check "$SCRIPT_DIR/data/sample_check.csv" \
    --output-dir "$DEMO_OUTPUT" \
    --style news \
    --dry-run \
    --format both \
    --verbose

echo ""
echo "----------------------------------------------"

# 运行社交风格演示
echo ""
echo "[4/4] 运行社交风格演示..."
echo "----------------------------------------------"
$PYTHON_CMD "$SCRIPT_DIR/cli.py" \
    --stock "$SCRIPT_DIR/data/sample_stock.csv" \
    --check "$SCRIPT_DIR/data/sample_check.csv" \
    --output-dir "$DEMO_OUTPUT" \
    --style social \
    --dry-run \
    --format both

echo ""
echo "----------------------------------------------"

# 显示输出结果
echo ""
echo "=============================================="
echo "演示完成！输出文件位于: $DEMO_OUTPUT"
echo "=============================================="
echo ""

# 列出生成的文件
if ls "$DEMO_OUTPUT"/*.md 1> /dev/null 2>&1; then
    echo "生成的 Markdown 报告:"
    ls -la "$DEMO_OUTPUT"/*.md
    echo ""
fi

if ls "$DEMO_OUTPUT"/*.html 1> /dev/null 2>&1; then
    echo "生成的 HTML 报告:"
    ls -la "$DEMO_OUTPUT"/*.html
    echo ""
fi

echo "提示: 使用 --api-key 参数可调用真实 LLM API 生成更生动的寻药启事"
echo "      或设置环境变量 ANTHROPIC_API_KEY"
