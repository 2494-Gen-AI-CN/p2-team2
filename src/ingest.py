import yaml 

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_aws import BedrockEmbeddings
from langchain_chroma import Chroma

from src.config import AWS_PROFILE, REGION, EMBED_MODEL_ID, CHROMA_DIR, COLLECTION_NAME, DOCS_DIR

REQUIRED_FIELDS = ("doc_id", "title", "category", "audience")

def load_documents():
    """Load policy documents"""

    documents = []

    for file_path in sorted(DOCS_DIR.glob("*.md")):
        content = file_path.read_text(encoding="utf-8")

        # Extract YAML frontmatter
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) < 3 or parts[0].strip():
                raise ValueError(f"{file_path.name}: missing YAML header")

            metadata = {k: str(v) for k, v in yaml.safe_load(parts[1]).items()}

            missing = [f for f in REQUIRED_FIELDS if f not in metadata]
            if missing:
                raise ValueError(f"{file_path.name}: missing fields {missing}")

            metadata["source"] = file_path.name

            document = Document(
                page_content=parts[2].strip(),
                metadata=metadata
            )

            documents.append(document)

    return documents

def split_documents(documents):
    """Split into chunks of at most 500 characters"""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        add_start_index=True,
        separators=["\n# ", "\n## ", "\n### ", "\n\n", "\n", " ", ""]
    )

    chunks = splitter.split_documents(documents)

    return chunks

def create_embeddings():
    """Initialize Amazon Bedrock embedding model """

    embeddings = BedrockEmbeddings(
        model_id=EMBED_MODEL_ID,
        region_name=REGION, 
        credentials_profile_name=AWS_PROFILE
    )

    return embeddings


def store_documents(chunks, embeddings):
    """Storing chunks in Chroma"""
    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(CHROMA_DIR)
    )
    # remove stale chunks
    vector_store.reset_collection()

    chunk_counts = {}
    ids = []

    for chunk in chunks:
        doc_id = chunk.metadata["doc_id"]
        chunk_index = chunk_counts.get(doc_id, 0)

        ids.append(f"{doc_id}--{chunk_index}")
        chunk_counts[doc_id] = chunk_index + 1

    vector_store.add_documents(documents=chunks, ids=ids)

    return vector_store

def main():
    print("Loading documents...")
    documents = load_documents()
    print(f"Loaded {len(documents)} documents")

    print("Splitting documents...")
    chunks = split_documents(documents)
    print(f"Created {len(chunks)} chunks")

    print("Initializing embeddings...")
    embeddings = create_embeddings()

    print("Storing documents in ChromaDB...")
    vector_store = store_documents(chunks, embeddings)

    stored = len(vector_store.get()["ids"])
    print(f"Ingestion completed. Collection holds {stored} chunks.")

if __name__ == "__main__":
    main()
