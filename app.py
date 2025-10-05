import streamlit as st
import pandas as pd
import faiss
from sentence_transformers import SentenceTransformer
import subprocess
import os

# ---------- CONFIG ----------
csv_paths = [
    r"C:\Users\Rohan\Downloads\Route_907_Timetable_10_Stops.csv",
    r"C:\Users\Rohan\Downloads\Route_96_Tram_Timetable_10_Stops.csv",
    r"C:\Users\Rohan\Downloads\Lilydale_Train_Timetable_10_Stops.csv"
]

OLLAMA_PATH = r"C:\Users\Rohan\AppData\Local\Programs\Ollama\ollama.exe"
OLLAMA_MODEL = "gemma:2b"

# Limit rows for faster testing (set to None for all rows)
ROW_LIMIT = 2000

# ---------- UI ----------
st.title("🚋 Melbourne Transport Assistant")
st.write("Ask questions about bus, tram, and train timetables!")

# ---------- Load CSVs ----------
docs, meta = [], []
for path in csv_paths:
    try:
        df = pd.read_csv(path)
        if ROW_LIMIT:
            df = df.head(ROW_LIMIT)  # limit rows for speed
        st.success(f"✅ Loaded {len(df)} rows from {path}")
        for _, row in df.iterrows():
            stop = row.get("Stop Name", "")
            direction = row.get("Direction", "")
            day = row.get("Day", "")
            time = row.get("Time", "")
            period = row.get("Period", "")
            docs.append(f"Stop: {stop} | {direction} | {day} | {time} {period}")
            meta.append({
                "stop": stop,
                "direction": direction,
                "day": day,
                "time": f"{time} {period}"
            })
    except Exception as e:
        st.error(f"⚠️ Error loading {path}: {e}")

st.write(f"📊 Total rows collected: {len(docs)}")

# ---------- Build FAISS ----------
@st.cache_resource
def build_index(docs):
    model = SentenceTransformer("all-MiniLM-L6-v2")
    embeddings = model.encode(docs, convert_to_numpy=True, show_progress_bar=True)
    index = faiss.IndexFlatL2(embeddings.shape[1])
    index.add(embeddings)
    return model, index

with st.spinner("⏳ Building FAISS index (first run may take a few mins)…"):
    model, index = build_index(docs)
st.success("✅ FAISS index ready")

# ---------- Retrieval ----------
def retrieve(query, top_k=3):
    q_vec = model.encode([query], convert_to_numpy=True)
    D, I = index.search(q_vec, top_k)
    return [meta[i] for i in I[0]]

# ---------- Ollama LLM ----------
def generate_with_llm(query, results):
    if not results:
        return f"Sorry, no timetable info found for: {query}"

    context = "\n".join(
        [f"- Stop: {r['stop']}, Direction: {r['direction']}, Day: {r['day']}, Time: {r['time']}"
         for r in results]
    )

    prompt = f"""
You are a helpful Melbourne public transport assistant.
Answer the user's query based only on the timetable context below.

User query:
{query}

Relevant timetable context:
{context}

Answer clearly in natural language:
"""
    try:
        process = subprocess.Popen(
            [OLLAMA_PATH, "run", OLLAMA_MODEL],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        out, err = process.communicate(input=prompt)
        return out.strip()
    except Exception as e:
        return f"⚠️ Ollama error: {e}"

# ---------- Streamlit Input ----------
query = st.text_input("Your question:")

if query:
    with st.spinner("🔎 Searching timetables & generating answer..."):
        results = retrieve(query)
        answer = generate_with_llm(query, results)

    st.subheader("📝 Answer")
    st.write(answer)

    st.subheader("🔎 Retrieved Timetable Rows")
    st.table(results)
