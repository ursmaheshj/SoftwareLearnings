from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document

embedding_model = OpenAIEmbeddings(
    base_url="http://localhost:8080/v1",
    api_key="not-needed",  # Required by the OpenAI client, ignored by llama-server
    model="Qwen/Qwen3-Embedding-0.6B-GGUF:Q8_0",   # Optional: llama-server uses whichever model is loaded
    dimensions=32
)

documents = [
            Document(page_content="LangChain helps developers build LLM applications easily."),
            Document(page_content="Chroma is a vector database optimized for LLM-based search."),
            Document(page_content="Embeddings convert text into high-dimensional vectors."),
            Document(page_content="OpenAI provides powerful embedding models."),
            ]

vectorstore = Chroma.from_documents(
    documents=documents,
    embedding=embedding_model,
    collection_name='retriever_example'
)

retriever = vectorstore.as_retriever(search_kwargs={"k":2})

query = "What is OpenAI?"

results = retriever.invoke(query)

for i, doc in enumerate(results):
    print(f"\n------Results {i+1}-------")
    print(f"{doc.page_content}")