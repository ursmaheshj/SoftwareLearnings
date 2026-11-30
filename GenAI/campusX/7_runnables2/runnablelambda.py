from langchain_core.runnables import RunnableLambda,RunnablePassthrough,RunnableParallel,RunnableSequence
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

chat_model = ChatOpenAI(
    base_url="http://localhost:8080/v1",
    api_key="NA",
    model="bartowski/Meta-Llama-3.1-8B-Instruct-GGUF:Q4_K_M"
)

def word_counter(text):
    return len(text.split())

promptjoke = PromptTemplate(
    template="Write a joke on topic: {topic}",
    input_variables=['topic']
)
    
strparser = StrOutputParser()

sequential_joke_gen_chain = RunnableSequence(promptjoke,chat_model,strparser)
parallel_word_counter_chain = RunnableParallel(
    {
        'joke':RunnablePassthrough(),
        'word_count':RunnableLambda(word_counter)
        # 'word_count':RunnableLambda(lambda x: len(x.split()))
    }
)
lambda_final_chain = RunnableSequence(sequential_joke_gen_chain,parallel_word_counter_chain)
result = lambda_final_chain.invoke({'topic':'cricket'})

print(result)