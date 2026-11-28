from pathlib import Path
import chromadb

BASE_DIR = Path(__file__).parent
DOCS_DIR = BASE_DIR / "docs"
DB_DIR = BASE_DIR / "chroma_db"

# The vector database, saved to disk in the chroma_db folder
chroma = chromadb.PersistentClient(path=str(DB_DIR))
collection = chroma.get_or_create_collection("company_docs")


def load_docs():
    """Read every .txt file in docs/, split it into chunks, and store them in Chroma."""
    ids, texts, metadatas = [], [], []

    for file in sorted(DOCS_DIR.glob("*.txt")):
        lines = [line.strip() for line in file.read_text(encoding="utf-8").splitlines() if line.strip()]
        title = lines[0]  # e.g. "Nimbus Labs - Leave Policy"

        # Each line becomes one chunk, with the document title added for context
        for i, line in enumerate(lines[1:], start=1):
            ids.append(f"{file.stem}-{i}")
            texts.append(f"{title}: {line}")
            metadatas.append({"source": file.name})

    collection.upsert(ids=ids, documents=texts, metadatas=metadatas)
    return len(texts)


def search_docs(query, k=3):
    """Find the k chunks most relevant to the query, with their source file."""
    if collection.count() == 0:
        load_docs()

    results = collection.query(query_texts=[query], n_results=k)

    found = []
    for text, meta in zip(results["documents"][0], results["metadatas"][0]):
        found.append(f"[{meta['source']}] {text}")
    return "\n".join(found)


if __name__ == "__main__":
    count = load_docs()
    print(f"✅ Loaded {count} chunks into Chroma")