#!/usr/bin/env python3
"""
Baking RAG - Embedding Pipeline
Chunks recipe data and loads into ChromaDB with OpenAI embeddings.
"""

import json
import os
import sys
from pathlib import Path

# Load secrets
secrets_path = Path(__file__).parent.parent.parent.parent / ".secrets"
if secrets_path.exists():
    for line in secrets_path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, val = line.partition("=")
            os.environ.setdefault(key.strip(), val.strip())

import chromadb
from chromadb.utils import embedding_functions

RAW_DIR = Path(__file__).parent.parent / "data" / "raw"
CHROMA_DIR = Path(__file__).parent.parent / "embeddings" / "chroma_db"
CHROMA_DIR.mkdir(parents=True, exist_ok=True)

COLLECTION_NAME = "baking_recipes"

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    print("❌ OPENAI_API_KEY not found in environment or .secrets")
    sys.exit(1)


def recipe_to_chunks(recipe: dict) -> list[dict]:
    """Break a recipe into meaningful semantic chunks."""
    chunks = []
    
    title = recipe.get("title", recipe["id"])
    source = recipe.get("source", "Unknown")
    url = recipe.get("url", "")
    personal_notes = recipe.get("personal_notes", "")

    base_meta = {
        "recipe_id": recipe["id"],
        "title": title,
        "source": source,
        "url": url,
        "has_personal_notes": bool(personal_notes),
    }

    # Chunk 1: Overview (title + description + personal notes)
    overview_parts = [f"Recipe: {title}", f"Source: {source}"]
    if recipe.get("description"):
        overview_parts.append(f"About: {recipe['description']}")
    if personal_notes:
        overview_parts.append(f"Vince's personal notes: {personal_notes}")
    
    chunks.append({
        "text": "\n".join(overview_parts),
        "meta": {**base_meta, "chunk_type": "overview"},
    })

    # Chunk 2: Ingredients
    ingredients = recipe.get("ingredients", [])
    if ingredients:
        ing_text = f"Ingredients for {title}:\n" + "\n".join(f"- {i}" for i in ingredients)
        if personal_notes:
            ing_text += f"\n\nVince's modification: {personal_notes}"
        chunks.append({
            "text": ing_text,
            "meta": {**base_meta, "chunk_type": "ingredients", "ingredient_count": len(ingredients)},
        })

    # Chunk 3: Instructions (split into groups of ~5 steps to avoid oversized chunks)
    instructions = recipe.get("instructions", [])
    if instructions:
        STEPS_PER_CHUNK = 6
        for i in range(0, len(instructions), STEPS_PER_CHUNK):
            batch = instructions[i:i + STEPS_PER_CHUNK]
            step_start = i + 1
            step_end = min(i + STEPS_PER_CHUNK, len(instructions))
            
            step_text = f"Instructions for {title} (steps {step_start}–{step_end}):\n"
            step_text += "\n".join(f"Step {i+j+1}: {s}" for j, s in enumerate(batch))
            
            chunks.append({
                "text": step_text,
                "meta": {
                    **base_meta,
                    "chunk_type": "instructions",
                    "step_range": f"{step_start}-{step_end}",
                },
            })

    # Chunk 4: Tips (if any)
    tips = recipe.get("tips", [])
    if tips:
        tips_text = f"Tips and notes for {title}:\n" + "\n".join(f"- {t}" for t in tips)
        if personal_notes:
            tips_text += f"\n- Vince's personal modification: {personal_notes}"
        chunks.append({
            "text": tips_text,
            "meta": {**base_meta, "chunk_type": "tips"},
        })

    return chunks


def main():
    # Load all recipes
    recipe_files = sorted(RAW_DIR.glob("*.json"))
    recipe_files = [f for f in recipe_files if not f.name.startswith("_")]
    
    print(f"📚 Loading {len(recipe_files)} recipes from {RAW_DIR}\n")

    all_chunks = []
    for path in recipe_files:
        recipe = json.loads(path.read_text())
        chunks = recipe_to_chunks(recipe)
        all_chunks.extend(chunks)
        ing = len(recipe.get("ingredients", []))
        steps = len(recipe.get("instructions", []))
        print(f"  ✅ {recipe.get('title', path.stem)}: {len(chunks)} chunks ({ing} ings, {steps} steps)")

    print(f"\n📦 Total chunks: {len(all_chunks)}")

    # Set up ChromaDB
    print(f"\n🔌 Connecting to ChromaDB at {CHROMA_DIR}...")
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))

    # Delete existing collection if it exists
    try:
        client.delete_collection(COLLECTION_NAME)
        print(f"  🗑️  Deleted existing collection '{COLLECTION_NAME}'")
    except Exception:
        pass

    embedding_fn = embedding_functions.OpenAIEmbeddingFunction(
        api_key=OPENAI_API_KEY,
        model_name="text-embedding-3-small",
    )

    collection = client.create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_fn,
        metadata={"hnsw:space": "cosine"},
    )

    # Batch insert
    BATCH_SIZE = 50
    print(f"\n🧮 Embedding {len(all_chunks)} chunks (batch size: {BATCH_SIZE})...")

    for i in range(0, len(all_chunks), BATCH_SIZE):
        batch = all_chunks[i:i + BATCH_SIZE]
        ids = [f"chunk_{i+j}" for j in range(len(batch))]
        texts = [c["text"] for c in batch]
        metas = [c["meta"] for c in batch]

        collection.add(documents=texts, metadatas=metas, ids=ids)
        print(f"  📤 Batch {i//BATCH_SIZE + 1}: inserted {len(batch)} chunks")

    print(f"\n✅ Done! Collection '{COLLECTION_NAME}' has {collection.count()} documents")
    print(f"   Chroma DB saved to: {CHROMA_DIR}")


if __name__ == "__main__":
    main()
