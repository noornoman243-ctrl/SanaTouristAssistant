import faiss
import numpy as np

# ==============================
# إنشاء FAISS Index
# ==============================

def create_faiss_index(embeddings):

    embeddings = np.asarray(
        embeddings,
        dtype=np.float32
    )

    # استخدام Inner Product
    index = faiss.IndexFlatIP(
        embeddings.shape[1]
    )

    index.add(embeddings)

    return index

# ==============================
# البحث
# ==============================

def search(index, query_embedding, k=5):

    query_embedding = np.asarray(
        query_embedding,
        dtype=np.float32
    )

    distances, indices = index.search(
        query_embedding,
        k
    )

    return distances, indices
# =====================================
# حفظ الـ FAISS Index
# =====================================

def save_index(index, path="faiss.index"):

    faiss.write_index(index, path)

# =====================================
# تحميل الـ FAISS Index
# =====================================

def load_index(path="faiss.index"):

    return faiss.read_index(path)

# =====================================
# استرجاع النصوص من الـ Chunks
# =====================================

def retrieve_documents(indices, documents):

    retrieved_docs = []

    for idx in indices[0]:

        if idx < len(documents):

            retrieved_docs.append(documents[idx])

    return retrieved_docs


# =====================================
# بناء Context للـ Gemini
# =====================================

def build_context(retrieved_docs):

    context = "\n\n".join(retrieved_docs)

    return context

