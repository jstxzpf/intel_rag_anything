#!/usr/bin/env python
"""
简化版RAG演示脚本

快速演示如何使用RAG-Anything连接远程Ollama服务器进行文档问答
"""

import asyncio
import logging
from pathlib import Path
from lightrag.base import EmbeddingFunc
from raganything import RAGAnything
from lightrag.llm.ollama import ollama_model_complete, ollama_embed

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 远程Ollama配置
OLLAMA_BASE_URL = "http://10.132.60.111:11434"
LLM_MODEL = "qwen2.5:32b-instruct-q4_K_M"
EMBEDDING_MODEL = "quentinz/bge-large-zh-v1.5:latest"


async def create_rag_instance():
    """创建RAG实例"""
    logger.info("🚀 创建RAG实例...")
    
    # LLM函数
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
                "num_ctx": 32768,
                "repeat_penalty": 1.1,
            },
            model=LLM_MODEL,
            **kwargs_filtered
        )
    
    # 嵌入函数
    embedding_func = EmbeddingFunc(
        embedding_dim=1024,
        max_token_size=8192,
        func=lambda texts: ollama_embed(
            texts=texts,
            embed_model=EMBEDDING_MODEL,
            host=OLLAMA_BASE_URL,
        ),
    )
    
    # 创建RAG实例
    rag = RAGAnything(
        working_dir="./demo_rag_storage",
        llm_model_func=llm_func,
        embedding_func=embedding_func,
        vision_model_func=llm_func,  # 使用相同的LLM处理视觉任务
    )
    
    logger.info("✅ RAG实例创建完成")
    return rag


async def test_connection():
    """测试连接"""
    logger.info(f"🔍 测试连接到: {OLLAMA_BASE_URL}")
    
    try:
        import requests
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=10)
        
        if response.status_code == 200:
            models = response.json()
            available_models = [model['name'] for model in models.get('models', [])]
            logger.info(f"✅ 连接成功，可用模型: {available_models}")
            
            # 检查所需模型
            required_models = [LLM_MODEL, EMBEDDING_MODEL]
            missing_models = [model for model in required_models if model not in available_models]
            
            if missing_models:
                logger.error(f"❌ 缺少模型: {missing_models}")
                return False
            
            return True
        else:
            logger.error(f"❌ 连接失败: {response.status_code}")
            return False
            
    except Exception as e:
        logger.error(f"❌ 连接测试失败: {str(e)}")
        return False


async def demo_document_processing():
    """演示文档处理"""
    logger.info("📄 演示文档处理功能")
    
    # 创建RAG实例
    rag = await create_rag_instance()
    
    # 检查是否有文档
    documents_dir = Path("./documents")
    documents_dir.mkdir(exist_ok=True)
    
    # 查找文档
    doc_files = []
    for ext in ['.pdf', '.docx', '.doc', '.txt', '.md']:
        doc_files.extend(documents_dir.glob(f"*{ext}"))
    
    if doc_files:
        logger.info(f"📚 找到 {len(doc_files)} 个文档")
        
        for doc_file in doc_files[:3]:  # 最多处理3个文档作为演示
            logger.info(f"📖 处理文档: {doc_file.name}")
            try:
                await rag.process_document_complete(
                    file_path=str(doc_file),
                    output_dir="./demo_output",
                    parse_method="auto"
                )
                logger.info(f"✅ 文档处理成功: {doc_file.name}")
            except Exception as e:
                logger.error(f"❌ 文档处理失败: {doc_file.name}, 错误: {str(e)}")
    else:
        logger.info("📝 未找到文档，使用示例文本")
        
        # 添加示例文本
        sample_text = """
        人工智能（Artificial Intelligence, AI）是计算机科学的一个分支，
        它企图了解智能的实质，并生产出一种新的能以人类智能相似的方式做出反应的智能机器。
        
        机器学习是人工智能的一个重要分支，它是一种通过算法使机器能够从数据中学习并做出决策或预测的技术。
        机器学习包括监督学习、无监督学习和强化学习等不同类型。
        
        深度学习是机器学习的一个子集，它使用人工神经网络来模拟人脑的学习过程。
        深度学习在图像识别、语音识别、自然语言处理等领域取得了突破性进展。
        
        自然语言处理（NLP）是人工智能的另一个重要领域，专注于让计算机理解、解释和生成人类语言。
        NLP技术被广泛应用于机器翻译、情感分析、文本摘要、问答系统等应用中。
        """
        
        await rag._ensure_lightrag_initialized()
        await rag._insert_text_content(sample_text)
        logger.info("✅ 示例文本已添加到知识库")
    
    return rag


