#!/usr/bin/env python3
"""
Vince's Baking Brain — RAG-powered recipe assistant
Built on 9 years of personal recipes + French pastry techniques.
"""

import os
import sys
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions
import openai
import streamlit as st

# ── Config ──────────────────────────────────────────────────────────────────

CHROMA_DIR = Path(__file__).parent / "embeddings" / "chroma_db"
COLLECTION_NAME = "baking_recipes"
N_RESULTS = 6
MODEL = "gpt-4o-mini"

# Streamlit secrets or environment variables
OPENAI_API_KEY = st.secrets.get("OPENAI_API_KEY") or os.environ.get("OPENAI_API_KEY", "")

# ── Page Setup ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Vince's Baking Brain 🥐",
    page_icon="🥐",
    layout="centered",
)

st.title("🥐 Vince's Baking Brain")
st.caption("9 years of baking knowledge — croissants, kouign amann, pretzels, babka, and more. Ask anything.")

# ── ChromaDB Setup ───────────────────────────────────────────────────────────

@st.cache_resource
def get_collection():
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    embedding_fn = embedding_functions.OpenAIEmbeddingFunction(
        api_key=OPENAI_API_KEY,
        model_name="text-embedding-3-small",
    )
    return client.get_collection(name=COLLECTION_NAME, embedding_function=embedding_fn)


@st.cache_resource
def get_openai_client():
    return openai.OpenAI(api_key=OPENAI_API_KEY)


# ── RAG Functions ────────────────────────────────────────────────────────────

def retrieve(query: str, n: int = N_RESULTS) -> list[dict]:
    """Retrieve relevant recipe chunks from ChromaDB."""
    collection = get_collection()
    results = collection.query(query_texts=[query], n_results=n)
    
    chunks = []
    docs = results["documents"][0]
    metas = results["metadatas"][0]
    distances = results["distances"][0]
    
    for doc, meta, dist in zip(docs, metas, distances):
        chunks.append({
            "text": doc,
            "meta": meta,
            "score": 1 - dist,  # cosine similarity
        })
    
    return chunks


def build_context(chunks: list[dict]) -> str:
    """Format retrieved chunks into a context string."""
    context_parts = []
    seen_recipes = set()
    
    for chunk in chunks:
        recipe_id = chunk["meta"].get("recipe_id", "unknown")
        title = chunk["meta"].get("title", "Unknown Recipe")
        source = chunk["meta"].get("source", "")
        url = chunk["meta"].get("url", "")
        chunk_type = chunk["meta"].get("chunk_type", "")
        
        header = f"[{title} — {source}]"
        if recipe_id not in seen_recipes:
            seen_recipes.add(recipe_id)
        
        context_parts.append(f"{header}\n{chunk['text']}")
    
    return "\n\n---\n\n".join(context_parts)


SYSTEM_PROMPT = """You are Vince's personal baking assistant — a knowledgeable, friendly, and practical guide to his 9-year recipe collection.

Vince is an experienced home baker who specializes in French pastry: croissants, kouign amann, éclairs, morning buns, sticky buns, babka, pretzels, coffee cake, and more. He also bakes Japanese breads (melon pan, Japanese cheesecake) and British classics from Great British Bake Off.

Your role:
- Answer questions using ONLY the provided recipe context
- Reference specific recipes by name and source
- Highlight Vince's personal modifications when they exist (always prioritize these)
- Give practical, technique-focused advice
- If comparing recipes, be specific about what makes each unique
- If the context doesn't cover something, say so honestly rather than guessing
- Be concise but thorough — Vince is an experienced baker, not a beginner

When citing recipes, mention the source (King Arthur, Sally's Baking Addiction, etc.) and whether Vince has personal notes on that recipe."""


def generate_answer(query: str, context: str) -> str:
    """Generate a RAG answer using GPT-4o-mini."""
    client = get_openai_client()
    
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"Context from Vince's recipe collection:\n\n{context}\n\n---\n\nQuestion: {query}",
        },
    ]
    
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0.3,
        max_tokens=800,
    )
    
    return response.choices[0].message.content


# ── Sidebar ──────────────────────────────────────────────────────────────────

with st.sidebar:
    st.header("📚 Recipe Collection")
    st.markdown("""
**17 recipes** across:
- 🥐 French Pastry (croissants, kouign amann, eclairs)
- 🍞 Enriched Breads (babka, star bread, pretzels)  
- 🍰 Cakes & Tarts (opera cake, coffee cake, brownies)
- 🇯🇵 Japanese Baking (melon pan, cheesecake)
- 🇬🇧 Great British Bake Off (Paul Hollywood recipes)
    """)
    
    st.divider()
    st.markdown("**Try asking:**")
    example_questions = [
        "Which of my recipes use laminated dough?",
        "What's the trick to getting the caramel right on kouign amann?",
        "I'm making croissants — what's Vince's hydration modification?",
        "Compare the babka and cinnamon star bread techniques",
        "What recipes share similar techniques?",
        "How do I make pastry cream for the berry tart?",
        "What can I bake that uses a water bath?",
    ]
    for q in example_questions:
        if st.button(q, use_container_width=True, key=q):
            st.session_state.prefill_query = q

    st.divider()
    show_sources = st.checkbox("Show source chunks", value=False)

# ── Chat Interface ────────────────────────────────────────────────────────────

if "messages" not in st.session_state:
    st.session_state.messages = []

# Render chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Handle prefilled query from sidebar
prefill = st.session_state.pop("prefill_query", None)

# Input
query = st.chat_input("Ask about your recipes...") or prefill

if query:
    # Show user message
    st.session_state.messages.append({"role": "user", "content": query})
    with st.chat_message("user"):
        st.markdown(query)

    with st.chat_message("assistant"):
        with st.spinner("Searching recipes..."):
            try:
                chunks = retrieve(query)
                context = build_context(chunks)
                answer = generate_answer(query, context)

                st.markdown(answer)
                st.session_state.messages.append({"role": "assistant", "content": answer})

                # Show sources if enabled
                if show_sources:
                    with st.expander("📎 Source chunks used", expanded=False):
                        for i, chunk in enumerate(chunks):
                            meta = chunk["meta"]
                            st.markdown(
                                f"**[{i+1}] {meta.get('title')} — {meta.get('chunk_type')}** "
                                f"(score: {chunk['score']:.3f})"
                            )
                            st.text(chunk["text"][:400] + ("..." if len(chunk["text"]) > 400 else ""))
                            if meta.get("url"):
                                st.markdown(f"🔗 [{meta.get('source')}]({meta.get('url')})")
                            st.divider()

            except Exception as e:
                error_msg = f"❌ Error: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})

# ── Footer ────────────────────────────────────────────────────────────────────

st.divider()
st.caption(
    "Built with LangChain · ChromaDB · OpenAI · Streamlit | "
    "9 years of baking knowledge, RAG-powered 🧪"
)
