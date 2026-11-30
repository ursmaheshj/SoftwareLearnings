from langchain_core.runnables import RunnableParallel,RunnableSequence
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

chat_model = ChatOpenAI(
    base_url="http://localhost:8080/v1",
    api_key="NA",
    model="bartowski/Meta-Llama-3.1-8B-Instruct-GGUF:Q4_K_M"
)

prompttweet = PromptTemplate(
    template="Write a tweet on topic: {topic}",
    input_variables=['topic']
)

promptpost = PromptTemplate(
    template="write a post on topic: {topic}",
    input_variables=['topic']
)

strparser = StrOutputParser()

parallelrunnable = RunnableParallel(
    {
        'tweet': RunnableSequence(prompttweet,chat_model,strparser),
        'post': RunnableSequence(promptpost,chat_model,strparser)
    }
)
result = parallelrunnable.invoke({'topic':'politics'})

print(result)