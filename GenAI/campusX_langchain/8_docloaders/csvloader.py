import csv
from langchain_core.documents import Document
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.document_loaders import BaseLoader
from typing import Iterator

# Custom CSV loader -----------------------
class CsvRowLoader(BaseLoader):
    """One Document per row, written as 'column: value' lines."""

    def __init__(self, path: str):
        self.path = path

    def lazy_load(self) -> Iterator[Document]:
        with open(self.path, newline="", encoding="utf-8") as f:
            for i, row in enumerate(csv.DictReader(f)):
                text = "\n".join(f"{k}: {v}" for k, v in row.items())
                yield Document(page_content=text, metadata={"source": self.path, "row": i})


chat_model = ChatOpenAI(
    base_url="http://localhost:8080/v1",
    api_key="NA",
    model="bartowski/Meta-Llama-3.1-8B-Instruct-GGUF:Q4_K_M"
)

prompt = PromptTemplate(
    template="Answer question {que} based on details {data}, Note:do not include random arbitrary data",
    input_variables=['que','data']
)

strparser = StrOutputParser()

docs = CsvRowLoader("dir/kb.csv").load()
docs_content_list = [doc.page_content for doc in docs]

chain = prompt | chat_model | strparser

result = chain.invoke({'que':'What is the speed of ssd storage','data':docs_content_list})

print(result)