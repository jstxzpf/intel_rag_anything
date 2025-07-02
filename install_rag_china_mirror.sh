#!/bin/bash
"""
RAG-Anything 中国镜像源安装脚本

使用国内镜像源快速安装RAG-Anything及其依赖
"""

set -e

echo "🚀 RAG-Anything 中国镜像源安装脚本"
echo "=================================="

# 检查网络连接
echo "🔍 检查网络连接..."
if ping -c 1 mirrors.tuna.tsinghua.edu.cn &> /dev/null; then
    echo "✅ 清华镜像源连接正常"
    MIRROR_SOURCE="tsinghua"
elif ping -c 1 mirrors.aliyun.com &> /dev/null; then
    echo "✅ 阿里云镜像源连接正常"
    MIRROR_SOURCE="aliyun"
elif ping -c 1 pypi.douban.com &> /dev/null; then
    echo "✅ 豆瓣镜像源连接正常"
    MIRROR_SOURCE="douban"
else
    echo "❌ 所有镜像源都无法连接，请检查网络"
    exit 1
fi

# 配置pip镜像源
echo "🔧 配置pip镜像源..."
mkdir -p ~/.pip

case $MIRROR_SOURCE in
    "tsinghua")
        cat > ~/.pip/pip.conf << EOF
[global]
index-url = https://pypi.tuna.tsinghua.edu.cn/simple
trusted-host = pypi.tuna.tsinghua.edu.cn
timeout = 300
retries = 10
EOF
        PIP_INDEX="https://pypi.tuna.tsinghua.edu.cn/simple"
        TRUSTED_HOST="pypi.tuna.tsinghua.edu.cn"
        ;;
    "aliyun")
        cat > ~/.pip/pip.conf << EOF
[global]
index-url = https://mirrors.aliyun.com/pypi/simple
trusted-host = mirrors.aliyun.com
timeout = 300
retries = 10
EOF
        PIP_INDEX="https://mirrors.aliyun.com/pypi/simple"
        TRUSTED_HOST="mirrors.aliyun.com"
        ;;
    "douban")
        cat > ~/.pip/pip.conf << EOF
[global]
index-url = https://pypi.douban.com/simple
trusted-host = pypi.douban.com
timeout = 300
retries = 10
EOF
        PIP_INDEX="https://pypi.douban.com/simple"
        TRUSTED_HOST="pypi.douban.com"
        ;;
esac

echo "✅ pip镜像源配置完成: $MIRROR_SOURCE"

# 配置conda镜像源
echo "🔧 配置conda镜像源..."
if command -v conda &> /dev/null; then
    # 清除现有配置
    conda config --remove-key channels &> /dev/null || true
    
    # 添加清华镜像
    conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/main
    conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/free
    conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/r
    conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud/conda-forge
    conda config --set show_channel_urls yes
    
    echo "✅ conda镜像源配置完成"
else
    echo "⚠️ 未检测到conda"
fi

# 创建新环境
echo "🏗️ 创建rag-env环境..."

# 检查当前是否在rag-env环境中
if [[ "$CONDA_DEFAULT_ENV" == "rag-env" ]]; then
    echo "⚠️ 当前正在rag-env环境中，需要先退出"
    echo "请运行以下命令："
    echo "  conda deactivate"
    echo "  ./install_rag_china_mirror.sh"
    exit 1
fi

if conda env list | grep -q "rag-env"; then
    echo "⚠️ rag-env环境已存在，是否删除重建？(y/n)"
    read -r response
    if [[ "$response" =~ ^[Yy]$ ]]; then
        conda env remove -n rag-env -y
        echo "🗑️ 已删除旧环境"
    else
        echo "📋 使用现有环境"
    fi
fi

# 创建新环境（如果不存在）
if ! conda env list | grep -q "rag-env"; then
    conda create -n rag-env python=3.11 -y
    echo "✅ 环境创建完成"
fi

# 激活环境
echo "🔄 激活rag-env环境..."
source $(conda info --base)/etc/profile.d/conda.sh
conda activate rag-env

# 升级pip
echo "⬆️ 升级pip..."
pip install --upgrade pip -i $PIP_INDEX --trusted-host $TRUSTED_HOST

# 分步安装依赖，避免大文件下载失败
echo "📦 开始安装依赖包..."

# 1. 安装基础依赖
echo "📦 安装基础依赖..."
pip install numpy scipy -i $PIP_INDEX --trusted-host $TRUSTED_HOST

# 2. 安装torch（分别尝试不同源）
echo "📦 安装PyTorch..."
if ! pip install torch -i $PIP_INDEX --trusted-host $TRUSTED_HOST; then
    echo "⚠️ 主镜像源安装torch失败，尝试其他源..."
    
    # 尝试阿里云源
    if ! pip install torch -i https://mirrors.aliyun.com/pypi/simple --trusted-host mirrors.aliyun.com; then
        echo "⚠️ 阿里云源失败，尝试豆瓣源..."
        
        # 尝试豆瓣源
        if ! pip install torch -i https://pypi.douban.com/simple --trusted-host pypi.douban.com; then
            echo "⚠️ 所有源都失败，尝试官方源..."
            pip install torch
        fi
    fi
fi

# 3. 安装其他依赖
echo "📦 安装其他依赖..."
PACKAGES=(
    "tiktoken"
    "transformers"
    "lightrag"
    "raganything" 
    "ollama"
    "requests"
    "pathlib"
)

for package in "${PACKAGES[@]}"; do
    echo "📦 安装 $package..."
    if ! pip install "$package" -i $PIP_INDEX --trusted-host $TRUSTED_HOST; then
        echo "⚠️ 主源安装 $package 失败，尝试备用源..."
        pip install "$package" -i https://mirrors.aliyun.com/pypi/simple --trusted-host mirrors.aliyun.com
    fi
done

# 验证安装
echo "🧪 验证安装..."
python -c "
try:
    import lightrag
    import raganything
    import ollama
    import torch
    import tiktoken
    print('✅ 所有核心包导入成功')
    print(f'LightRAG版本: {lightrag.__version__ if hasattr(lightrag, \"__version__\") else \"未知\"}')
    print(f'PyTorch版本: {torch.__version__}')
    print(f'tiktoken版本: {tiktoken.__version__}')
except ImportError as e:
    print(f'❌ 导入失败: {e}')
    exit(1)
"

if [ $? -eq 0 ]; then
    echo ""
    echo "🎉 安装完成！"
    echo "=================================="
    echo "📋 环境信息:"
    echo "  环境名称: rag-env"
    echo "  Python版本: $(python --version)"
    echo "  镜像源: $MIRROR_SOURCE"
    echo ""
    echo "🚀 使用方法:"
    echo "  conda activate rag-env"
    echo "  python your_rag_script.py"
    echo ""
    echo "📁 建议下一步:"
    echo "  1. 运行: python setup_directories.py"
    echo "  2. 将文档放入 documents/ 目录"
    echo "  3. 运行: python simple_rag_demo.py"
else
    echo "❌ 安装验证失败，请检查错误信息"
    exit 1
fi
