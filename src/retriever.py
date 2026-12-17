from langchain_chroma import Chroma
from src.ingest import create_embeddings

from src.config import CHROMA_DIR, COLLECTION_NAME


def open_vector_store():
    """Connect to the existing ChromaDB collection."""

    embeddings = create_embeddings()

    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(CHROMA_DIR)
    )

    return vector_store


def make_retriever(k=3):
    """Create a retriever that returns the k most relevant chunks."""

    vector_store = open_vector_store()

    return vector_store.as_retriever(
        search_kwargs={"k": k}
    )


def retrieve_documents(question, retriever):
    """Retrieve relevant policy chunks for a user's question."""

    documents = retriever.invoke(question)

    return documents


def format_results(documents):
    """Extract policy text and source document IDs."""

    context = "\n\n".join(
        doc.page_content for doc in documents
    )

    sources = list(dict.fromkeys(
        doc.metadata["doc_id"] for doc in documents
    ))

    return {
        "context": context,
        "sources": sources
    }


if __name__ == "__main__":
    retriever = make_retriever(k=3)

    question = "WHat is 2+2"

    documents = retrieve_documents(question, retriever)

    results = format_results(documents)

    print("CONTEXT:")
    print(results["context"])

    print("\nSOURCES:")
    print(results["sources"])
