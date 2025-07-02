#!/usr/bin/env python
"""
RAG-Anything配置示例：使用Qwen2.5-32B + BGE-Large-ZH

本示例展示如何配置RAG-Anything使用：
- LLM: qwen2.5:32b-instruct-q4_K_M (中文优化的大语言模型)
- Embedding: quentinz/bge-large-zh-v1.5:latest (中文优化的向量模型)
"""

import asyncio
import ollama
from pathlib import Path
from lightrag.base import EmbeddingFunc
from raganything import RAGAnything

# Import Ollama functions
try:
    from lightrag.llm.ollama import ollama_model_complete, ollama_embed
except ImportError:
    raise ImportError("请安装ollama: pip install ollama")

# 模型配置
OLLAMA_BASE_URL = "http://localhost:11434"
LLM_MODEL = "qwen2.5:32b-instruct-q4_K_M"           # Qwen2.5 32B量化版本
EMBEDDING_MODEL = "quentinz/bge-large-zh-v1.5:latest"  # BGE中文优化版本
VISION_MODEL = "qwen2-vl:7b"                         # Qwen视觉模型（可选）

# 工作目录
WORKING_DIR = "./rag_storage_qwen_bge"


async def check_and_pull_models():
    """检查并下载所需模型"""
    print("🔍 检查Ollama模型状态...")
    
    try:
        client = ollama.Client(host=OLLAMA_BASE_URL)
        
        # 获取已安装模型列表
        models_response = client.list()
        installed_models = [model['name'] for model in models_response['models']]
        
        print(f"📋 已安装模型: {installed_models}")
        
        # 检查所需模型
        required_models = [LLM_MODEL, EMBEDDING_MODEL]
        missing_models = []
        
        for model in required_models:
            if model not in installed_models:
                missing_models.append(model)
            else:
                print(f"✅ 模型已安装: {model}")
        
        # 下载缺失的模型
        if missing_models:
            print(f"📥 需要下载的模型: {missing_models}")
            
            for model in missing_models:
                print(f"⬇️  正在下载 {model}...")
                print(f"   注意: {model} 是大模型，下载可能需要较长时间")
                
                if model == LLM_MODEL:
                    print(f"   {LLM_MODEL} 约需要 20GB 存储空间")
                elif model == EMBEDDING_MODEL:
                    print(f"   {EMBEDDING_MODEL} 约需要 2GB 存储空间")
                
                try:
                    # 下载模型
                    client.pull(model)
                    print(f"✅ {model} 下载完成")
                except Exception as e:
                    print(f"❌ {model} 下载失败: {str(e)}")
                    return False
        
        print("✅ 所有模型准备就绪")
        return True
        
    except Exception as e:
        print(f"❌ 连接Ollama服务失败: {str(e)}")
        print("请确保Ollama服务正在运行: ollama serve")
        return False


def create_qwen_llm_func():
    """创建Qwen2.5 LLM函数"""
    def llm_func(prompt, system_prompt=None, history_messages=[], **kwargs):
        # 从kwargs中移除model参数以避免冲突
        kwargs_filtered = {k: v for k, v in kwargs.items() if k != 'model'}
        return ollama_model_complete(
            prompt=prompt,
            system_prompt=system_prompt,
            history_messages=history_messages,
            host=OLLAMA_BASE_URL,
            options={
                "temperature": 0.7,      # 适中的创造性
                "top_p": 0.8,           # 核采样参数
                "top_k": 40,            # Top-K采样
                "num_ctx": 32768,       # 上下文长度（Qwen2.5支持长上下文）
                "repeat_penalty": 1.1,   # 重复惩罚
            },
            model=LLM_MODEL,
            **kwargs_filtered
        )
    return llm_func


def create_bge_embedding_func():
    """创建BGE中文嵌入函数"""
    return EmbeddingFunc(
        embedding_dim=1024,      # BGE-Large维度
        max_token_size=8192,     # 最大token数
        func=lambda texts: ollama_embed(
            texts=texts,
            embed_model=EMBEDDING_MODEL,
            host=OLLAMA_BASE_URL,
            options={
                "num_ctx": 8192,     # 嵌入上下文长度
            }
        ),
    )


def create_qwen_vision_func():
    """创建Qwen视觉函数（可选）"""
    def vision_func(prompt, system_prompt=None, history_messages=[], image_data=None, **kwargs):
        # 从kwargs中移除model参数以避免冲突
        kwargs_filtered = {k: v for k, v in kwargs.items() if k != 'model'}
        return ollama_model_complete(
            prompt=prompt,
            system_prompt=system_prompt,
            history_messages=history_messages,
            host=OLLAMA_BASE_URL,
            images=[image_data] if image_data else None,
            options={
                "temperature": 0.7,
                "num_ctx": 16384,
            },
            model=VISION_MODEL,
            **kwargs_filtered
        )
    return vision_func


