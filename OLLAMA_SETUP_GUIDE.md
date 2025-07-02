# 🦙 RAG-Anything + Ollama 完整配置指南

本指南详细说明如何配置RAG-Anything系统使用本地Ollama服务，实现完全离线的多模态RAG系统。

## 📋 目录

1. [系统要求](#系统要求)
2. [Ollama安装](#ollama安装)
3. [模型下载](#模型下载)
4. [Python依赖](#python依赖)
5. [配置示例](#配置示例)
6. [常见问题](#常见问题)
7. [性能优化](#性能优化)

## 🔧 系统要求

### 硬件要求
- **内存**: 至少16GB RAM（推荐32GB+）
- **存储**: 至少50GB可用空间（用于模型存储）
- **GPU**: 可选，支持NVIDIA GPU加速

### 软件要求
- **操作系统**: Linux, macOS, Windows
- **Python**: 3.9+
- **Ollama**: 最新版本

## 🚀 Ollama安装

### Linux/macOS
```bash
# 下载并安装Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# 启动Ollama服务
ollama serve
```

### Windows
```powershell
# 下载Windows安装包
# 访问 https://ollama.ai/download/windows
# 下载并运行安装程序

# 启动服务（通常自动启动）
ollama serve
```

### Docker部署
```bash
# 拉取Ollama Docker镜像
docker pull ollama/ollama

# 运行Ollama容器
docker run -d \
  --name ollama \
  -p 11434:11434 \
  -v ollama:/root/.ollama \
  ollama/ollama

# GPU支持（需要nvidia-docker）
docker run -d \
  --gpus all \
  --name ollama \
  -p 11434:11434 \
  -v ollama:/root/.ollama \
  ollama/ollama
```

## 📦 模型下载

### 基础模型组合（推荐）
```bash
# LLM模型（选择其一）
ollama pull llama3.1:8b          # 平衡性能，8GB内存
ollama pull llama3.1:70b         # 高性能，需要40GB+内存
ollama pull llama3.2:3b          # 轻量级，4GB内存

# 嵌入模型
ollama pull bge-m3:latest        # 多语言支持，1024维
ollama pull bge-large:latest     # 高精度英文，1024维
ollama pull bge-small:latest     # 轻量级，384维

# 视觉模型（可选）
ollama pull llava:latest         # 通用视觉理解
ollama pull llava:34b           # 高性能视觉模型
ollama pull llava:7b            # 轻量级视觉模型
```

### 中文优化模型
```bash
# 中文优化LLM
ollama pull qwen2.5:14b         # 阿里千问，中文优化
ollama pull chatglm3:6b         # 清华ChatGLM

# 多语言嵌入（推荐用于中文）
ollama pull bge-m3:latest       # 支持中英文
```

### 验证模型安装
```bash
# 查看已安装模型
ollama list

# 测试模型
ollama run llama3.1:8b "Hello, how are you?"
```

## 🐍 Python依赖

### 安装RAG-Anything和Ollama客户端
```bash
# 安装RAG-Anything
pip install raganything

# 安装Ollama Python客户端
pip install ollama

# 安装其他可选依赖
pip install Pillow              # 图像处理
pip install reportlab           # 文本转PDF
```

### 验证安装
```python
# 测试导入
from raganything import RAGAnything
from lightrag.llm.ollama import ollama_model_complete, ollama_embed
print("✅ All packages imported successfully")
```

## 📝 配置示例

### 1. 基础配置
```python
import asyncio
from lightrag.utils import EmbeddingFunc
from raganything import RAGAnything
from lightrag.llm.ollama import ollama_model_complete, ollama_embed

async def basic_setup():
    rag = RAGAnything(
        working_dir="./rag_storage",
        llm_model_func=lambda prompt, system_prompt=None, history_messages=[], **kwargs: ollama_model_complete(
            prompt=prompt,
            system_prompt=system_prompt,
            history_messages=history_messages,
            model="llama3.1:8b",
            host="http://localhost:11434",
            **kwargs
        ),
        embedding_func=EmbeddingFunc(
            embedding_dim=1024,
            max_token_size=8192,
            func=lambda texts: ollama_embed(
                texts=texts,
                model="bge-m3:latest",
                host="http://localhost:11434",
            ),
        ),
        vision_model_func=lambda prompt, system_prompt=None, history_messages=[], image_data=None, **kwargs: ollama_model_complete(
            prompt=prompt,
            system_prompt=system_prompt,
            history_messages=history_messages,
            model="llava:latest",
            host="http://localhost:11434",
            images=[image_data] if image_data else None,
            **kwargs
        )
    )
    return rag
```

### 2. 高性能配置
```python
async def high_performance_setup():
    rag = RAGAnything(
        working_dir="./rag_storage_hp",
        llm_model_func=lambda prompt, system_prompt=None, history_messages=[], **kwargs: ollama_model_complete(
            prompt=prompt,
            system_prompt=system_prompt,
            history_messages=history_messages,
            model="llama3.1:70b",  # 更大的模型
            host="http://localhost:11434",
            **kwargs
        ),
        embedding_func=EmbeddingFunc(
            embedding_dim=1024,
            max_token_size=8192,
            func=lambda texts: ollama_embed(
                texts=texts,
                model="bge-large:latest",  # 高精度嵌入
                host="http://localhost:11434",
            ),
        ),
        vision_model_func=lambda prompt, system_prompt=None, history_messages=[], image_data=None, **kwargs: ollama_model_complete(
            prompt=prompt,
            system_prompt=system_prompt,
            history_messages=history_messages,
            model="llava:34b",  # 高性能视觉模型
            host="http://localhost:11434",
            images=[image_data] if image_data else None,
            **kwargs
        )
    )
    return rag
```

### 3. 混合配置（Ollama + OpenAI）
```python
from lightrag.llm.openai import openai_complete_if_cache

async def mixed_setup(openai_api_key: str):
    """Ollama用于LLM和嵌入，OpenAI用于视觉"""
    
    def mixed_vision_func(prompt, system_prompt=None, history_messages=[], image_data=None, **kwargs):
        if image_data:
            # 使用OpenAI处理图像
            return openai_complete_if_cache(
                "gpt-4o",
                "",
                system_prompt=None,
                history_messages=[],
                messages=[
                    {"role": "system", "content": system_prompt} if system_prompt else None,
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}}
                        ],
                    }
                ],
                api_key=openai_api_key,
                **kwargs,
            )
        else:
            # 使用Ollama处理纯文本
            return ollama_model_complete(
                prompt=prompt,
                system_prompt=system_prompt,
                history_messages=history_messages,
                model="llama3.1:8b",
                host="http://localhost:11434",
                **kwargs
            )
    
    rag = RAGAnything(
        working_dir="./rag_storage_mixed",
        llm_model_func=lambda prompt, system_prompt=None, history_messages=[], **kwargs: ollama_model_complete(
            prompt=prompt,
            system_prompt=system_prompt,
            history_messages=history_messages,
            model="llama3.1:8b",
            host="http://localhost:11434",
            **kwargs
        ),
        embedding_func=EmbeddingFunc(
            embedding_dim=1024,
            max_token_size=8192,
            func=lambda texts: ollama_embed(
                texts=texts,
                model="bge-m3:latest",
                host="http://localhost:11434",
            ),
        ),
        vision_model_func=mixed_vision_func
    )
    return rag
```

## ❓ 常见问题

### Q1: Ollama服务连接失败
```bash
# 检查服务状态
curl http://localhost:11434/api/tags

# 重启服务
ollama serve

# 检查端口占用
netstat -tulpn | grep 11434
```

### Q2: 模型加载失败
```bash
# 检查模型是否存在
ollama list

# 重新拉取模型
ollama pull llama3.1:8b

# 检查磁盘空间
df -h
```

### Q3: 内存不足错误
```bash
# 使用更小的模型
ollama pull llama3.2:3b

# 或者配置模型参数
ollama run llama3.1:8b --num-ctx 2048
```

### Q4: GPU加速不工作
```bash
# 检查GPU驱动
nvidia-smi

# 重新安装Ollama（GPU版本）
curl -fsSL https://ollama.ai/install.sh | sh
```

## ⚡ 性能优化

### 1. 模型选择建议
- **开发测试**: llama3.2:3b + bge-small
- **生产环境**: llama3.1:8b + bge-m3
- **高精度需求**: llama3.1:70b + bge-large

### 2. 系统优化
```bash
# 增加文件描述符限制
ulimit -n 65536

# 优化内存使用
export OLLAMA_NUM_PARALLEL=2
export OLLAMA_MAX_LOADED_MODELS=2
```

### 3. 网络优化
```python
# 增加超时时间
import ollama
client = ollama.Client(host='http://localhost:11434', timeout=300)
```

## 🔍 测试验证

### 完整测试脚本
```python
async def test_ollama_integration():
    """测试Ollama集成是否正常工作"""
    try:
        # 创建RAG实例
        rag = await basic_setup()
        
        # 测试文本处理
        await rag._ensure_lightrag_initialized()
        await rag._insert_text_content("这是一个测试文档。")
        
        # 测试查询
        result = await rag.query_with_multimodal("这个文档说了什么？", mode="local")
        print(f"✅ 测试成功: {result}")
        
        return True
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        return False

# 运行测试
if __name__ == "__main__":
    asyncio.run(test_ollama_integration())
```

## 📚 更多资源

- [Ollama官方文档](https://ollama.ai/docs)
- [LightRAG文档](https://github.com/HKUDS/LightRAG)
- [RAG-Anything项目](https://github.com/HKUDS/RAG-Anything)
- [模型性能对比](https://ollama.ai/library)

---

**注意**: 首次运行时模型下载可能需要较长时间，请确保网络连接稳定。建议在生产环境中预先下载所需模型。
