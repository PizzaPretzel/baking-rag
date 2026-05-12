# 🥐 Vince's Baking Brain

**A RAG-powered personal baking assistant built on 9 years of recipe knowledge.**

Ask it anything about your recipe collection — ingredients, techniques, substitutions, comparisons. It knows your personal modifications and which bakes you've made dozens of times.

## 🧪 How It Works

```
17 recipes (scraped + curated)
        ↓
  Text chunking (~90 chunks)
        ↓
  OpenAI embeddings (text-embedding-3-small)
        ↓
  ChromaDB (vector store)
        ↓
  LangChain RAG query
        ↓
  GPT-4o-mini generation
        ↓
  Streamlit UI
```

## 📚 Recipe Collection

| Source | Recipes |
|--------|---------|
| King Arthur Baking | Croissants, Cinnamon Apple Twist, Star Bread, English Muffins, Pastry Cream, Berry Tart |
| Great British Bake Off | Paul Hollywood's Opera Cake, Chocolate Marshmallow Teacakes |
| Sally's Baking Addiction | Chocolate Swiss Roll, Super-Crumb Coffee Cake |
| Food Network (Alton Brown) | Homemade Soft Pretzels |
| AllRecipes | Kouign Amann |
| NYT Cooking | Chocolate Babka |
| Just One Cookbook | Melon Pan |
| Modern Asian Baking | Japanese Cheesecake |
| Sugar Spun Run | Biscotti |
| What Katy Said | Gooey Chocolate Fudge Brownies |

## 🔑 Personal Modifications

The vector store includes personal baking notes, such as:
- **Croissants**: Egg + water reduced to 385g total (original recipe is significantly overhydrated)

## 🚀 Run Locally

```bash
# Clone and create venv
git clone https://github.com/PizzaPretzel/baking-rag.git
cd baking-rag
python3 -m venv venv
venv/bin/pip install -r requirements.txt

# Add your OpenAI API key
echo "OPENAI_API_KEY=sk-..." > .streamlit/secrets.toml

# Run
venv/bin/streamlit run app.py
```

## 🔄 Rebuild the Vector Store

```bash
# Scrape recipes (or update with new ones)
venv/bin/python scripts/scrape_recipes.py

# Rebuild embeddings
venv/bin/python scripts/build_embeddings.py
```

## 💡 Example Queries

- *"Which of my recipes use laminated dough?"*
- *"What's the trick to getting the caramel right on kouign amann?"*
- *"What does Vince modify about the croissant recipe?"*
- *"Compare the babka and cinnamon star bread techniques"*
- *"What can I bake if I want to practice lamination?"*
- *"How do I make pastry cream for the berry tart?"*

## 🏗️ Tech Stack

- **Embeddings**: OpenAI text-embedding-3-small
- **Vector DB**: ChromaDB (persistent, local)
- **LLM**: GPT-4o-mini
- **UI**: Streamlit
- **Scraping**: BeautifulSoup + requests + JSON-LD extraction
- **Deployment**: Streamlit Cloud

---

*Built as a portfolio project demonstrating RAG architecture applied to personal domain knowledge.*
