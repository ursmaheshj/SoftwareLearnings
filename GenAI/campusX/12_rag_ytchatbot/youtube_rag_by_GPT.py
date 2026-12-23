
import re
import os
import hashlib
from bisect import bisect_right
from collections import defaultdict
import numpy as np

from youtube_transcript_api import (
    YouTubeTranscriptApi,
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
)

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.embeddings import Embeddings
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma

from rank_bm25 import BM25Okapi


# ============================================================
# 1. CONFIGURATION
# ============================================================

LLM_BASE_URL = "http://localhost:8080/v1"
API_KEY = "not-needed"

EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B-GGUF:Q8_0"
CHAT_MODEL = "bartowski/Meta-Llama-3.1-8B-Instruct-GGUF:Q4_K_M"

CHROMA_DIRECTORY = "./chroma_db"
COLLECTION_NAME = "youtube_transcripts"

CHUNK_SIZE = 2500
CHUNK_OVERLAP = 400

VECTOR_TOP_K = 20
BM25_TOP_K = 20
VECTOR_FETCH_K = 40

FINAL_CONTEXT_CHUNKS = 6
MAX_CONTEXT_CHARACTERS = 15000

# Query generation settings
ENABLE_MULTI_QUERY = True
NUMBER_OF_QUERY_REWRITES = 3

# RRF settings
RRF_K = 60

# Neighbor expansion
ENABLE_NEIGHBOR_EXPANSION = True

# Recreate a video's documents when ingesting it again.
REINGEST_VIDEO = True


# ============================================================
# 2. INITIALIZE MODELS
# ============================================================

base_embeddings = OpenAIEmbeddings(
    base_url=LLM_BASE_URL,
    api_key=API_KEY,
    model=EMBEDDING_MODEL,
    # Qwen3-Embedding-0.6B native dimension is 1024.
    # Leave dimensions unset to use the model's native output.
    check_embedding_ctx_length=False,
)

chat_model = ChatOpenAI(
    base_url=LLM_BASE_URL,
    api_key=API_KEY,
    model=CHAT_MODEL,
    temperature=0.2,
    max_retries=2,
)


# ============================================================
# 3. QUERY-INSTRUCTION EMBEDDING WRAPPER
# ============================================================

class QwenRetrievalEmbeddings(Embeddings):
    """
    Uses the same underlying model for documents and queries.

    Documents are embedded normally.
    Queries receive Qwen's retrieval instruction.
    """

    def __init__(self, base_model):
        self.base_model = base_model

        self.instruction = (
            "Given a question about a YouTube video, "
            "retrieve transcript passages that contain "
            "information relevant to answering the question."
        )

    def embed_documents(self, texts):
        return self.base_model.embed_documents(texts)

    def embed_query(self, text):
        instructed_query = (
            f"Instruct: {self.instruction}\n"
            f"Query: {text}"
        )

        return self.base_model.embed_query(instructed_query)


embedding_model = QwenRetrievalEmbeddings(base_embeddings)


# ============================================================
# 4. YOUTUBE TRANSCRIPT EXTRACTION
# ============================================================

def get_yt_transcript(video_id):
    """
    Fetch transcript entries while preserving timestamps.

    Returns:
        List of dictionaries:
        [
            {
                "start": float,
                "duration": float,
                "text": str
            }
        ]
    """

    youtube_api = YouTubeTranscriptApi()

    try:
        fetched = youtube_api.fetch(
            video_id,
            languages=["en"]
        )

        return fetched.to_raw_data()

    except NoTranscriptFound:

        print("English transcript not found. Checking alternatives.")

        try:
            available = youtube_api.list(video_id)

            # Prefer English generated or manually created
            # transcripts, then fall back to another language.
            transcript = None

            try:
                transcript = available.find_transcript(["en"])
            except NoTranscriptFound:
                transcript = next(iter(available), None)

            if transcript is None:
                raise ValueError("No transcript available.")

            fetched = transcript.fetch()

            return fetched.to_raw_data()

        except Exception as e:
            raise RuntimeError(
                f"Could not fetch an alternative transcript: {e}"
            )

    except TranscriptsDisabled:
        raise RuntimeError(
            "Transcripts are disabled for this video."
        )

    except VideoUnavailable:
        raise RuntimeError(
            "The YouTube video is unavailable."
        )

    except Exception as e:
        raise RuntimeError(
            f"Transcript extraction failed: {e}"
        )


