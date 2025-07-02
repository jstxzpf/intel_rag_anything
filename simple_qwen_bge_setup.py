#!/usr/bin/env python
"""
简化版RAG-Anything配置：Qwen2.5-32B + BGE-Large-ZH

直接可用的配置示例，适合快速部署和测试
"""

import asyncio
from lightrag.base import EmbeddingFunc
from raganything import RAGAnything
from lightrag.llm.ollama import ollama_model_complete, ollama_embed

# 模型配置
OLLAMA_BASE_URL = "http://localhost:11434"
LLM_MODEL = "qwen2.5:32b-instruct-q4_K_M"
EMBEDDING_MODEL = "quentinz/bge-large-zh-v1.5:latest"


def create_rag_with_qwen_bge(working_dir: str = "./rag_storage"):
    """
    创建使用Qwen2.5 + BGE-Large-ZH的RAG实例
    
    Args:
        working_dir: 工作目录路径
    
    Returns:
        RAGAnything实例
    """
    
    # LLM函数配置
    def llm_func(prompt, system_prompt=None, history_messages=[], **kwargs):
        # 从kwargs中移除model参数以避免冲突
        kwargs_filtered = {k: v for k, v in kwargs.items() if k != 'model'}
        return ollama_model_complete(
            prompt=prompt,
            system_prompt=system_prompt,
            history_messages=history_messages,
            host=OLLAMA_BASE_URL,
            options={
                "temperature": 0.7,
                "top_p": 0.8,
                "num_ctx": 32768,  # Qwen2.5支持长上下文
                "repeat_penalty": 1.1,
            },
            model=LLM_MODEL,
            **kwargs_filtered
        )
    
    # 嵌入函数配置
    embedding_func = EmbeddingFunc(
        embedding_dim=1024,  # BGE-Large维度
        max_token_size=8192,
        func=lambda texts: ollama_embed(
            texts=texts,
            embed_model=EMBEDDING_MODEL,
            host=OLLAMA_BASE_URL,
        ),
    )
    
    # 视觉函数配置（可选，使用Qwen2-VL或保持None）
    vision_func = lambda prompt, system_prompt=None, history_messages=[], image_data=None, **kwargs: ollama_model_complete(
        prompt=prompt,
        system_prompt=system_prompt,
        history_messages=history_messages,
        model="qwen2-vl:7b",  # 如果有安装Qwen视觉模型
        host=OLLAMA_BASE_URL,
        images=[image_data] if image_data else None,
        **kwargs
    ) if image_data else llm_func(prompt, system_prompt, history_messages, **kwargs)
    
    # 创建RAG实例
    rag = RAGAnything(
        working_dir=working_dir,
        llm_model_func=llm_func,
        embedding_func=embedding_func,
        vision_model_func=vision_func,  # 或者设为None如果不需要视觉功能
    )
    
    return rag


async def quick_test():
    """快速测试配置是否正常工作"""
    print("🚀 快速测试 Qwen2.5 + BGE-Large-ZH 配置")
    
    try:
        # 创建RAG实例
        rag = create_rag_with_qwen_bge()
        
        # 初始化
        await rag._ensure_lightrag_initialized()
        
        # 插入测试内容
        test_content = "人工智能是一门研究如何让机器模拟人类智能的科学。它包括机器学习、深度学习、自然语言处理等多个分支领域。"
        await rag._insert_text_content(test_content)
        
        # 测试查询
        query = "什么是人工智能？"
        result = await rag.query_with_multimodal(query, mode="local")
        
        print(f"✅ 测试成功!")
        print(f"问题: {query}")
        print(f"回答: {result}")
        
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        print("\n可能的解决方案:")
        print("1. 确保Ollama服务正在运行: ollama serve")
        print("2. 确保模型已下载:")
        print(f"   ollama pull {LLM_MODEL}")
        print(f"   ollama pull {EMBEDDING_MODEL}")
        print("3. 检查模型名称是否正确")
        
        return False


# 使用示例
async def example_usage():
    """完整使用示例"""
    print("📖 完整使用示例")
    
    # 创建RAG实例
    rag = create_rag_with_qwen_bge("./my_rag_storage")
    
    # 处理文档（如果有的话）
    document_path = "your_document.pdf"  # 替换为实际路径
    
    try:
        # 处理文档
        await rag.process_document_complete(
            file_path=document_path,
            output_dir="./output",
            parse_method="auto"
        )
        
        # 查询文档内容
        queries = [
            "这个文档的主要内容是什么？",
            "有哪些重要的结论？",
            "请总结关键信息",
        ]
        
        for query in queries:
            result = await rag.query_with_multimodal(query, mode="hybrid")
            print(f"Q: {query}")
            print(f"A: {result}\n")
            
    except FileNotFoundError:
        print(f"文档不存在: {document_path}")
        print("跳过文档处理，仅测试基本功能")
        
        # 直接插入文本内容进行测试
        await rag._ensure_lightrag_initialized()
        await rag._insert_text_content("""
        量子计算是一种基于量子力学原理的计算方式。
        与传统计算机使用比特不同，量子计算机使用量子比特（qubit）。
        量子比特可以同时处于0和1的叠加态，这使得量子计算机在某些问题上具有指数级的计算优势。
        """)
        
        result = await rag.query_with_multimodal("什么是量子计算？", mode="local")
        print(f"测试查询结果: {result}")


if __name__ == "__main__":
    print("🦙 Qwen2.5 + BGE-Large-ZH 简化配置")
    print("=" * 50)
    
    # 运行快速测试
    asyncio.run(quick_test())
    
    print("\n" + "="*50)
    print("如果测试成功，可以使用以下代码创建RAG实例:")
    print("""
from simple_qwen_bge_setup import create_rag_with_qwen_bge
import asyncio

async def main():
    rag = create_rag_with_qwen_bge()
    await rag.process_document_complete("your_file.pdf", "./output")
    result = await rag.query_with_multimodal("你的问题", mode="hybrid")
    print(result)

asyncio.run(main())
    """)
