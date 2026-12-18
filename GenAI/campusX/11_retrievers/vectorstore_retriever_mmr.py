#MMR: Maximum Marginal Relevance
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
        Document(page_content="LangChain makes it easy to work with LLMs."),
        Document(page_content="LangChain is used to build LLM based applications."),
        Document(page_content="Chroma is used to store and search document embeddings."),
        Document(page_content="Embeddings are vector representations of text."),
        Document(page_content="MMR helps you get diverse results when doing similarity search."),
        Document(page_content="LangChain supports Chroma, FAISS, Pinecone, and more."),
        ]

vectorstore = Chroma.from_documents(
    documents=documents,
    embedding=embedding_model,
    collection_name='mmr_vector_retriever'
)

retriever = vectorstore.as_retriever(
    search_type = 'mmr',  #This enabled MMR search
    search_kwargs={"k":3, "lambda_mult":0.5}  # k=top results, lambda_mult=relevance-diversity balance
)

query = "What is Langchain?"

results = retriever.invoke(query)

for i, doc in enumerate(results):
    print(f"\n------Results {i+1}-------")
    print(f"{doc.page_content}")