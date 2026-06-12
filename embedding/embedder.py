import os
import time
from openai import OpenAI
import numpy as np

# Load .env if present so OPENROUTER_API_KEY can be provided persistently
try:
    from dotenv import load_dotenv
    load_dotenv(override=False)
except Exception:
    load_dotenv = None

# أنشئ العميل فقط إذا وُجد متغير البيئة OPENROUTER_API_KEY
_api_key = os.environ.get("OPENROUTER_API_KEY")
if _api_key:
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=_api_key,
    )
else:
    client = None


def get_client():
    """Return an active OpenAI/OpenRouter client, creating it from environment if needed."""
    global client
    if client is None:
        _api = os.environ.get("OPENROUTER_API_KEY")
        if not _api:
            return None
        client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=_api)
    return client

EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL") or "text-embedding-3-small"

# =====================================
# إنشاء Embeddings
# =====================================

def create_embeddings(texts, task_type="RETRIEVAL_DOCUMENT"):
    # Ensure client is available (lazy init)
    global client
    if client is None:
        client = get_client()
        if client is None:
            raise RuntimeError("OPENROUTER_API_KEY not set — cannot create embeddings")

    all_embeddings = []

    batch_size = 5

    for i in range(0, len(texts), batch_size):

        batch = texts[i:i + batch_size]

        success = False

        while not success:

            try:

                # Use OpenAI-compatible embeddings API via OpenRouter
                print("Using client.embeddings.create() path", flush=True)
                response = client.embeddings.create(
                    model=EMBEDDING_MODEL,
                    input=batch
                )

                if not hasattr(response, 'data') or len(response.data) == 0:
                    print("Warning: embeddings.create returned no data", flush=True)
                    batch_embeddings = []
                else:
                    batch_embeddings = [
                        item.embedding for item in response.data
                    ]

                if len(batch_embeddings) == 0:
                    print("Warning: No embedding data received for batch", flush=True)

                all_embeddings.extend(batch_embeddings)

                success = True

                print(f"تم إنهاء Batch رقم {i // batch_size + 1}")

                # انتظار بسيط لتجنب Rate Limit
                time.sleep(15)

            except Exception as e:

                print("حصل Rate Limit... جاري الانتظار 😭")

                print(e)

                time.sleep(20)

    embeddings = np.array(
        all_embeddings,
        dtype=np.float32
    )

    # =====================================
    # Normalization
    # =====================================

    norms = np.linalg.norm(
        embeddings,
        axis=1,
        keepdims=True
    )

    embeddings = embeddings / norms

    return embeddings