# ============================================================
# 5. TRANSCRIPT PREPROCESSING
# ============================================================

def clean_transcript_entries(entries):
    """
    Clean transcript entries and remove empty/repeated captions.

    Keeps original timestamps.
    """

    cleaned = []
    seen = set()

    for entry in entries:

        text = entry.get("text", "")

        # Remove HTML tags.
        text = re.sub(r"<[^>]+>", "", text)

        # Normalize whitespace.
        text = re.sub(r"\s+", " ", text).strip()

        if not text:
            continue

        # Remove consecutive duplicate captions.
        normalized = text.lower()

        if normalized == seen:
            continue

        seen = normalized

        start = float(entry.get("start", 0))
        duration = float(entry.get("duration", 0))

        cleaned.append({
            "start": start,
            "duration": duration,
            "end": start + duration,
            "text": text
        })

    return cleaned


def reconstruct_transcript(entries):
    """
    Combine small YouTube caption fragments into continuous text.

    Also creates character-to-timestamp mappings.
    """

    transcript_parts = []
    segment_offsets = []

    current_position = 0

    for entry in entries:

        text = entry["text"]

        segment_offsets.append({
            "char_start": current_position,
            "char_end": current_position + len(text),
            "start": entry["start"],
            "end": entry["end"]
        })

        transcript_parts.append(text)

        current_position += len(text) + 1

    full_text = " ".join(transcript_parts)

    return full_text, segment_offsets


def get_timestamp_for_character(position, offsets):
    """
    Find the transcript timestamp corresponding to a character.
    """

    starts = [item["char_start"] for item in offsets]

    index = bisect_right(starts, position) - 1

    if index < 0:
        return 0.0

    return offsets[index]["start"]


def get_end_timestamp_for_character(position, offsets):
    starts = [item["char_start"] for item in offsets]

    index = bisect_right(starts, position) - 1

    if index < 0:
        return 0.0

    return offsets[index]["end"]


# ============================================================
# 6. SEMANTIC-AWARE RECURSIVE CHUNKING
# ============================================================

def create_transcript_chunks(
    transcript,
    segment_offsets,
    video_id,
    video_title
):
    """
    Recursive splitting with sentence/paragraph-aware separators.

    Uses character offsets to restore approximate timestamps.
    """

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=[
            "\n\n",
            "\n",
            ". ",
            "? ",
            "! ",
            " ",
            ""
        ],
        add_start_index=True,
        strip_whitespace=True
    )

    documents = splitter.create_documents(
        texts=[transcript],
        metadatas=[{
            "video_id": video_id,
            "video_title": video_title
        }]
    )

    for index, doc in enumerate(documents):

        char_start = doc.metadata.get(
            "start_index", 0
        )

        char_end = char_start + len(doc.page_content)

        start_time = get_timestamp_for_character(
            char_start,
            segment_offsets
        )

        end_time = get_end_timestamp_for_character(
            char_end,
            segment_offsets
        )

        doc.metadata.update({
            "video_id": video_id,
            "video_title": video_title,
            "chunk_id": index,
            "start_time": float(start_time),
            "end_time": float(max(start_time, end_time))
        })

    return documents


# ============================================================
# 7. CHROMA VECTOR DATABASE
# ============================================================

def get_vectorstore():

    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embedding_model,
        persist_directory=CHROMA_DIRECTORY,
        collection_metadata={
            "hnsw:space": "cosine"
        }
    )


