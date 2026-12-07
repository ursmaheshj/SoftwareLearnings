"""Content length based splitter"""
from langchain_text_splitters import CharacterTextSplitter
from langchain_pymupdf4llm import PyMuPDF4LLMLoader

#----------------Text splitter--------------------
# text = """
# LangChain is a framework for building applications
# using Large Language Models.

# It provides tools for document loading,
# text splitting, embeddings and retrieval.
# """
# splitter = CharacterTextSplitter(
#     separator=' ',
#     chunk_size=50,
#     chunk_overlap=0  #10-20% overlap is good for better RAG applications
# )
# chunks = splitter.split_text(text=text)

# for i,chunk in enumerate(chunks):
#     print(i,"--",chunk)

#------------------Text splitter(doc splitter) with doc loader-------------

splitter = CharacterTextSplitter(
    separator=' ',
    chunk_size=50,
    chunk_overlap=0
)

loader = loader = PyMuPDF4LLMLoader(
    file_path="../8_docloaders/dir/resume.pdf",
    mode="single",            # or "page" for one Document per page
    pages_delimiter="\n\f",
)

docs = loader.load()
print(docs[0])
chunks = splitter.split_documents(docs)
print(chunks[0])