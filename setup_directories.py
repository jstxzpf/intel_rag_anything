#!/usr/bin/env python
"""
RAG-Anything目录结构设置脚本

自动创建推荐的目录结构并提供文档组织建议
"""

import os
from pathlib import Path
import shutil

def create_directory_structure():
    """创建推荐的目录结构"""
    
    # 主要目录列表
    directories = [
        # 文档存放目录
        "documents",
        "documents/pdf",
        "documents/office", 
        "documents/text",
        "documents/images",
        
        # 系统工作目录
        "rag_knowledge_base",
        "parsed_output",
        "logs",
        
        # 备份和临时目录
        "backup",
        "temp",
    ]
    
    print("🚀 创建RAG-Anything目录结构...")
    
    for directory in directories:
        dir_path = Path(directory)
        dir_path.mkdir(parents=True, exist_ok=True)
        print(f"✅ 创建目录: {directory}")
    
    # 创建说明文件
    create_readme_files()
    
    print("\n📁 目录结构创建完成!")
    print_directory_guide()


def create_readme_files():
    """创建各目录的说明文件"""
    
    readme_contents = {
        "documents/README.md": """# 📄 文档存放目录

## 目录说明
- `pdf/` - 存放PDF文档
- `office/` - 存放Office文档 (Word, Excel, PowerPoint)
- `text/` - 存放文本文档 (TXT, Markdown)
- `images/` - 存放图像文档

## 支持的文件格式
- **PDF**: .pdf
- **Office**: .docx, .doc, .pptx, .ppt, .xlsx, .xls
- **文本**: .txt, .md
- **图像**: .jpg, .jpeg, .png, .bmp, .tiff, .gif, .webp

## 使用建议
1. 按文件类型分类存放文档
2. 使用有意义的文件名
3. 单个文件建议不超过100MB
4. 总文档大小建议控制在10GB以内

## 批量处理
将文档放入此目录后，运行以下命令进行批量处理：
```bash
python complete_rag_workflow.py
```
""",

        "documents/pdf/README.md": """# 📄 PDF文档目录

将您的PDF文档放在这里。

## 建议
- 文件大小: 建议 < 100MB
- 页数: 建议 < 500页
- 格式: 支持文本PDF和扫描PDF (OCR)
- 命名: 使用有意义的中文或英文名称

## 示例
- 技术文档.pdf
- 用户手册.pdf
- 研究报告_2024.pdf
""",

        "documents/office/README.md": """# 📊 Office文档目录

将您的Office文档放在这里。

## 支持格式
- Word: .docx, .doc
- Excel: .xlsx, .xls  
- PowerPoint: .pptx, .ppt

## 建议
- 文件大小: 建议 < 50MB
- 复杂度: 避免过于复杂的格式
- 图表: 支持内嵌图表和表格

## 注意
Office文档会自动转换为PDF后处理，确保LibreOffice已安装。
""",

        "documents/text/README.md": """# 📝 文本文档目录

将您的文本文档放在这里。

## 支持格式
- 纯文本: .txt
- Markdown: .md

## 建议
- 编码: 使用UTF-8编码
- 大小: 建议 < 20MB
- 结构: Markdown支持标题、列表、表格等格式

## 优势
文本文档处理速度最快，建议优先使用。
""",

        "documents/images/README.md": """# 🖼️ 图像文档目录

将您的图像文档放在这里。

## 支持格式
- 常用格式: .jpg, .jpeg, .png
- 其他格式: .bmp, .tiff, .gif, .webp

## 建议
- 分辨率: 建议 < 4K
- 文件大小: 建议 < 10MB
- 内容: 包含文字的图像效果更好

## 处理方式
图像会通过OCR技术提取文字内容。
"""
    }
    
    for file_path, content in readme_contents.items():
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)


