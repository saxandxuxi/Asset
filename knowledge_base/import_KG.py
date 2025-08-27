from langchain_community.document_loaders import (
    DirectoryLoader, Docx2txtLoader, UnstructuredPDFLoader,
    UnstructuredExcelLoader, CSVLoader
)
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.document_loaders import UnstructuredImageLoader
from langchain_core.documents import Document
from langchain_community.vectorstores.utils import filter_complex_metadata
import os
import pytesseract
import glob  # 用于自动查找文件
import shutil
from langchain.vectorstores import utils as chromautils

from prompt.rag_prompt import build_retrieval_query
from utils.universal_rag_response import retrieve_relevant_docs, load_existing_knowledge_base

# 配置tesseract路径
tesseract_cmd = r'D:\Program Files\Tesseract-OCR\tesseract.exe'
pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
os.environ["PATH"] += os.pathsep + os.path.dirname(tesseract_cmd)
CHROMA_DB_PATH = "../chroma_db"
DOC_DIR = '../data/资产收益设置知识库'


def load_png_with_ocr(doc_path):
    """加载单个PNG文件并使用中文OCR识别"""
    try:
        loader = UnstructuredImageLoader(
            file_path=doc_path,
            strategy="ocr_only",
            mode="elements",
            tesseract_config={
                "tesseract_cmd": tesseract_cmd,
                "ocr_languages": "chi_sim"  # 强制中文识别
            }
        )
        documents = loader.load()
        # 补充文件类型元数据，方便后续过滤
        for doc in documents:
            doc.metadata["file_type"] = "png"
        return documents
    except Exception as e:
        print(f"加载PNG文件 {os.path.basename(doc_path)} 失败: {e}")
        return []


def get_all_png_files(root_dir):
    """自动查找目录下所有PNG文件（包括子目录）"""
    # 递归查找所有.png文件，不区分大小写（匹配.PNG和.png）
    png_files = glob.glob(
        os.path.join(root_dir, "**", "*.png"),
        recursive=True
    )
    print(f"自动发现 {len(png_files)} 个PNG文件")
    return png_files


def build_local_knowledge_base():
    if os.path.exists(CHROMA_DB_PATH):
        try:
            shutil.rmtree(CHROMA_DB_PATH)
            print(f"已删除原有向量库目录: {CHROMA_DB_PATH}")
        except Exception as e:
            print(f"删除原有向量库目录失败: {e}")
            return None
    all_documents = []

    # 1. 加载其他格式文件
    loaders = {
        ".docx": Docx2txtLoader,
        ".pdf": UnstructuredPDFLoader,
        ".xlsx": UnstructuredExcelLoader,
    }
    for ext, loader_cls in loaders.items():
        try:
            loader = DirectoryLoader(
                path=DOC_DIR,
                glob=f"**/*{ext}",
                loader_cls=loader_cls,
                recursive=True
            )
            documents = loader.load()
            all_documents.extend(documents)
            print(f"成功加载{len(documents)}个{ext}文件")
        except Exception as e:
            print(f"加载{ext}文件时出错: {e}")

    # # 2. 自动加载所有PNG文件（核心优化）
    png_files = get_all_png_files(DOC_DIR)
    for png_path in png_files:
        png_docs = load_png_with_ocr(png_path)  # 调用已定义的OCR加载函数
        png_docs = chromautils.filter_complex_metadata(png_docs)
        all_documents.extend(png_docs)

    if not all_documents:
        raise ValueError("未加载到任何文档，请检查文档路径和格式")

    # 3. 文本分割
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=2000,
        chunk_overlap=500
    )
    split_docs = text_splitter.split_documents(all_documents)

    # 5. 初始化嵌入模型
    embeddings = HuggingFaceEmbeddings(
        model_name="../models/BAAI/bge-large-zh-v1___5",
        model_kwargs={'device': 'cuda'}  # 根据实际环境调整
    )

    # 6. 构建向量库
    db = Chroma.from_documents(
        documents=split_docs,
        embedding=embeddings,
        persist_directory=CHROMA_DB_PATH
    )
    return db


if __name__ == "__main__":
    # knowledge_base = build_local_knowledge_base()

    knowledge_base = load_existing_knowledge_base()
    top_k = 5
    final_rag_prompt = build_retrieval_query('美团单车')
    relevant_doc = retrieve_relevant_docs(knowledge_base, final_rag_prompt, top_k)
    for doc in relevant_doc:
        print(doc)
    print(f"知识库构建完成！向量库路径：{knowledge_base._persist_directory}")
    print(f"加载文档片段数：{len(knowledge_base.get()['documents'])}")
