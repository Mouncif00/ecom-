from elasticsearch import Elasticsearch
import os
from dotenv import load_dotenv

load_dotenv()

# --- Connect to Elasticsearch ---
ELASTIC_URL = os.getenv("ELASTICSEARCH_URL", "http://localhost:9200")

# Disable SSL verification for local dev if needed
es = Elasticsearch(
    ELASTIC_URL,
    verify_certs=False,
    ssl_show_warn=False
)

INDEX_NAME = "products"

def create_index():
    # Check if index exists first
    try:
        if not es.indices.exists(index=INDEX_NAME):
            es.indices.create(
                index=INDEX_NAME,
                mappings={
                    "properties": {
                        "name": {"type": "text"},
                        "description": {"type": "text"},
                        "category": {"type": "keyword"},
                        "price": {"type": "float"},
                        "stock": {"type": "integer"},
                        "image": {"type": "text"}
                    }
                }
            )
            print(f"✅ Created index '{INDEX_NAME}' in Elasticsearch.")
        else:
            print(f"ℹ️ Index '{INDEX_NAME}' already exists.")
    except Exception as e:
        print("❌ Error creating index:", e)

def index_product(product):
    try:
        es.index(index=INDEX_NAME, id=product["id"], document=product)
        print(f"📦 Indexed product: {product['name']}")
    except Exception as e:
        print("❌ Error indexing product:", e)

def search_products(query: str):
    try:
        result = es.search(
            index=INDEX_NAME,
            query={
                "multi_match": {
                    "query": query,
                    "fields": ["name", "description", "category"]
                }
            }
        )
        return [hit["_source"] for hit in result["hits"]["hits"]]
    except Exception as e:
        print("❌ Error searching products:", e)
        return []