def print_directory_guide():
    """打印目录使用指南"""
    
    guide = """
📋 RAG-Anything 目录使用指南
═══════════════════════════════════════

📁 主要目录说明:

1. 📄 documents/          ← 👈 将您的文档放在这里
   ├── pdf/              ← PDF文档
   ├── office/           ← Word, Excel, PPT文档  
   ├── text/             ← TXT, Markdown文档
   └── images/           ← 图像文档

2. 🗄️ rag_knowledge_base/ ← 知识库存储 (自动管理)
3. 📤 parsed_output/      ← 解析结果 (自动生成)
4. 📋 logs/              ← 系统日志 (自动生成)

🚀 快速开始:

1. 将文档放入 documents/ 对应子目录
2. 运行: python complete_rag_workflow.py
3. 等待文档处理完成
4. 开始智能问答

💡 最佳实践:

✅ 推荐做法:
- 按类型分类存放文档
- 使用有意义的文件名
- 控制单个文件大小 (<100MB)
- 定期清理不需要的文档

❌ 避免做法:
- 不要放入过大的文件 (>500MB)
- 不要使用特殊字符命名
- 不要混合不同语言的文档
- 不要放入损坏的文件

📊 性能建议:

文档数量     | 总大小    | 处理时间    | 内存需求
-----------|----------|-----------|----------
< 100个    | < 1GB    | < 30分钟   | 32GB
< 1000个   | < 10GB   | < 3小时    | 64GB  
< 5000个   | < 50GB   | < 15小时   | 128GB

🔧 常用命令:

# 检查目录结构
ls -la documents/

# 统计文档数量
find documents/ -type f | wc -l

# 检查文档大小
du -sh documents/

# 运行完整工作流程
python complete_rag_workflow.py

# 运行简化演示
python simple_rag_demo.py
"""
    
    print(guide)


def check_existing_documents():
    """检查现有文档"""
    documents_dir = Path("documents")
    
    if not documents_dir.exists():
        return
    
    print("\n🔍 检查现有文档...")
    
    file_count = 0
    total_size = 0
    
    for file_path in documents_dir.rglob("*"):
        if file_path.is_file() and not file_path.name.startswith('.'):
            file_count += 1
            total_size += file_path.stat().st_size
    
    if file_count > 0:
        total_size_mb = total_size / (1024 * 1024)
        print(f"📊 发现 {file_count} 个文档，总大小 {total_size_mb:.1f}MB")
        
        # 按类型统计
        extensions = {}
        for file_path in documents_dir.rglob("*"):
            if file_path.is_file():
                ext = file_path.suffix.lower()
                extensions[ext] = extensions.get(ext, 0) + 1
        
        print("📋 文档类型分布:")
        for ext, count in sorted(extensions.items()):
            if ext:  # 忽略无扩展名文件
                print(f"  {ext}: {count}个")
    else:
        print("📭 documents目录为空，请添加文档后开始处理")


def move_documents_interactive():
    """交互式移动文档"""
    current_dir = Path(".")
    
    # 查找当前目录下的文档文件
    supported_extensions = ['.pdf', '.docx', '.doc', '.pptx', '.ppt', '.xlsx', '.xls', '.txt', '.md', '.jpg', '.jpeg', '.png']
    
    found_docs = []
    for ext in supported_extensions:
        found_docs.extend(current_dir.glob(f"*{ext}"))
    
    if not found_docs:
        print("📭 当前目录下未找到支持的文档文件")
        return
    
    print(f"\n📄 发现 {len(found_docs)} 个文档文件:")
    for i, doc in enumerate(found_docs, 1):
        print(f"  {i}. {doc.name}")
    
    choice = input(f"\n是否将这些文档移动到documents目录？(y/n): ").strip().lower()
    
    if choice in ['y', 'yes', '是']:
        moved_count = 0
        for doc in found_docs:
            # 根据扩展名确定目标目录
            ext = doc.suffix.lower()
            if ext == '.pdf':
                target_dir = Path("documents/pdf")
            elif ext in ['.docx', '.doc', '.pptx', '.ppt', '.xlsx', '.xls']:
                target_dir = Path("documents/office")
            elif ext in ['.txt', '.md']:
                target_dir = Path("documents/text")
            elif ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif', '.webp']:
                target_dir = Path("documents/images")
            else:
                target_dir = Path("documents")
            
            target_path = target_dir / doc.name
            
            try:
                shutil.move(str(doc), str(target_path))
                print(f"✅ 移动: {doc.name} → {target_dir}")
                moved_count += 1
            except Exception as e:
                print(f"❌ 移动失败: {doc.name}, 错误: {str(e)}")
        
        print(f"\n🎉 成功移动 {moved_count} 个文档")


def main():
    """主函数"""
    print("🚀 RAG-Anything 目录设置工具")
    print("=" * 50)
    
    # 创建目录结构
    create_directory_structure()
    
    # 检查现有文档
    check_existing_documents()
    
    # 交互式移动文档
    move_documents_interactive()
    
    print("\n🎉 设置完成！")
    print("\n📝 下一步:")
    print("1. 将文档放入 documents/ 对应子目录")
    print("2. 运行: python complete_rag_workflow.py")
    print("3. 开始使用RAG问答系统")


if __name__ == "__main__":
    main()