async def create_rag_instance():
    """创建配置好的RAG-Anything实例"""
    print("🚀 初始化RAG-Anything (Qwen2.5 + BGE-Large-ZH)...")
    
    rag = RAGAnything(
        working_dir=WORKING_DIR,
        llm_model_func=create_qwen_llm_func(),
        embedding_func=create_bge_embedding_func(),
        vision_model_func=create_qwen_vision_func(),  # 可选：使用Qwen视觉模型
        # 或者使用OpenAI视觉模型：
        # vision_model_func=create_openai_vision_func("your-api-key"),
    )
    
    print("✅ RAG-Anything初始化完成")
    return rag


async def test_chinese_capabilities():
    """测试中文处理能力"""
    print("\n🧪 测试中文处理能力...")
    
    try:
        rag = await create_rag_instance()
        
        # 确保RAG初始化
        await rag._ensure_lightrag_initialized()
        
        # 插入中文测试内容
        chinese_content = """
        人工智能（Artificial Intelligence，AI）是计算机科学的一个分支，
        它企图了解智能的实质，并生产出一种新的能以人类智能相似的方式做出反应的智能机器。
        
        机器学习是人工智能的一个重要分支，通过算法使机器能够从数据中学习并做出决策或预测。
        深度学习是机器学习的一个子集，使用神经网络来模拟人脑的学习过程。
        
        自然语言处理（NLP）是人工智能的另一个重要领域，专注于让计算机理解、解释和生成人类语言。
        """
        
        print("📝 插入中文测试内容...")
        await rag._insert_text_content(chinese_content)
        
        # 测试中文查询
        chinese_queries = [
            "什么是人工智能？",
            "机器学习和深度学习有什么关系？",
            "自然语言处理的主要目标是什么？",
            "请总结这段文本的主要内容",
        ]
        
        print("\n🔍 测试中文查询能力:")
        for i, query in enumerate(chinese_queries, 1):
            print(f"\n{i}. 问题: {query}")
            try:
                result = await rag.query_with_multimodal(query, mode="hybrid")
                print(f"   回答: {result[:200]}..." if len(result) > 200 else f"   回答: {result}")
            except Exception as e:
                print(f"   ❌ 查询失败: {str(e)}")
        
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        return False


async def test_document_processing():
    """测试文档处理功能"""
    print("\n📄 测试文档处理功能...")
    
    # 这里可以测试实际文档处理
    document_path = "test_document.pdf"  # 替换为实际文档路径
    
    if Path(document_path).exists():
        try:
            rag = await create_rag_instance()
            
            print(f"📖 处理文档: {document_path}")
            await rag.process_document_complete(
                file_path=document_path,
                output_dir="./output_qwen_bge",
                parse_method="auto"
            )
            
            print("✅ 文档处理完成")
            
            # 测试文档相关查询
            doc_queries = [
                "这个文档的主要内容是什么？",
                "文档中有哪些重要的图表或数据？",
                "请总结文档的核心观点",
            ]
            
            for query in doc_queries:
                print(f"\n🔍 查询: {query}")
                result = await rag.query_with_multimodal(query, mode="hybrid")
                print(f"📋 结果: {result[:150]}...")
                
        except Exception as e:
            print(f"❌ 文档处理失败: {str(e)}")
    else:
        print(f"⚠️  文档不存在: {document_path}")
        print("请提供有效的文档路径进行测试")


def print_model_info():
    """打印模型信息"""
    print("📊 模型配置信息:")
    print("=" * 50)
    print(f"🧠 LLM模型: {LLM_MODEL}")
    print("   - 参数量: 32B (量化后约20GB)")
    print("   - 特点: 中文优化，指令微调，长上下文支持")
    print("   - 适用: 中文理解、生成、推理任务")
    
    print(f"\n🔍 嵌入模型: {EMBEDDING_MODEL}")
    print("   - 维度: 1024")
    print("   - 特点: 中文语义理解优化")
    print("   - 适用: 中文文本检索、相似度计算")
    
    print(f"\n👁️  视觉模型: {VISION_MODEL}")
    print("   - 特点: 多模态理解，支持图文对话")
    print("   - 适用: 图像理解、图文问答")
    
    print(f"\n💾 存储需求:")
    print("   - LLM模型: ~20GB")
    print("   - 嵌入模型: ~2GB") 
    print("   - 视觉模型: ~4GB")
    print("   - 总计: ~26GB")


async def main():
    """主函数"""
    print("🦙 RAG-Anything + Qwen2.5 + BGE-Large-ZH 配置示例")
    print("=" * 60)
    
    # 打印模型信息
    print_model_info()
    
    # 检查并下载模型
    if not await check_and_pull_models():
        print("❌ 模型准备失败，请检查网络连接和存储空间")
        return
    
    # 测试中文处理能力
    if await test_chinese_capabilities():
        print("\n✅ 中文处理能力测试通过")
    else:
        print("\n❌ 中文处理能力测试失败")
    
    # 测试文档处理（可选）
    await test_document_processing()
    
    print("\n🎉 配置测试完成！")
    print("\n💡 使用建议:")
    print("1. Qwen2.5-32B在中文理解方面表现优异")
    print("2. BGE-Large-ZH对中文语义检索效果很好")
    print("3. 建议在有足够内存(32GB+)的环境中使用")
    print("4. 首次运行时模型加载可能较慢，请耐心等待")


if __name__ == "__main__":
    asyncio.run(main())
