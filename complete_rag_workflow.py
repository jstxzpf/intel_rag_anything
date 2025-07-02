#!/usr/bin/env python
"""
完整的RAG-Anything工作流程实现

本脚本实现从文档解析到知识库构建，再到智能问答的完整流程
连接到远程Ollama服务器：10.132.60.111
"""

import asyncio
import os
import logging
from pathlib import Path
from typing import List, Dict, Any
from lightrag.base import EmbeddingFunc
from raganything import RAGAnything
from lightrag.llm.ollama import ollama_model_complete, ollama_embed

# ==================== 配置部分 ====================

# 远程Ollama服务器配置
OLLAMA_HOST = "10.132.60.111"
OLLAMA_PORT = 11434
OLLAMA_BASE_URL = f"http://{OLLAMA_HOST}:{OLLAMA_PORT}"

# 模型配置
LLM_MODEL = "qwen2.5:32b-instruct-q4_K_M"
EMBEDDING_MODEL = "quentinz/bge-large-zh-v1.5:latest"

# 工作目录配置
WORKING_DIR = "./rag_knowledge_base"
DOCUMENTS_DIR = "./documents"  # 存放待处理文档的目录
OUTPUT_DIR = "./parsed_output"  # 解析结果输出目录

# 日志配置
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class RAGWorkflow:
    """完整的RAG工作流程类"""
    
    def __init__(self):
        self.rag = None
        self.setup_directories()
    
    def setup_directories(self):
        """创建必要的目录"""
        for directory in [WORKING_DIR, DOCUMENTS_DIR, OUTPUT_DIR]:
            Path(directory).mkdir(parents=True, exist_ok=True)
            logger.info(f"✅ 目录已准备: {directory}")
    
    async def test_ollama_connection(self) -> bool:
        """测试与远程Ollama服务器的连接"""
        logger.info(f"🔍 测试连接到Ollama服务器: {OLLAMA_BASE_URL}")
        
        try:
            import requests
            response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=10)
            
            if response.status_code == 200:
                models = response.json()
                available_models = [model['name'] for model in models.get('models', [])]
                logger.info(f"✅ 连接成功，可用模型: {available_models}")
                
                # 检查所需模型是否可用
                required_models = [LLM_MODEL, EMBEDDING_MODEL]
                missing_models = [model for model in required_models if model not in available_models]
                
                if missing_models:
                    logger.error(f"❌ 缺少模型: {missing_models}")
                    return False
                
                logger.info("✅ 所有必需模型都可用")
                return True
            else:
                logger.error(f"❌ 连接失败，状态码: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"❌ 连接测试失败: {str(e)}")
            logger.error("请检查:")
            logger.error("1. 服务器IP地址是否正确")
            logger.error("2. Ollama服务是否在运行")
            logger.error("3. 防火墙是否允许11434端口")
            logger.error("4. 网络连接是否正常")
            return False
    
    def create_llm_function(self):
        """创建LLM函数"""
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
                    "num_ctx": 32768,  # 长上下文支持
                    "repeat_penalty": 1.1,
                    "top_k": 40,
                },
                model=LLM_MODEL,
                **kwargs_filtered
            )
        return llm_func
    
    def create_embedding_function(self):
        """创建嵌入函数"""
        return EmbeddingFunc(
            embedding_dim=1024,  # BGE-Large维度
            max_token_size=8192,
            func=lambda texts: ollama_embed(
                texts=texts,
                embed_model=EMBEDDING_MODEL,
                host=OLLAMA_BASE_URL,
            ),
        )
    
    def create_vision_function(self):
        """创建视觉函数（使用LLM模型处理，如果不支持视觉则回退到文本）"""
        llm_func = self.create_llm_function()
        
        def vision_func(prompt, system_prompt=None, history_messages=[], image_data=None, **kwargs):
            if image_data:
                # 如果有图像数据，尝试使用视觉模型
                # 这里可以根据需要调整为支持视觉的模型
                enhanced_prompt = f"请分析这张图像并回答：{prompt}"
                return llm_func(enhanced_prompt, system_prompt, history_messages, **kwargs)
            else:
                # 纯文本处理
                return llm_func(prompt, system_prompt, history_messages, **kwargs)
        
        return vision_func
    
    async def initialize_rag(self):
        """初始化RAG-Anything实例"""
        logger.info("🚀 初始化RAG-Anything...")
        
        self.rag = RAGAnything(
            working_dir=WORKING_DIR,
            llm_model_func=self.create_llm_function(),
            embedding_func=self.create_embedding_function(),
            vision_model_func=self.create_vision_function(),
        )
        
        logger.info("✅ RAG-Anything初始化完成")
        return self.rag
    
    async def parse_documents(self, document_paths: List[str] = None) -> Dict[str, Any]:
        """
        解析文档
        
        Args:
            document_paths: 文档路径列表，如果为None则处理documents目录下的所有文档
        
        Returns:
            解析结果统计
        """
        logger.info("📄 开始文档解析...")
        
        if document_paths is None:
            # 自动发现documents目录下的文档
            document_paths = []
            supported_extensions = ['.pdf', '.docx', '.doc', '.pptx', '.ppt', '.xlsx', '.xls', '.txt', '.md']
            
            for ext in supported_extensions:
                document_paths.extend(Path(DOCUMENTS_DIR).glob(f"*{ext}"))
                document_paths.extend(Path(DOCUMENTS_DIR).glob(f"**/*{ext}"))  # 递归搜索
        
        if not document_paths:
            logger.warning(f"⚠️  在 {DOCUMENTS_DIR} 目录下未找到支持的文档")
            logger.info("支持的格式: PDF, DOCX, DOC, PPTX, PPT, XLSX, XLS, TXT, MD")
            return {"processed": 0, "failed": 0, "files": []}
        
        results = {"processed": 0, "failed": 0, "files": []}
        
        for doc_path in document_paths:
            doc_path = Path(doc_path)
            logger.info(f"📖 处理文档: {doc_path.name}")
            
            try:
                # 使用RAG-Anything解析文档
                await self.rag.process_document_complete(
                    file_path=str(doc_path),
                    output_dir=OUTPUT_DIR,
                    parse_method="auto"  # 自动选择解析方法
                )
                
                results["processed"] += 1
                results["files"].append({"file": str(doc_path), "status": "success"})
                logger.info(f"✅ 文档处理成功: {doc_path.name}")
                
            except Exception as e:
                results["failed"] += 1
                results["files"].append({"file": str(doc_path), "status": "failed", "error": str(e)})
                logger.error(f"❌ 文档处理失败: {doc_path.name}, 错误: {str(e)}")
        
        logger.info(f"📊 文档解析完成: 成功 {results['processed']} 个, 失败 {results['failed']} 个")
        return results
    
    async def build_knowledge_base(self, additional_texts: List[str] = None):
        """
        构建知识库
        
        Args:
            additional_texts: 额外的文本内容列表
        """
        logger.info("🏗️  构建知识库...")
        
        # 确保RAG已初始化
        await self.rag._ensure_lightrag_initialized()
        
        # 如果有额外的文本内容，添加到知识库
        if additional_texts:
            for i, text in enumerate(additional_texts):
                logger.info(f"📝 添加文本内容 {i+1}/{len(additional_texts)}")
                await self.rag._insert_text_content(text)
        
        logger.info("✅ 知识库构建完成")
    
    async def query_knowledge_base(self, question: str, mode: str = "hybrid") -> str:
        """
        查询知识库
        
        Args:
            question: 问题
            mode: 查询模式 ("hybrid", "local", "global")
        
        Returns:
            回答结果
        """
        logger.info(f"🔍 查询问题: {question}")
        logger.info(f"📋 查询模式: {mode}")
        
        try:
            result = await self.rag.query_with_multimodal(question, mode=mode)
            logger.info("✅ 查询完成")
            return result
        except Exception as e:
            logger.error(f"❌ 查询失败: {str(e)}")
            raise
    
    async def interactive_qa(self):
        """交互式问答"""
        logger.info("🤖 启动交互式问答系统")
        logger.info("输入 'quit' 或 'exit' 退出")
        logger.info("输入 'mode:hybrid/local/global' 切换查询模式")
        
        current_mode = "hybrid"
        
        while True:
            try:
                question = input(f"\n[{current_mode}模式] 请输入您的问题: ").strip()
                
                if question.lower() in ['quit', 'exit', '退出']:
                    logger.info("👋 再见！")
                    break
                
                if question.startswith('mode:'):
                    new_mode = question.split(':', 1)[1].strip()
                    if new_mode in ['hybrid', 'local', 'global']:
                        current_mode = new_mode
                        logger.info(f"✅ 查询模式已切换为: {current_mode}")
                    else:
                        logger.warning("⚠️  无效模式，支持: hybrid, local, global")
                    continue
                
                if not question:
                    continue
                
                # 查询知识库
                answer = await self.query_knowledge_base(question, mode=current_mode)
                
                print(f"\n🤖 回答:")
                print("-" * 50)
                print(answer)
                print("-" * 50)
                
            except KeyboardInterrupt:
                logger.info("\n👋 用户中断，退出系统")
                break
            except Exception as e:
                logger.error(f"❌ 处理问题时出错: {str(e)}")


