#!/usr/bin/env python
"""
RAG-Anything with Ollama Local LLM Integration Example

This example demonstrates how to use RAG-Anything with local Ollama services
instead of OpenAI API, providing complete offline capability.

Requirements:
1. Ollama service running locally (ollama serve)
2. Required models pulled:
   - ollama pull llama3.1:8b (or your preferred LLM)
   - ollama pull bge-m3:latest (for embeddings)
   - ollama pull llava:latest (optional, for vision)
"""

import asyncio
import os
from pathlib import Path
from lightrag.base import EmbeddingFunc
from raganything import RAGAnything

# Import Ollama functions from LightRAG
try:
    from lightrag.llm.ollama import ollama_model_complete, ollama_embed
except ImportError:
    print("❌ LightRAG Ollama integration not found. Please install: pip install ollama")
    exit(1)

# Ollama configuration
OLLAMA_BASE_URL = "http://localhost:11434"  # Default Ollama URL
LLM_MODEL = "llama3.1:8b"                   # Your LLM model
EMBEDDING_MODEL = "bge-m3:latest"           # Embedding model
VISION_MODEL = "llava:latest"               # Vision model (optional)

# Working directory
WORKING_DIR = "./rag_storage_ollama"


def create_ollama_llm_func(model_name: str, base_url: str = OLLAMA_BASE_URL):
    """Create Ollama LLM function for RAG-Anything"""
    def llm_func(prompt, system_prompt=None, history_messages=[], **kwargs):
        # 从kwargs中移除model参数以避免冲突
        kwargs_filtered = {k: v for k, v in kwargs.items() if k != 'model'}
        return ollama_model_complete(
            prompt=prompt,
            system_prompt=system_prompt,
            history_messages=history_messages,
            host=base_url,
            model=model_name,
            **kwargs_filtered
        )
    return llm_func


def create_ollama_embedding_func(model_name: str, base_url: str = OLLAMA_BASE_URL):
    """Create Ollama embedding function for RAG-Anything"""
    return EmbeddingFunc(
        embedding_dim=1024,  # BGE-M3 embedding dimension
        max_token_size=8192,
        func=lambda texts: ollama_embed(
            texts=texts,
            embed_model=model_name,
            host=base_url,
        ),
    )


def create_ollama_vision_func(model_name: str, base_url: str = OLLAMA_BASE_URL):
    """Create Ollama vision function for RAG-Anything (if using vision-capable model)"""
    def vision_func(prompt, system_prompt=None, history_messages=[], image_data=None, **kwargs):
        # 从kwargs中移除model参数以避免冲突
        kwargs_filtered = {k: v for k, v in kwargs.items() if k != 'model'}
        return ollama_model_complete(
            prompt=prompt,
            system_prompt=system_prompt,
            history_messages=history_messages,
            host=base_url,
            images=[image_data] if image_data else None,  # Ollama format for images
            model=model_name,
            **kwargs_filtered
        )
    return vision_func


async def test_ollama_connection():
    """Test Ollama service connectivity and model availability"""
    try:
        import ollama
        
        # Test connection
        client = ollama.Client(host=OLLAMA_BASE_URL)
        models = client.list()
        
        print("✅ Ollama service is running")
        print(f"📋 Available models: {[model['name'] for model in models['models']]}")
        
        # Check required models
        model_names = [model['name'] for model in models['models']]
        
        required_models = [LLM_MODEL, EMBEDDING_MODEL]
        missing_models = [model for model in required_models if model not in model_names]
        
        if missing_models:
            print(f"⚠️  Missing models: {missing_models}")
            print("Please pull them using:")
            for model in missing_models:
                print(f"  ollama pull {model}")
            return False
        
        print("✅ All required models are available")
        return True
        
    except Exception as e:
        print(f"❌ Ollama connection failed: {str(e)}")
        print("Please ensure Ollama is running: ollama serve")
        return False


async def main():
    """Main function demonstrating RAG-Anything with Ollama"""
    
    print("🚀 RAG-Anything with Ollama Integration")
    print("=" * 50)
    
    # Test Ollama connection
    if not await test_ollama_connection():
        return
    
    try:
        # Initialize RAG-Anything with Ollama functions
        print("\n📦 Initializing RAG-Anything with Ollama...")
        
        rag = RAGAnything(
            working_dir=WORKING_DIR,
            llm_model_func=create_ollama_llm_func(LLM_MODEL),
            embedding_func=create_ollama_embedding_func(EMBEDDING_MODEL),
            # For vision, you can choose:
            # Option 1: Use Ollama vision model (if available)
            vision_model_func=create_ollama_vision_func(VISION_MODEL),
            # Option 2: Keep using OpenAI for vision (mixed setup)
            # vision_model_func=create_openai_vision_func("your-api-key"),
        )
        
        print("✅ RAG-Anything initialized successfully with Ollama")
        
        # Example: Process a document
        document_path = "path/to/your/document.pdf"  # Replace with actual path
        
        if Path(document_path).exists():
            print(f"\n📄 Processing document: {document_path}")
            
            await rag.process_document_complete(
                file_path=document_path,
                output_dir="./output_ollama",
                parse_method="auto"
            )
            
            print("✅ Document processed successfully")
            
            # Example queries
            queries = [
                "What is the main content of this document?",
                "Summarize the key findings",
                "What images or tables are mentioned?",
            ]
            
            print("\n🔍 Testing queries with Ollama backend:")
            for i, query in enumerate(queries, 1):
                print(f"\n{i}. Query: {query}")
                try:
                    result = await rag.query_with_multimodal(query, mode="hybrid")
                    print(f"   Answer: {result[:200]}..." if len(result) > 200 else f"   Answer: {result}")
                except Exception as e:
                    print(f"   ❌ Query failed: {str(e)}")
        
        else:
            print(f"\n⚠️  Document not found: {document_path}")
            print("Please provide a valid document path to test document processing")
            
            # Test basic functionality without document
            print("\n🧪 Testing basic RAG functionality...")
            
            # Insert some test content
            await rag._ensure_lightrag_initialized()
            await rag._insert_text_content("This is a test document about artificial intelligence and machine learning.")
            
            # Test query
            result = await rag.query_with_multimodal("What is this document about?", mode="local")
            print(f"Test query result: {result}")
    
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        print("\nTroubleshooting tips:")
        print("1. Ensure Ollama is running: ollama serve")
        print("2. Check if models are pulled: ollama list")
        print("3. Verify network connectivity to Ollama service")


def create_openai_vision_func(api_key: str, base_url: str = None):
    """Alternative: Create OpenAI vision function for mixed setup"""
    from lightrag.llm.openai import openai_complete_if_cache
    
    return lambda prompt, system_prompt=None, history_messages=[], image_data=None, **kwargs: openai_complete_if_cache(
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
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}
                    },
                ],
            }
            if image_data
            else {"role": "user", "content": prompt},
        ],
        api_key=api_key,
        base_url=base_url,
        **kwargs,
    ) if image_data else openai_complete_if_cache(
        "gpt-4o-mini",
        prompt,
        system_prompt=system_prompt,
        history_messages=history_messages,
        api_key=api_key,
        base_url=base_url,
        **kwargs,
    )


if __name__ == "__main__":
    asyncio.run(main())
