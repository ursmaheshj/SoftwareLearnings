from pathlib import Path
from langchain_core.documents import Document
from langchain_pymupdf4llm import PyMuPDF4LLMLoader
from datetime import datetime

all_docs: list[Document] = []

for path in Path("dir/").rglob("*"):
    if path.suffix.lower() == ".pdf":
        loader = PyMuPDF4LLMLoader(file_path=str(path), mode="page")
        all_docs.extend(loader.load())
    elif path.suffix.lower() in (".txt", ".md"):
         all_docs.append(Document(
            page_content=path.read_text(encoding="utf-8"),
            metadata={
                "source": str(path),
                "file_size": path.stat().st_size,
                "modified": datetime.fromtimestamp(path.stat().st_mtime).isoformat(),
                "extension": path.suffix,
            },
        ))

print(f"Total: {len(all_docs)} documents")   
for i in all_docs:
    print(i.metadata)