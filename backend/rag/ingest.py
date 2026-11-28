import os
import re
from functools import lru_cache
from pathlib import Path
from zlib import crc32

from dotenv import load_dotenv

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
EMBEDDING_MODEL = "text-embedding-ada-002"


@lru_cache(maxsize=1)
def manual_index():
    from llama_index.embeddings.openai import OpenAIEmbedding
    from llama_index.vector_stores.pinecone import PineconeVectorStore

    store = PineconeVectorStore(
        index_name=os.getenv("PINECONE_INDEX", "nexus-giga-hybrid"),
        namespace=os.getenv("PINECONE_NAMESPACE", "nexus-giga-manuals"),
        add_sparse_vector=True,
        tokenizer=sparse_token_ids,
    )
    return store, OpenAIEmbedding(model=EMBEDDING_MODEL, timeout=20, max_retries=1)


def sparse_token_ids(texts: list[str]) -> list[list[int]]:
    """Use the same stable, case-insensitive term IDs at ingestion and lookup."""
    return [
        [crc32(term.encode()) for term in re.findall(r"\w+", text.casefold())]
        for text in texts
    ]


def ingest_factory_manuals():
    from llama_index.core.schema import TextNode
    from pypdf import PdfReader

    nodes = []
    for path in sorted(DATA_DIR.glob("*.pdf")):
        for page_number, page in enumerate(PdfReader(path).pages, start=1):
            text = page.extract_text().strip()
            if text:
                nodes.append(TextNode(
                    id_=f"{path.name}#{page_number}",
                    text=text,
                    metadata={
                        "file_name": path.name,
                        "page_number": page_number,
                        "equipment_id": path.stem.split("_", 1)[0].upper(),
                    },
                ))
    if not nodes:
        raise RuntimeError(f"No readable PDF pages found in {DATA_DIR}")

    store, embedding = manual_index()
    vectors = embedding.get_text_embedding_batch([node.text for node in nodes])
    for node, vector in zip(nodes, vectors, strict=True):
        node.embedding = vector
    store.add(nodes)
    print(f"Indexed {len(nodes)} PDF pages in Pinecone namespace {store.namespace}.")


def search_manuals(query: str, equipment_id: str = "") -> list[dict]:
    from llama_index.core.vector_stores.types import VectorStoreQuery, VectorStoreQueryMode

    store, embedding = manual_index()
    results = store.query(
        VectorStoreQuery(
            query_str=query,
            query_embedding=embedding.get_query_embedding(query),
            similarity_top_k=3,
            mode=VectorStoreQueryMode.HYBRID,
            alpha=0.7,
        ),
        filter={"equipment_id": {"$eq": equipment_id}} if equipment_id else {},
        include_values=False,
        _request_timeout=15,
    )
    return [
        {"file": node.metadata["file_name"], "page": node.metadata["page_number"], "text": node.text}
        for node in (results.nodes or [])
    ]


if __name__ == "__main__":
    load_dotenv(DATA_DIR.parent / ".env")
    ingest_factory_manuals()
