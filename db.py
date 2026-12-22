import os
from functools import lru_cache
from threading import Lock

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

from dotenv import load_dotenv
load_dotenv()
<<<<<<< HEAD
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
=======
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_BATCH_SIZE = 8
MAX_PDF_PAGES = 200
MAX_PDF_CHUNKS = 2000
_embedding_init_lock = Lock()


@lru_cache(maxsize=1)
def _load_embeddings():
>>>>>>> 1607625 (Making upload section better)
    try:
        import torch
    except (ImportError, OSError) as exc:
        raise RuntimeError(
            "PyTorch could not be loaded. Install a compatible CPU build of PyTorch."
        ) from exc

    torch.set_num_threads(1)
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"batch_size": EMBEDDING_BATCH_SIZE},
    )


def _get_embeddings():
    with _embedding_init_lock:
        return _load_embeddings()


def warm_up_embeddings():
    _get_embeddings()


def vectorstore(pdf_path):
    loader = PyPDFLoader(pdf_path)
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    store = InMemoryVectorStore(_get_embeddings())
    batch = []
    chunk_count = 0

    for page_number, page in enumerate(loader.lazy_load(), start=1):
        if page_number > MAX_PDF_PAGES:
            raise ValueError(
                f"PDF exceeds the {MAX_PDF_PAGES}-page processing limit."
            )

        for chunk in splitter.split_documents([page]):
            if not chunk.page_content.strip():
                continue

            chunk_count += 1
            if chunk_count > MAX_PDF_CHUNKS:
                raise ValueError(
                    f"PDF exceeds the {MAX_PDF_CHUNKS}-chunk processing limit."
                )
            batch.append(chunk)

            if len(batch) >= EMBEDDING_BATCH_SIZE:
                store.add_documents(batch)
                batch.clear()

    if batch:
        store.add_documents(batch)

    if chunk_count == 0:
        raise ValueError(
            "No text was extracted from the PDF. Please upload a PDF with selectable text."
        )
    return store

