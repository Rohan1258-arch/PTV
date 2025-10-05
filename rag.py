import os, re, subprocess
import pandas as pd
import streamlit as st
import faiss
from sentence_transformers import SentenceTransformer

# ---------- CONFIG ----------
CSV_PATHS = [
    r"C:\Users\Rohan\Downloads\Route_907_Timetable_10_Stops.csv",
    r"C:\Users\Rohan\Downloads\Route_96_Tram_Timetable_10_Stops.csv",
    r"C:\Users\Rohan\Downloads\Lilydale_Train_Timetable_10_Stops.csv",
]

OLLAMA_PATH  = r"C:\Users\Rohan\AppData\Local\Programs\Ollama\ollama.exe"
OLLAMA_MODEL = "gemma:2b"

ROW_LIMIT = None  # None = use full dataset (66710 rows)

# ---------- LOAD DATA ----------
docs, meta = [], []

for path in CSV_PATHS:
    try:
        df = pd.read_csv(path)
        if ROW_LIMIT:
            df = df.head(ROW_LIMIT)

        st.write(f"✅ Loaded {len(df)} rows from {path}")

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
                "time": f"{time} {period}".strip(),
                "source": os.path.basename(path)
            })
    except Exception as e:
        st.error(f"⚠️ Error loading {path}: {e}")

st.success(f"📊 Total rows collected: {len(docs)}")

# ---------- FAISS INDEX ----------
@st.cache_resource
def build_index(docs):
    model = SentenceTransformer("all-MiniLM-L6-v2")
    embeddings = model.encode(docs, convert_to_numpy=True, show_progress_bar=True)
    index = faiss.IndexFlatL2(embeddings.shape[1])
    index.add(embeddings)
    return model, index

with st.spinner("⏳ Building FAISS index..."):
    model, index = build_index(docs)
st.success("✅ FAISS index ready")

# ---------- RETRIEVAL ----------
def retrieve(query, top_k=5):
    q_vec = model.encode([query], convert_to_numpy=True)
    D, I = index.search(q_vec, top_k)
    return [meta[i] for i in I[0]]

# ---------- YES/NO DETECTOR ----------
def structured_yesno_answer(query, retrieved):
    if re.search(r"\bdoes.*stop\b", query.lower()):
        if retrieved and len(retrieved) > 0:
            return "✅ Yes, this service stops there.", True
        else:
            return "❌ No, this service does not stop there.", True
    return None, False

# ---------- OLLAMA GENERATION ----------
def generate_with_llm(query, results):
    if not results:
        return f"Sorry, I couldn’t find any timetable info for: {query}"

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
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True
        )
        out, err = process.communicate(input=prompt, timeout=60)
        return out.strip()
    except Exception as e:
        return f"⚠️ Ollama error: {e}"

# ---------- STREAMLIT UI ----------
st.title("🚋 Melbourne Transport Assistant")

query = st.text_input("Ask your question:")

if query:
    with st.spinner("🔎 Searching timetables..."):
        results = retrieve(query)

        # First handle Yes/No stop type queries
        yn_answer, handled = structured_yesno_answer(query, results)
        if handled:
            st.subheader("📝 Answer")
            st.write(yn_answer)
        else:
            # Fallback to LLM phrasing
            answer = generate_with_llm(query, results)
            st.subheader("📝 Answer")
            st.write(answer)

        # Show retrieved rows
        st.subheader("🔎 Retrieved Timetable Rows")
        st.table(results)
