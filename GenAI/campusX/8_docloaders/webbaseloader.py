import requests
from bs4 import BeautifulSoup
from langchain_core.documents import Document

def load_url(url: str, headers: dict | None = None) -> Document:
    resp = requests.get(url, headers=headers or {}, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Remove noise
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()

    return Document(
        page_content=soup.get_text(separator="\n", strip=True),
        metadata={
            "source": url,
            "title": soup.title.string if soup.title else "",
        },
    )

# Single URL
doc = load_url("https://python.langchain.com/docs/introduction/")
print(doc.page_content[:200])
print(doc.metadata)

# Multiple URLs
urls = [
    "https://ursmaheshj.github.io",
    "https://python.langchain.com/docs/concepts/",
]
docs = [load_url(u) for u in urls]
print(f"Loaded {len(docs)} documents")   
for doc in docs:
    print(doc.page_content[:20])
    print(doc.metadata)