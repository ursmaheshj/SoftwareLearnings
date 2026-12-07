"""splits content based on semantic meaning but it is deprecated and not used in current versions need to build our own custom semantic splitter"""
from langchain_experimental.text_splitter import SemanticChunker
from langchain_openai import OpenAIEmbeddings

embedding_model = OpenAIEmbeddings(
    base_url="http://localhost:8080/v1",
    api_key="not-needed",  # Required by the OpenAI client, ignored by llama-server
    model="Qwen/Qwen3-Embedding-0.6B-GGUF:Q8_0",   # Optional: llama-server uses whichever model is loaded
    dimensions=32
)

text = """
Python is a popular programming language.
It is widely used for machine learning and web development.

Machine learning is a subset of artificial intelligence.
It enables computers to learn patterns from data.

Apples are good for health, as they are recommended by doctors

LangChain is a framework for building LLM applications.
It provides tools for document loading, embeddings and retrieval.
"""


# Initialize semantic splitter
splitter = SemanticChunker(
    embedding_model,
    breakpoint_threshold_type="percentile"
)

# Split text
chunks = splitter.create_documents([text])

# Display chunks
for i, chunk in enumerate(chunks):
    print(f"\n--- Chunk {i+1} ---")
    print(chunk.page_content)