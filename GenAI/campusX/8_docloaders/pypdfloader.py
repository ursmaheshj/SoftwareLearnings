from langchain_docling import DoclingLoader
from langchain_pymupdf4llm import PyMuPDF4LLMLoader

# loader = DoclingLoader('resume.pdf')
loader = loader = PyMuPDF4LLMLoader(
    file_path="dir/resume.pdf",
    mode="single",            # or "page" for one Document per page
    pages_delimiter="\n\f",
)
# docs = loader.load() #returns list of documents objects
docs = loader.lazy_load() #returns generator of documents objects
                          #lazy loading helps incase of many documents to save memory and optimize performance to retrieve 
                          #document which are needed in current context.

# print(docs)
print(docs[0].metadata)
