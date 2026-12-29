from langchain_core.runnables import RunnableSequence
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

chat_model = ChatOpenAI(
    base_url="http://localhost:8080/v1",
    api_key="NA",
    model="bartowski/Meta-Llama-3.1-8B-Instruct-GGUF:Q4_K_M"
)

promptjoke = PromptTemplate(
    template="Write a joke on topic: {topic}",
    input_variables=['topic']
)

promptexplain = PromptTemplate(
    template="explain below joke: {joke}",
    input_variables=['joke']
)

strparser = StrOutputParser()

sequentialrunnable = RunnableSequence(promptjoke,chat_model,strparser,promptexplain,chat_model,strparser)

result = sequentialrunnable.invoke({'topic':'politics'})

print(result)