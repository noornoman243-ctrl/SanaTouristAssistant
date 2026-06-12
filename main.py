from processing.data_loader import load_data
import os
import numpy as np

from generation.generator import (
    generate_answer,
    compare_items
)

from agents.agent_router import detect_task

from embedding.embedder import create_embeddings
from embedding.embedder import get_client

from retrieval.search_engine import (
    create_faiss_index,
    search,
    save_index,
    load_index
)

# =====================================
# OpenAI Client (obtained lazily from embedder)
# =====================================

client = get_client()

# =====================================
# تحميل البيانات
# =====================================

all_texts = load_data()

# =====================================
# تحميل أو إنشاء embeddings
# =====================================

if os.path.exists("vectors.npy") and os.path.exists("faiss.index"):

    print("جاري تحميل الـ embeddings المحفوظة...")

    all_embeddings = np.load("vectors.npy")

    main_index = load_index("faiss.index")

else:

    print("جاري إنشاء embeddings لأول مرة...")

    all_embeddings = create_embeddings(
        all_texts,
        task_type="RETRIEVAL_DOCUMENT"
    )

    np.save("vectors.npy", all_embeddings)

    main_index = create_faiss_index(
        all_embeddings
    )

    save_index(main_index)

    print("تم حفظ الـ embeddings بنجاح 🔥")

# =====================================
# سؤال المستخدم
# =====================================

query = input("اكتب سؤالك: ")

# =====================================
# AI Agent
# =====================================

task = detect_task(
    client,
    query
)

print("\nنوع المهمة:")

print(task)

# =====================================
# embedding للسؤال
# =====================================

query_embedding = create_embeddings(
    [query],
    task_type="RETRIEVAL_QUERY"
)

# تأكد من أن شكل embedding مطابق لأبعاد الـ FAISS index، وإعادة بناء الـ index إذا اختلفت الأبعاد
query_embedding = np.asarray(query_embedding, dtype=np.float32)
if query_embedding.ndim == 1:
    query_embedding = query_embedding.reshape(1, -1)

idx_dim = getattr(main_index, 'd', None)
q_dim = query_embedding.shape[1]
if idx_dim is not None and idx_dim != q_dim:
    print("أبعاد الـ embeddings مختلفة عن الـ index؛ جاري إعادة إنشاء embeddings والـ FAISS index...")
    all_embeddings = create_embeddings(
        all_texts,
        task_type="RETRIEVAL_DOCUMENT"
    )
    np.save("vectors.npy", all_embeddings)
    main_index = create_faiss_index(all_embeddings)
    save_index(main_index)
    print("تم إعادة إنشاء وحفظ الـ embeddings والـ index.")

# =====================================
# البحث
# =====================================

print("Index dim:", getattr(main_index, 'd', None), "Index ntotal:", getattr(main_index, 'ntotal', None))
print("Query embedding shape:", np.shape(query_embedding))
try:
    distances, indices = search(
        main_index,
        query_embedding
    )
    print("search results distances shape:", np.shape(distances))
    print("search results indices shape:", np.shape(indices))
except Exception as e:
    print(f"Error during FAISS search: {e}")
    raise

# =====================================
# بناء السياق
# =====================================

context = ""

for i in indices[0]:

    context += all_texts[i]
    context += "\n\n"

# طباعة معاينة السياق للمساعدة في التشخيص
print('\nContext preview (first 1000 chars):\n')
print(context[:1000])

# =====================================
# تنفيذ المهمة حسب قرار الـ Agent
# =====================================

if task == "comparison":
    try:
        print("Calling compare_items()...", flush=True)
        answer = compare_items(client, query, context)
    except Exception as e:
        answer = f"Error during compare_items: {e}"
else:
    try:
        print("Calling generate_answer()...", flush=True)
        answer = generate_answer(client, query, context)
        print("Received answer (length):", len(answer) if answer else 0)
    except Exception as e:
        answer = f"Error during generate_answer: {e}"

# =====================================
# عرض الإجابة
# =====================================

print("\nالإجابة:\n")

print(answer)
