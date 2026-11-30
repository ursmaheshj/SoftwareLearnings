from langchain_core.runnables import RunnablePassthrough,RunnableParallel,RunnableSequence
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

sequential_joke_gen_chain = RunnableSequence(promptjoke,chat_model,strparser)
parallel_explanation_chain = RunnableParallel(
    {
        'joke':RunnablePassthrough(),
        'explanation':RunnableSequence(promptexplain,chat_model,strparser)
    }
)
passthrough_final_chain = RunnableSequence(sequential_joke_gen_chain,parallel_explanation_chain)
result = passthrough_final_chain.invoke({'topic':'politics'})

print(result)