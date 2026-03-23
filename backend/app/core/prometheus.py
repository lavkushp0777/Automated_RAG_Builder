"""
Prometheus metrics for observability
"""
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from fastapi import FastAPI, Response

# Request metrics
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency",
    ["method", "endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0],
)

# RAG-specific metrics
INGESTION_COUNT = Counter("rag_ingestion_total", "Documents ingested", ["workspace_id"])
EMBEDDING_COUNT = Counter("rag_embeddings_generated_total", "Embeddings generated")
QUERY_COUNT = Counter("rag_queries_total", "RAG queries executed", ["workspace_id"])


def setup_prometheus(app: FastAPI):
    """Add Prometheus metrics endpoint."""

    @app.get("/metrics")
    async def metrics():
        return Response(
            content=generate_latest(),
            media_type=CONTENT_TYPE_LATEST,
        )
