# 🚀 RAG-Anything 远程Ollama使用指南

本指南详细说明如何使用RAG-Anything连接到远程Ollama服务器（10.132.60.111），实现完整的文档解析和智能问答工作流程。

## 📋 目录

1. [环境准备](#环境准备)
2. [快速开始](#快速开始)
3. [完整工作流程](#完整工作流程)
4. [配置说明](#配置说明)
5. [常见问题](#常见问题)
6. [高级用法](#高级用法)

## 🔧 环境准备

### 1. 安装依赖
```bash
# 安装RAG-Anything
pip install raganything

# 安装Ollama客户端
pip install ollama

# 安装其他依赖
pip install requests pathlib
```

### 2. 验证远程连接
```bash
# 测试Ollama服务器连接
curl http://10.132.60.111:11434/api/tags

# 或使用Python测试
python -c "
import requests
response = requests.get('http://10.132.60.111:11434/api/tags')
print('连接成功' if response.status_code == 200 else '连接失败')
print('可用模型:', [m['name'] for m in response.json()['models']])
"
```

### 3. 准备文档目录
```bash
# 创建必要的目录
mkdir -p documents
mkdir -p rag_knowledge_base
mkdir -p parsed_output

# 将您的文档放入documents目录
# 支持格式: PDF, DOCX, DOC, PPTX, PPT, XLSX, XLS, TXT, MD
```

## 🚀 快速开始

### 方法1: 使用简化演示脚本
```bash
# 运行简化演示
python simple_rag_demo.py
```

这个脚本会：
1. 自动测试连接到远程Ollama服务器
2. 处理documents目录下的文档
3. 构建知识库
4. 提供交互式问答界面

### 方法2: 使用完整工作流程
```bash
# 运行完整工作流程
python complete_rag_workflow.py
```

这个脚本提供更详细的控制和日志输出。

## 📖 完整工作流程

### 1. 环境配置

#### 基础配置
```python
from lightrag.utils import EmbeddingFunc
from raganything import RAGAnything
from lightrag.llm.ollama import ollama_model_complete, ollama_embed

# 远程Ollama配置
OLLAMA_BASE_URL = "http://10.132.60.111:11434"
LLM_MODEL = "qwen2.5:32b-instruct-q4_K_M"
EMBEDDING_MODEL = "quentinz/bge-large-zh-v1.5:latest"
```

#### 创建RAG实例
```python
async def create_rag():
    # LLM函数配置
    llm_func = lambda prompt, system_prompt=None, history_messages=[], **kwargs: ollama_model_complete(
        prompt=prompt,
        system_prompt=system_prompt,
        history_messages=history_messages,
        model=LLM_MODEL,
        host=OLLAMA_BASE_URL,
        options={
            "temperature": 0.7,
            "num_ctx": 32768,  # 长上下文支持
            "repeat_penalty": 1.1,
        },
        **kwargs
    )
    
    # 嵌入函数配置
    embedding_func = EmbeddingFunc(
        embedding_dim=1024,
        max_token_size=8192,
        func=lambda texts: ollama_embed(
            texts=texts,
            model=EMBEDDING_MODEL,
            host=OLLAMA_BASE_URL,
        ),
    )
    
    # 创建RAG实例
    rag = RAGAnything(
        working_dir="./rag_knowledge_base",
        llm_model_func=llm_func,
        embedding_func=embedding_func,
        vision_model_func=llm_func,  # 使用LLM处理视觉任务
    )
    
    return rag
```

### 2. 文档解析

#### 单个文档处理
```python
async def process_single_document(rag, file_path):
    """处理单个文档"""
    await rag.process_document_complete(
        file_path=file_path,
        output_dir="./parsed_output",
        parse_method="auto"  # 自动选择最佳解析方法
    )
```

#### 批量文档处理
```python
async def process_multiple_documents(rag, document_dir):
    """批量处理文档"""
    from pathlib import Path
    
    # 支持的文件格式
    supported_extensions = ['.pdf', '.docx', '.doc', '.pptx', '.ppt', '.txt', '.md']
    
    # 查找所有支持的文档
    documents = []
    for ext in supported_extensions:
        documents.extend(Path(document_dir).glob(f"*{ext}"))
        documents.extend(Path(document_dir).glob(f"**/*{ext}"))  # 递归搜索
    
    # 处理每个文档
    for doc_path in documents:
        print(f"处理文档: {doc_path.name}")
        try:
            await rag.process_document_complete(
                file_path=str(doc_path),
                output_dir="./parsed_output",
                parse_method="auto"
            )
            print(f"✅ 成功: {doc_path.name}")
        except Exception as e:
            print(f"❌ 失败: {doc_path.name}, 错误: {str(e)}")
```

### 3. 知识库构建

#### 自动构建
```python
async def build_knowledge_base(rag):
    """构建知识库"""
    # 确保RAG系统初始化
    await rag._ensure_lightrag_initialized()
    
    # 文档处理后，知识库会自动构建
    print("✅ 知识库构建完成")
```

#### 添加额外文本
```python
async def add_custom_text(rag, texts):
    """添加自定义文本到知识库"""
    await rag._ensure_lightrag_initialized()
    
    for text in texts:
        await rag._insert_text_content(text)
    
    print(f"✅ 已添加 {len(texts)} 个文本块")
```

### 4. 智能问答

#### 基础查询
```python
async def query_knowledge_base(rag, question, mode="hybrid"):
    """查询知识库"""
    result = await rag.query_with_multimodal(question, mode=mode)
    return result

# 使用示例
answer = await query_knowledge_base(rag, "什么是人工智能？")
print(f"回答: {answer}")
```

#### 多模式查询
```python
async def multi_mode_query(rag, question):
    """使用多种模式查询"""
    modes = ["hybrid", "local", "global"]
    
    for mode in modes:
        answer = await rag.query_with_multimodal(question, mode=mode)
        print(f"[{mode.upper()}] {answer[:100]}...")
```

#### 交互式问答
```python
async def interactive_qa(rag):
    """交互式问答系统"""
    current_mode = "hybrid"
    
    while True:
        question = input(f"[{current_mode}] 请输入问题 (quit退出): ").strip()
        
        if question.lower() in ['quit', 'exit']:
            break
        
        if question.startswith('mode:'):
            new_mode = question.split(':', 1)[1].strip()
            if new_mode in ['hybrid', 'local', 'global']:
                current_mode = new_mode
                print(f"✅ 模式切换为: {current_mode}")
            continue
        
        try:
            answer = await rag.query_with_multimodal(question, mode=current_mode)
            print(f"🤖 回答: {answer}")
        except Exception as e:
            print(f"❌ 查询失败: {str(e)}")
```

## ⚙️ 配置说明

### 查询模式说明
- **hybrid模式**: 结合向量搜索和图遍历，推荐用于大多数场景
- **local模式**: 基于局部上下文检索，适合具体细节查询
- **global模式**: 基于全局知识图谱，适合概括性问题

### 性能参数调优
```python
# LLM参数优化
llm_options = {
    "temperature": 0.7,      # 控制创造性 (0.0-1.0)
    "top_p": 0.8,           # 核采样参数
    "top_k": 40,            # Top-K采样
    "num_ctx": 32768,       # 上下文长度
    "repeat_penalty": 1.1,   # 重复惩罚
    "num_predict": 2048,     # 最大生成长度
}

# 嵌入参数优化
embedding_config = {
    "embedding_dim": 1024,   # 向量维度
    "max_token_size": 8192,  # 最大token数
    "batch_size": 32,        # 批处理大小
}
```

## ❓ 常见问题

### Q1: 连接远程Ollama失败
```bash
# 检查网络连接
ping 10.132.60.111

# 检查端口是否开放
telnet 10.132.60.111 11434

# 检查防火墙设置
# 确保11434端口允许访问
```

### Q2: 模型加载失败
```python
# 验证模型是否存在
import requests
response = requests.get("http://10.132.60.111:11434/api/tags")
models = [m['name'] for m in response.json()['models']]
print("可用模型:", models)

# 检查模型名称是否正确
required_models = ["qwen2.5:32b-instruct-q4_K_M", "quentinz/bge-large-zh-v1.5:latest"]
missing = [m for m in required_models if m not in models]
if missing:
    print("缺少模型:", missing)
```

### Q3: 文档解析失败
```python
# 检查文档格式
supported_formats = ['.pdf', '.docx', '.doc', '.pptx', '.ppt', '.txt', '.md']
print("支持的格式:", supported_formats)

# 检查文件大小
import os
file_size = os.path.getsize("your_document.pdf")
print(f"文件大小: {file_size / 1024 / 1024:.2f} MB")

# 建议文件大小不超过100MB
```

### Q4: 查询响应慢
```python
# 优化查询参数
rag_config = {
    "max_search_results": 5,     # 减少检索结果数
    "similarity_threshold": 0.8,  # 提高相似度阈值
}

# 使用更快的查询模式
answer = await rag.query_with_multimodal(question, mode="local")
```

## 🔧 高级用法

### 1. 自定义解析参数
```python
await rag.process_document_complete(
    file_path="document.pdf",
    output_dir="./output",
    parse_method="ocr",      # 强制使用OCR
    device="cuda",           # 使用GPU加速
    lang="ch"               # 中文优化
)
```

### 2. 批量处理优化
```python
import asyncio
from concurrent.futures import ThreadPoolExecutor

async def parallel_processing(document_paths):
    """并行处理多个文档"""
    tasks = []
    for doc_path in document_paths:
        task = rag.process_document_complete(doc_path, "./output")
        tasks.append(task)
    
    # 限制并发数
    semaphore = asyncio.Semaphore(3)
    
    async def process_with_limit(task):
        async with semaphore:
            return await task
    
    results = await asyncio.gather(*[process_with_limit(task) for task in tasks])
    return results
```

### 3. 结果后处理
```python
async def enhanced_query(rag, question):
    """增强查询，包含结果后处理"""
    # 获取原始结果
    raw_answer = await rag.query_with_multimodal(question, mode="hybrid")
    
    # 后处理：格式化、摘要等
    enhanced_prompt = f"""
    请对以下回答进行优化和格式化：
    
    原始回答：{raw_answer}
    
    要求：
    1. 结构清晰，重点突出
    2. 如果有数据，请用表格形式展示
    3. 添加相关的补充信息
    """
    
    enhanced_answer = await rag.query_with_multimodal(enhanced_prompt, mode="local")
    return enhanced_answer
```

## 📞 技术支持

如果遇到问题，请检查：
1. 网络连接是否正常
2. Ollama服务是否运行
3. 模型是否正确下载
4. 文档格式是否支持
5. 系统资源是否充足

更多帮助请参考：
- [RAG-Anything官方文档](https://github.com/HKUDS/RAG-Anything)
- [LightRAG文档](https://github.com/HKUDS/LightRAG)
- [Ollama文档](https://ollama.ai/docs)