async def demo_qa_system(rag):
    """演示问答系统"""
    logger.info("🤖 演示问答系统")
    
    # 测试问题
    test_questions = [
        "什么是人工智能？",
        "机器学习有哪些类型？",
        "深度学习和机器学习有什么关系？",
        "自然语言处理的应用有哪些？",
        "请总结文档的主要内容",
    ]
    
    for i, question in enumerate(test_questions, 1):
        logger.info(f"\n🔍 问题 {i}: {question}")
        
        try:
            # 使用不同的查询模式
            modes = ["hybrid", "local", "global"]
            
            for mode in modes:
                logger.info(f"📋 使用 {mode} 模式查询...")
                answer = await rag.query_with_multimodal(question, mode=mode)
                
                print(f"\n[{mode.upper()}模式] 问题: {question}")
                print(f"回答: {answer[:200]}..." if len(answer) > 200 else f"回答: {answer}")
                print("-" * 50)
                
                # 只演示第一个问题的所有模式，其他问题使用hybrid模式
                if i > 1:
                    break
                    
        except Exception as e:
            logger.error(f"❌ 查询失败: {str(e)}")


async def interactive_demo(rag):
    """交互式演示"""
    logger.info("🎮 启动交互式演示")
    print("\n" + "="*60)
    print("🤖 RAG-Anything 交互式问答系统")
    print("="*60)
    print("💡 使用说明:")
    print("  - 直接输入问题进行查询")
    print("  - 输入 'mode:hybrid/local/global' 切换查询模式")
    print("  - 输入 'help' 查看帮助")
    print("  - 输入 'quit' 或 'exit' 退出")
    print("="*60)
    
    current_mode = "hybrid"
    
    while True:
        try:
            question = input(f"\n[{current_mode}] 请输入问题: ").strip()
            
            if question.lower() in ['quit', 'exit', '退出', 'q']:
                print("👋 感谢使用，再见！")
                break
            
            if question.lower() == 'help':
                print("\n📖 帮助信息:")
                print("  hybrid模式: 结合向量搜索和图遍历的混合检索")
                print("  local模式:  基于局部上下文的检索")
                print("  global模式: 基于全局知识图谱的检索")
                print("  建议使用hybrid模式获得最佳效果")
                continue
            
            if question.startswith('mode:'):
                new_mode = question.split(':', 1)[1].strip().lower()
                if new_mode in ['hybrid', 'local', 'global']:
                    current_mode = new_mode
                    print(f"✅ 查询模式已切换为: {current_mode}")
                else:
                    print("❌ 无效模式，支持: hybrid, local, global")
                continue
            
            if not question:
                continue
            
            # 查询知识库
            print(f"🔍 正在查询...")
            answer = await rag.query_with_multimodal(question, mode=current_mode)
            
            print(f"\n🤖 回答:")
            print("="*50)
            print(answer)
            print("="*50)
            
        except KeyboardInterrupt:
            print("\n👋 用户中断，退出系统")
            break
        except Exception as e:
            print(f"❌ 处理问题时出错: {str(e)}")


async def main():
    """主演示函数"""
    print("🚀 RAG-Anything 远程Ollama演示")
    print("="*60)
    
    # 1. 测试连接
    print("步骤 1: 测试远程Ollama连接")
    if not await test_connection():
        print("❌ 连接失败，请检查:")
        print("  1. Ollama服务是否在10.132.60.111:11434运行")
        print("  2. 网络连接是否正常")
        print("  3. 防火墙是否允许访问")
        return
    
    # 2. 处理文档
    print("\n步骤 2: 文档处理和知识库构建")
    rag = await demo_document_processing()
    
    # 3. 演示问答
    print("\n步骤 3: 问答系统演示")
    await demo_qa_system(rag)
    
    # 4. 交互式演示
    print("\n步骤 4: 交互式问答")
    choice = input("是否启动交互式问答？(y/n): ").strip().lower()
    if choice in ['y', 'yes', '是']:
        await interactive_demo(rag)
    
    print("\n🎉 演示完成！")


if __name__ == "__main__":
    asyncio.run(main())