def ingest_video(video_id, video_title="YouTube Video"):

    print("\nFetching YouTube transcript...")

    raw_entries = get_yt_transcript(video_id)

    entries = clean_transcript_entries(raw_entries)

    if not entries:
        raise ValueError("Transcript is empty.")

    transcript, offsets = reconstruct_transcript(entries)

    print(f"Transcript characters: {len(transcript)}")

    print("\nCreating transcript chunks...")

    documents = create_transcript_chunks(
        transcript=transcript,
        segment_offsets=offsets,
        video_id=video_id,
        video_title=video_title
    )

    print(f"Created {len(documents)} chunks.")

    vectorstore = get_vectorstore()

    # Remove old chunks for this video before re-ingestion.
    if REINGEST_VIDEO:

        existing = vectorstore.get(
            where={"video_id": video_id},
            include=[]
        )

        old_ids = existing.get("ids", [])

        if old_ids:
            vectorstore.delete(ids=old_ids)
            print(f"Removed {len(old_ids)} old chunks.")

    # Deterministic IDs avoid accidental duplicates.
    document_ids = [
        f"{video_id}_{doc.metadata['chunk_id']}"
        for doc in documents
    ]

    vectorstore.add_documents(
        documents=documents,
        ids=document_ids
    )

    print("Video successfully indexed in Chroma.")

    return vectorstore, documents


# ============================================================
# 8. BM25 KEYWORD RETRIEVAL
# ============================================================

def tokenize(text):
    """
    Basic tokenizer for technical and conversational text.
    """

    return re.findall(
        r"[a-zA-Z0-9_]+",
        text.lower()
    )


class BM25Retriever:

    def __init__(self, documents):

        self.documents = documents

        tokenized_docs = [
            tokenize(doc.page_content)
            for doc in documents
        ]

        self.bm25 = BM25Okapi(tokenized_docs)

    def search(self, query, k=20):

        if not self.documents:
            return []

        tokens = tokenize(query)

        scores = self.bm25.get_scores(tokens)

        ranked_indices = np.argsort(scores)[::-1]

        results = []

        for index in ranked_indices[:k]:

            # Ignore documents with zero keyword relevance.
            if scores[index] <= 0:
                continue

            results.append(self.documents[index])

        return results


# ============================================================
# 9. MULTI-QUERY TRANSFORMATION
# ============================================================

QUERY_REWRITE_PROMPT = ChatPromptTemplate.from_template(
    """
You are a search-query optimization assistant.

Generate {number} alternative search queries for the
following question about a YouTube video transcript.

Requirements:
- Preserve the original meaning.
- Use alternative terminology and relevant technical terms.
- Include possible synonyms.
- Do not invent facts about the video.
- Each query must be on a separate line.
- Do not include explanations or numbering.

Original question:
{question}
"""
)


def generate_queries(question):

    queries = [question]

    if not ENABLE_MULTI_QUERY:
        return queries

    try:

        chain = (
            QUERY_REWRITE_PROMPT
            | chat_model
            | StrOutputParser()
        )

        response = chain.invoke({
            "question": question,
            "number": NUMBER_OF_QUERY_REWRITES
        })

        rewritten = [
            line.strip().lstrip("-*0123456789. ").strip()
            for line in response.splitlines()
            if line.strip()
        ]

        for query in rewritten:

            if query and query.lower() not in {
                q.lower() for q in queries
            }:
                queries.append(query)

        print(f"\nGenerated {len(queries)} search queries.")

    except Exception as e:

        print(f"Query rewriting failed: {e}")
        print("Continuing with original question.")

    return queries


# ============================================================
# 10. HYBRID RETRIEVAL
# ============================================================

