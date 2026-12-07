from langchain_core.documents import Document
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

chat_model = ChatOpenAI(
    base_url="http://localhost:8080/v1",
    api_key="NA",
    model="bartowski/Meta-Llama-3.1-8B-Instruct-GGUF:Q4_K_M"
)

with open('dir/knowledge.txt',"r",encoding='utf-8') as file:
    content = file.read()

docs = [Document(page_content=content, metadata={"source": "knowledge.txt"})]

prompt = PromptTemplate(
    template="write a short summary on: {data}",
    input_variables=['data']
)

parser = StrOutputParser()

chain = prompt | chat_model | parser

result = chain.invoke({'data':docs[0].page_content})

print(result)