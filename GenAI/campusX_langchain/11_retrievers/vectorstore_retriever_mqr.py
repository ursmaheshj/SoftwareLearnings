from langchain_openai import OpenAIEmbeddings,ChatOpenAI
from langchain_chroma import Chroma
from langchain_core.documents import Document
#==========================================
# MultiQueryRetriever is moved from langchain 2.0 and is
# considered legacy code so we will create our own MQR
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda

query_prompt = ChatPromptTemplate.from_template("""
        You are an expert search query generator. Generate {k} different search queries for the following user question. Preserve the original intent.
        Question: {question}
        Return only the queries, one per line.
        """)

def multiQueryGenerator(query,llm,k):
    query_generator = query_prompt | llm | StrOutputParser()
    result = query_generator.invoke({'question':query,'k':k})
    result_queries = [q.strip('- ').strip() for q in result.splitlines() if q.strip()]
    print(result_queries)
    return result_queries

def multiQueryRetriever(query=None,retriever=None,llm=None,k=3):
    if not query or not llm or not retriever:
        raise Exception('Required param query or llm missing...')
    queries = multiQueryGenerator(query=query,llm=llm,k=k)
    results = retriever.batch(queries)
    unique_results = {}
    for docs in results:
        for doc in docs:
            key = (doc.metadata.get("source"),
                   doc.page_content)
            unique_results[key]=doc
    return list(unique_results.values())

custom_mqr = RunnableLambda(lambda inputs: multiQueryRetriever(
    query=inputs["query"],
    retriever=inputs["retriever"],
    llm=inputs["llm"]
))

#==========================================
embedding_model = OpenAIEmbeddings(
    base_url="http://localhost:8080/v1",
    api_key="not-needed",  # Required by the OpenAI client, ignored by llama-server
    model="Qwen/Qwen3-Embedding-0.6B-GGUF:Q8_0",   # Optional: llama-server uses whichever model is loaded
    dimensions=32
)

chat_model = ChatOpenAI(
    base_url="http://localhost:8080/v1",
    api_key="NA",
    model="bartowski/Meta-Llama-3.1-8B-Instruct-GGUF:Q4_K_M"
)

documents = [
        Document(page_content="Regular walking boosts heart health and can reduce symptoms of depression.", metadata={"source": "H1"}),
        Document(page_content="Consuming leafy greens and fruits helps detox the body and improve longevity.", metadata={"source": "H2"}),
        Document(page_content="Deep sleep is crucial for cellular repair and emotional regulation.", metadata={"source": "H3"}),
        Document(page_content="Mindfulness and controlled breathing lower cortisol and improve mental clarity.", metadata={"source": "H4"}),
        Document(page_content="Drinking sufficient water throughout the day helps maintain metabolism and energy.", metadata={"source": "H5"}),
        Document(page_content="The solar energy system in modern homes helps balance electricity demand.", metadata={"source": "I1"}),
        Document(page_content="Python balances readability with power, making it a popular system design language.", metadata={"source": "I2"}),
        Document(page_content="Photosynthesis enables plants to produce energy by converting sunlight.", metadata={"source": "I3"}),
        Document(page_content="The 2022 FIFA World Cup was held in Qatar and drew global energy and excitement.", metadata={"source": "I4"}),
        Document(page_content="Black holes bend spacetime and store immense gravitational energy.", metadata={"source": "I5"}),
        ]

vectorstore = Chroma.from_documents(
    documents=documents,
    embedding=embedding_model,
    collection_name='mqr_vector_retriever'
)

similarity_retriever = vectorstore.as_retriever(search_kwargs={"k":3})

query = "How to retrieve energy levels and maintain balance"

similarity_results = similarity_retriever.invoke(query)
mqr_results = custom_mqr.invoke(
                {'query':query,
                'llm':chat_model,
                'retriever':vectorstore.as_retriever(search_kwargs={'k':3}),
                'k':3
                })

for i, doc in enumerate(similarity_results):
    print(f"\n------SimilarityResults {i+1}-------")
    print(f"{doc.page_content}")
print("==============")
for i, doc in enumerate(mqr_results):
    print(f"\n------MQRResults {i+1}-------")
    print(f"{doc.page_content}")