"""content structure based splitter"""
from langchain_text_splitters import RecursiveCharacterTextSplitter

text = """
LangChain is a framework for building applications
using Large Language Models.

It provides tools for document loading,
text splitting, embeddings and retrieval.
"""

recsplitter = RecursiveCharacterTextSplitter(
    chunk_size = 50,
    chunk_overlap = 5    
)

chunks = recsplitter.split_text(text)

for i,chunk in enumerate(chunks):
    print(i,"--",chunk)