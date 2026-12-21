from functools import lru_cache

from dotenv import load_dotenv
load_dotenv()
EMBEDDING_MODEL = "all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def _get_embeddings():
    from langchain_huggingface import HuggingFaceEmbeddings
    return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)


def vectorstore(pdf_path):
    from langchain_community.document_loaders import PyPDFLoader
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    from langchain_core.vectorstores import InMemoryVectorStore

    loader = PyPDFLoader(pdf_path)
    document = loader.load()

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = splitter.split_documents(document)
    chunks = [chunk for chunk in chunks if chunk.page_content.strip()]
    if not chunks:
        raise ValueError(
            "No text was extracted from the PDF. Please upload a PDF with selectable text."
        )
    try:
        import torch
    except (ImportError, OSError) as exc:
        raise RuntimeError(
            "PyTorch could not load its Windows DLLs. Install the Microsoft Visual C++ 2015-2022 Redistributable (x64), then restart the app."
        ) from exc

    return InMemoryVectorStore.from_documents(chunks, _get_embeddings())

