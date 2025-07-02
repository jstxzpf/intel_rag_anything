#!/bin/bash
"""
RAG-Anything依赖安装脚本

自动解决tiktoken编译问题并安装所有必要依赖
"""

set -e  # 遇到错误立即退出

echo "🚀 RAG-Anything 依赖安装脚本"
echo "================================"

# 检查Python版本
python_version=$(python --version 2>&1 | awk '{print $2}')
echo "📍 当前Python版本: $python_version"

# 检查是否在conda环境中
if [[ "$CONDA_DEFAULT_ENV" != "" ]]; then
    echo "📍 当前conda环境: $CONDA_DEFAULT_ENV"
else
    echo "📍 未检测到conda环境"
fi

echo ""
echo "🔧 开始安装依赖..."

# 方案1: 尝试升级pip并安装预编译包
echo "📦 方案1: 升级pip并尝试预编译包..."
pip install --upgrade pip setuptools wheel

# 尝试安装预编译的tiktoken
echo "📦 尝试安装预编译tiktoken..."
if pip install --only-binary=tiktoken tiktoken; then
    echo "✅ tiktoken预编译包安装成功"
    
    # 安装其他依赖
    echo "📦 安装其他依赖..."
    pip install backoff jinja2 jsonlines nest-asyncio python-dotenv pyyaml tqdm numpy
    
    # 安装lightrag
    echo "📦 安装lightrag..."
    if pip install lightrag; then
        echo "✅ lightrag安装成功"
        exit 0
    fi
else
    echo "⚠️  预编译tiktoken安装失败，尝试其他方案..."
fi

# 方案2: 使用conda安装tiktoken
echo ""
echo "📦 方案2: 尝试conda安装tiktoken..."
if command -v conda &> /dev/null; then
    if conda install -c conda-forge tiktoken -y; then
        echo "✅ conda tiktoken安装成功"
        
        # 安装lightrag
        echo "📦 安装lightrag..."
        if pip install lightrag; then
            echo "✅ lightrag安装成功"
            exit 0
        fi
    else
        echo "⚠️  conda tiktoken安装失败"
    fi
else
    echo "⚠️  未找到conda命令"
fi

# 方案3: 安装Rust编译器
echo ""
echo "📦 方案3: 安装Rust编译器..."

# 检查是否已安装Rust
if command -v rustc &> /dev/null; then
    echo "✅ Rust编译器已安装: $(rustc --version)"
else
    echo "📥 正在安装Rust编译器..."
    
    # 下载并安装rustup
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y
    
    # 重新加载环境变量
    source ~/.cargo/env
    
    # 验证安装
    if command -v rustc &> /dev/null; then
        echo "✅ Rust编译器安装成功: $(rustc --version)"
    else
        echo "❌ Rust编译器安装失败"
        exit 1
    fi
fi

# 使用Rust编译tiktoken
echo "📦 使用Rust编译tiktoken..."
if pip install tiktoken; then
    echo "✅ tiktoken编译安装成功"
    
    # 安装lightrag
    echo "📦 安装lightrag..."
    if pip install lightrag; then
        echo "✅ lightrag安装成功"
        exit 0
    fi
else
    echo "❌ tiktoken编译安装失败"
fi

# 方案4: 降级Python版本建议
echo ""
echo "📦 方案4: 替代方案建议..."
echo "⚠️  所有自动安装方案都失败了"
echo ""
echo "🔧 手动解决建议:"
echo "1. 检查Python版本兼容性:"
echo "   python --version"
echo "   # 建议使用Python 3.9-3.11"
echo ""
echo "2. 创建新的conda环境:"
echo "   conda create -n rag-env python=3.11"
echo "   conda activate rag-env"
echo "   pip install lightrag"
echo ""
echo "3. 或者使用Docker:"
echo "   docker run -it python:3.11 bash"
echo "   pip install lightrag"
echo ""
echo "4. 手动安装Rust:"
echo "   curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh"
echo "   source ~/.cargo/env"
echo "   pip install lightrag"

exit 1
