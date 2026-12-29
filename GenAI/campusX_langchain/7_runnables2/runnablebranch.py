from langchain_core.runnables import RunnableBranch,RunnableLambda,RunnablePassthrough,RunnableSequence
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

chat_model = ChatOpenAI(
    base_url="http://localhost:8080/v1",
    api_key="NA",
    model="bartowski/Meta-Llama-3.1-8B-Instruct-GGUF:Q4_K_M"
)

def word_counter(text):
    return len(text.split())>500

promptreport = PromptTemplate(
    template="Write a report on topic: {topic}",
    input_variables=['topic']
)

promptsummary = PromptTemplate(
    template="write a post on topic: {topic}",
    input_variables=['topic']
)

strparser = StrOutputParser()

generate_report_chain = RunnableSequence(promptreport,chat_model,strparser)
generate_summary_chain = RunnableSequence(promptsummary,chat_model,strparser)
branch_runnable_chain = RunnableBranch(
    (RunnableLambda(word_counter),generate_summary_chain),
    RunnablePassthrough()
)
final_chain = RunnableSequence(generate_summary_chain,branch_runnable_chain)
result = final_chain.invoke({'topic':'cricket'})

print(result)