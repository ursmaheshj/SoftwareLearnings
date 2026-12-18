# writing custom wikipedia retriever as langchain_community is sunset
from langchain_core.documents import Document
import wikipedia

def wikipedia_retriever(query,top_k_results=1):
    search_results = wikipedia.search(query,top_k_results)
    documents = []
    for title in search_results:
        page = wikipedia.page(title,auto_suggest=True)
        documents.append(Document(
            page_content=page.content[:200],
            metadata = {
                'title':page.title,
                'source_url':page.url,
                # 'categories':page.categories #gets too much lenth
            }
        ))
    return documents

query = "Geopolitical history of india and pakistan from perspective of chinese"
documents = wikipedia_retriever(query,3)

print(documents)