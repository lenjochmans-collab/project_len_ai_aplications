from pathlib import Path

from haystack import Document, Pipeline
from haystack.components.preprocessors import DocumentSplitter
from haystack.components.writers import DocumentWriter
from haystack.document_stores.in_memory import InMemoryDocumentStore
from haystack_integrations.components.embedders.sentence_transformers import (
    SentenceTransformersDocumentEmbedder,
)

DATA_PATH = Path(__file__).resolve().parent / "data" / "youtube_tos.txt"
tos_text = DATA_PATH.read_text(encoding="utf-8")

document = Document(content=tos_text, meta={"source": DATA_PATH.name})

model = "sentence-transformers/multi-qa-mpnet-base-dot-v1"
document_store = InMemoryDocumentStore()

indexing_pipeline = Pipeline()
indexing_pipeline.add_component(
    instance=DocumentSplitter(split_by="word", split_length=150, split_overlap=30),
    name="splitter",
)
indexing_pipeline.add_component(
    instance=SentenceTransformersDocumentEmbedder(model=model),
    name="embedder",
)
indexing_pipeline.add_component(
    instance=DocumentWriter(document_store=document_store),
    name="writer",
)

indexing_pipeline.connect("splitter.documents", "embedder.documents")
indexing_pipeline.connect("embedder.documents", "writer.documents")

indexing_pipeline.run({"splitter": {"documents": [document]}})
