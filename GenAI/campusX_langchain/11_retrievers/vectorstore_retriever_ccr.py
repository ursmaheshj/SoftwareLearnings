from langchain_core.documents import Document
from langchain_openai import ChatOpenAI,OpenAIEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_chroma import Chroma
from langchain_core.runnables import RunnableLambda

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

#==========================================
# ContextualCompressionRetriever is moved to langchain-classic but 
# considered a legacy code so we will create our own CCR
compression_prompt = ChatPromptTemplate.from_template("""Extract only the information related to query:{query} from below document" \
    document: {document}
    Return only relevant information nothing else, if nothing found return 'IRRELEVANT'.
    """)
compression_chain = compression_prompt | chat_model | StrOutputParser()

def compression_function(query):
    documents = base_retriever.invoke(query)
    compressed_docs = []
    for doc in documents:
        compressed_text = compression_chain.invoke({
            "query":query,
            "document":doc.page_content
        })
        if compressed_text.strip()=="IRRELEVANT":
            print(doc.page_content)
            continue
        compressed_docs.append(Document(
            page_content=compressed_text,
            metadata=doc.metadata
        ))
    return compressed_docs

contextualCompressionRetriever = RunnableLambda(compression_function)
#==========================================
documents = [
        Document(page_content=(
        """The Grand Canyon is one of the most visited natural wonders in the world.
        Photosynthesis is the process by which green plants convert sunlight into energy.
        Milllions of tourists travel to see it every year. The rocks date back millions of years."""
        ), metadata={"source": "Doc1"}),
        Document(page_content=(
        """In medieval Europe, castles were built primarily for defense.
        The chlorophyll in plant cells captures sunlight during photosynthesis.
        Knights wore armor made of metal. Siege weapons were often used to breach castle walls."""
        ), metadata={"source": "Doc2"}),
        Document(page_content=(
        """Basketball was invented by Dr. James Naismith in the late 19th century.
        It was originally played with a soccer ball and peach baskets. NBA is now a global league."""
        ), metadata={"source": "Doc3"}),
        Document(page_content=(
        """The history of cinema began in the late 1800s. Silent films were the earliest form.
        Thomas Edison was among the pioneers. Photosynthesis does not occur in animal cells.
        Modern filmmaking involves complex CGI and sound design."""
        ), metadata={"source": "Doc4"})
        ]

vectorstore = Chroma.from_documents(
    documents=documents,
    embedding=embedding_model,
    collection_name='ccr_vector_retriever'
)

base_retriever = vectorstore.as_retriever(search_kwargs={"k":3})

query = "What is photosynthesis?"
results  = contextualCompressionRetriever.invoke(query)

for i, doc in enumerate(results):
    print(f"\n------Results {i+1}-------")
    print(f"{doc.page_content}")