def reciprocal_rank_fusion(
    result_lists,
    k=RRF_K
):
    """
    Merge multiple ranked result lists using RRF.

    Each document is identified by its video and chunk ID.
    """

    fused_scores = defaultdict(float)
    documents = {}

    for result_list in result_lists:

        for rank, doc in enumerate(result_list, start=1):

            key = (
                doc.metadata["video_id"],
                doc.metadata["chunk_id"]
            )

            fused_scores[key] += 1.0 / (k + rank)

            documents[key] = doc

    ranked = sorted(
        fused_scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    return [
        (documents[key], score)
        for key, score in ranked
    ]


def hybrid_retrieve(
    question,
    vectorstore,
    bm25_retriever
):

    queries = generate_queries(question)

    all_ranked_lists = []

    for query in queries:

        print(f"Searching: {query}")

        # --------------------------------------------
        # Vector retrieval using MMR
        # --------------------------------------------

        vector_results = vectorstore.max_marginal_relevance_search(
            query=query,
            k=VECTOR_TOP_K,
            fetch_k=VECTOR_FETCH_K,
            lambda_mult=0.7
        )

        # --------------------------------------------
        # Keyword retrieval using BM25
        # --------------------------------------------

        keyword_results = bm25_retriever.search(
            query=query,
            k=BM25_TOP_K
        )

        all_ranked_lists.append(vector_results)
        all_ranked_lists.append(keyword_results)

    # --------------------------------------------
    # Combine all retrieval results
    # --------------------------------------------

    fused_results = reciprocal_rank_fusion(
        all_ranked_lists
    )

    return fused_results


# ============================================================
# 11. NEIGHBOR CHUNK EXPANSION
# ============================================================

def expand_neighbor_chunks(
    ranked_results,
    all_documents,
    max_chunks=FINAL_CONTEXT_CHUNKS
):
    """
    Add preceding/following chunks to selected results.

    This helps recover explanations that span multiple chunks.
    """

    if not ranked_results:
        return []

    doc_lookup = {
        doc.metadata["chunk_id"]: doc
        for doc in all_documents
    }

    selected = {}

    # Keep the highest-ranked relevant chunks.
    for doc, score in ranked_results[:max_chunks]:

        chunk_id = doc.metadata["chunk_id"]

        selected[chunk_id] = (doc, score)

    if ENABLE_NEIGHBOR_EXPANSION:

        seed_ids = list(selected.keys())

        for chunk_id in seed_ids:

            for neighbor_id in (
                chunk_id - 1,
                chunk_id + 1
            ):

                if neighbor_id not in doc_lookup:
                    continue

                if neighbor_id not in selected:

                    selected[neighbor_id] = (
                        doc_lookup[neighbor_id],
                        0.0
                    )

    # Sort chronologically to preserve discussion flow.
    expanded = sorted(
        selected.values(),
        key=lambda item: item[0].metadata["chunk_id"]
    )

    return expanded


# ============================================================
# 12. CONTEXT FORMATTING
# ============================================================

def format_timestamp(seconds):

    seconds = int(seconds)

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    remaining_seconds = seconds % 60

    if hours:
        return f"{hours:02d}:{minutes:02d}:{remaining_seconds:02d}"

    return f"{minutes:02d}:{remaining_seconds:02d}"


def format_context(documents):

    context_parts = []
    total_characters = 0

    for doc, score in documents:

        metadata = doc.metadata

        start = format_timestamp(
            metadata["start_time"]
        )

        end = format_timestamp(
            metadata["end_time"]
        )

        block = f"""
Video: {metadata['video_title']}
Chunk: {metadata['chunk_id']}
Timestamp: {start} - {end}
Transcript:
{doc.page_content}
"""

        if total_characters + len(block) > MAX_CONTEXT_CHARACTERS:
            break

        context_parts.append(block)

        total_characters += len(block)

    return "\n\n----------------------\n\n".join(
        context_parts
    )


# ============================================================
# 13. FINAL ANSWER GENERATION
# ============================================================

ANSWER_PROMPT = ChatPromptTemplate.from_template(
    """
You are an intelligent YouTube video assistant.

Your job is to answer questions using only the provided
YouTube transcript excerpts.

Follow these rules carefully:

1. Read all provided transcript excerpts before answering.

2. Combine information from multiple excerpts when they
   collectively answer the question.

3. Do not assume that the absence of information in one
   excerpt means the video never discusses that topic.

4. If the transcript partially answers the question,
   provide the available information and clearly identify
   what is missing.

5. Do not invent facts, examples, opinions or statements
   attributed to the speaker.

6. Distinguish between what the speaker explicitly says
   and your own interpretation.

7. When possible, provide the relevant video timestamp.

8. If the provided context does not contain sufficient
   evidence to answer, clearly state that you could not
   find the answer in the retrieved transcript.

9. Do not use your general knowledge to pretend the
   speaker discussed something.

YouTube transcript context:

{context}

User question:

{question}

Answer:
"""
)


def generate_answer(question, context):

    chain = (
        ANSWER_PROMPT
        | chat_model
        | StrOutputParser()
    )

    return chain.invoke({
        "question": question,
        "context": context
    })


# ============================================================
# 14. COMPLETE RAG PIPELINE
# ============================================================

class YouTubeRAG:

    def __init__(
        self,
        video_id,
        video_title="YouTube Video"
    ):

        self.video_id = video_id
        self.video_title = video_title

        self.vectorstore = None
        self.documents = None
        self.bm25_retriever = None

    def ingest(self):

        self.vectorstore, self.documents = ingest_video(
            self.video_id,
            self.video_title
        )

        # BM25 index is built for the current video.
        self.bm25_retriever = BM25Retriever(
            self.documents
        )

        print("\nRAG pipeline initialized.")

    def retrieve(self, question):

        if self.vectorstore is None:
            raise RuntimeError("Call ingest() first.")

        results = hybrid_retrieve(
            question=question,
            vectorstore=self.vectorstore,
            bm25_retriever=self.bm25_retriever
        )

        expanded_results = expand_neighbor_chunks(
            ranked_results=results,
            all_documents=self.documents
        )

        return expanded_results

    def ask(self, question):

        print("\nRetrieving relevant transcript passages...")

        results = self.retrieve(question)

        if not results:

            return (
                "I could not find relevant information "
                "in the video transcript."
            )

        print("\nSelected context chunks:")

        for doc, score in results:

            print(
                f"Chunk {doc.metadata['chunk_id']} | "
                f"RRF score: {score:.5f} | "
                f"Timestamp: "
                f"{format_timestamp(doc.metadata['start_time'])}"
            )

        context = format_context(results)

        if not context.strip():

            return (
                "I could not find sufficient transcript "
                "context to answer your question."
            )

        return generate_answer(
            question=question,
            context=context
        )


# ============================================================
# 15. RETRIEVAL EVALUATION UTILITIES
# ============================================================

def evaluate_retrieval(
    rag,
    test_cases
):
    """
    test_cases example:

    [
        {
            "question": "What is multiprocessing?",
            "relevant_chunk_ids": [12, 13]
        }
    ]

    Relevant IDs should be manually verified.
    """

    recall_values = {
        5: [],
        10: [],
        20: []
    }

    reciprocal_ranks = []

    for case in test_cases:

        results = rag.retrieve(case["question"])

        retrieved_ids = [
            doc.metadata["chunk_id"]
            for doc, score in results
        ]

        relevant = set(
            case["relevant_chunk_ids"]
        )

        if not relevant:
            continue

        for k in recall_values:

            top_k = set(retrieved_ids[:k])

            recall = len(
                top_k.intersection(relevant)
            ) / len(relevant)

            recall_values[k].append(recall)

        first_relevant_rank = next(
            (
                index
                for index, chunk_id in enumerate(
                    retrieved_ids,
                    start=1
                )
                if chunk_id in relevant
            ),
            None
        )

        reciprocal_ranks.append(
            1 / first_relevant_rank
            if first_relevant_rank
            else 0
        )

    print("\n========== EVALUATION ==========")

    for k, values in recall_values.items():

        if values:
            print(
                f"Recall@{k}: "
                f"{np.mean(values):.4f}"
            )

    if reciprocal_ranks:

        print(
            f"MRR: {np.mean(reciprocal_ranks):.4f}"
        )

    print("================================")


# ============================================================
# 16. APPLICATION ENTRY POINT
# ============================================================

if __name__ == "__main__":

    VIDEO_ID = "DFlELTiSPk8"

    VIDEO_TITLE = "Master 96% of Codex in under 35 minutes"

    rag = YouTubeRAG(
        video_id=VIDEO_ID,
        video_title=VIDEO_TITLE
    )

    # Fetch, preprocess, chunk and index transcript.
    rag.ingest()

    print("\nYouTube chatbot is ready!")

    while True:

        question = input(
            "\nAsk something about the video "
            "(type exit to quit): "
        ).strip()

        if question.lower() in ["exit", "quit"]:

            print("Goodbye!")
            break

        if not question:
            continue

        try:

            answer = rag.ask(question)

            print("\n========== ANSWER ==========")
            print(answer)
            print("============================")

        except Exception as e:

            print(f"\nError: {e}")