async def main():
    """主函数 - 完整工作流程"""
    logger.info("🚀 启动RAG-Anything完整工作流程")
    logger.info("=" * 60)
    
    # 创建工作流程实例
    workflow = RAGWorkflow()
    
    # 1. 测试Ollama连接
    logger.info("步骤 1: 测试远程Ollama连接")
    if not await workflow.test_ollama_connection():
        logger.error("❌ 无法连接到Ollama服务器，请检查配置")
        return
    
    # 2. 初始化RAG系统
    logger.info("\n步骤 2: 初始化RAG系统")
    await workflow.initialize_rag()
    
    # 3. 解析文档
    logger.info("\n步骤 3: 解析文档")
    parse_results = await workflow.parse_documents()
    
    if parse_results["processed"] == 0:
        logger.warning("⚠️  没有成功处理任何文档")
        logger.info(f"请将文档放入 {DOCUMENTS_DIR} 目录")
        
        # 添加示例文本用于测试
        logger.info("📝 添加示例文本用于测试...")
        sample_texts = [
            """
            人工智能（AI）是计算机科学的一个分支，致力于创建能够执行通常需要人类智能的任务的系统。
            AI包括多个子领域，如机器学习、深度学习、自然语言处理、计算机视觉等。
            机器学习是AI的核心技术之一，它使计算机能够从数据中学习并做出预测或决策。
            """,
            """
            深度学习是机器学习的一个子集，使用人工神经网络来模拟人脑的学习过程。
            深度学习在图像识别、语音识别、自然语言处理等领域取得了突破性进展。
            卷积神经网络（CNN）特别适用于图像处理任务。
            循环神经网络（RNN）和长短期记忆网络（LSTM）适用于序列数据处理。
            """
        ]
        await workflow.build_knowledge_base(additional_texts=sample_texts)
    else:
        # 4. 构建知识库
        logger.info("\n步骤 4: 构建知识库")
        await workflow.build_knowledge_base()
    
    # 5. 测试查询
    logger.info("\n步骤 5: 测试查询功能")
    test_questions = [
        "什么是人工智能？",
        "机器学习和深度学习有什么区别？",
        "请总结文档的主要内容",
    ]
    
    for question in test_questions:
        try:
            answer = await workflow.query_knowledge_base(question)
            logger.info(f"问题: {question}")
            logger.info(f"回答: {answer[:100]}...")
            print()
        except Exception as e:
            logger.error(f"测试查询失败: {str(e)}")
    
    # 6. 启动交互式问答
    logger.info("\n步骤 6: 启动交互式问答")
    await workflow.interactive_qa()


if __name__ == "__main__":
    asyncio.run(main())
