import os
import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions
from src.config import config, logger
from typing import List, Dict, Any, Optional

# Setup Embedding Function using sentence-transformers
embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")

class VectorStore:
    """Manages the ChromaDB vector store interactions."""
    
    def __init__(self, is_test: bool = False):
        if is_test:
            self.client = chromadb.EphemeralClient()
            self.collection_name = "test_collection"
        else:
            self.client = chromadb.PersistentClient(path=config.db_path, settings=Settings(anonymized_telemetry=False))
            self.collection_name = config.db_collection_name
            
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            embedding_function=embedding_fn
        )
        if not is_test:
            self._ingest_sample_data()

    def _ingest_sample_data(self):
        """Auto-create collection and ingest sample data on startup."""
        if self.collection.count() > 0:
            logger.info("ChromaDB collection already populated.")
            return

        logger.info("Auto-generating 150 AI Research Snippets into ChromaDB...")
        
        topics = ["Deep Learning", "Machine Learning", "NLP", "Computer Vision", "Reinforcement Learning"]
        sub_topics = ["Transformers", "CNNs", "GANs", "RNNs", "Q-Learning", "Diffusion Models", "Autoencoders", "SVMs", "Random Forests", "LLMs"]
        applications = ["healthcare", "finance", "autonomous driving", "robotics", "cybersecurity", "natural language translation"]
        
        samples = []
        doc_id = 1
        for t in topics:
            for st in sub_topics:
                for app in applications:
                    if doc_id > 150:
                        break
                    text = f"State-of-the-art research in {t} actively applies {st} to drastically improve accuracy and safety in {app}. Empirical trials indicate a 40% improvement over classical baselines via optimized parameter fine-tuning."
                    samples.append({
                        "id": f"ai_doc_{doc_id}",
                        "text": text,
                        "metadata": {"source": "ai_synthetic_dataset", "date": "2026-04-08", "topic": t}
                    })
                    doc_id += 1
        
        ids = [doc["id"] for doc in samples]
        texts = [doc["text"] for doc in samples]
        metadatas = [doc["metadata"] for doc in samples]
        
        try:
            self.collection.add(
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"Ingested {len(samples)} sample documents.")
        except Exception as e:
            logger.error(f"Failed to ingest sample data: {e}")

    def search(self, queries: List[str], n_results: int = 3, metadata_filter: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Hybrid search simulation. Performs dense search for each query and aggregates results.
        Allows metadata filtering by date/source.
        """
        try:
            results = self.collection.query(
                query_texts=queries,
                n_results=n_results,
                where=metadata_filter
            )
            
            # Aggregate and deduplicate based on IDs
            seen_ids = set()
            formatted_results = []
            
            if results["documents"]:
                for doc_layer, meta_layer, id_layer in zip(results["documents"], results["metadatas"], results["ids"]):
                    for doc, meta, doc_id in zip(doc_layer, meta_layer, id_layer):
                        if doc_id not in seen_ids:
                            seen_ids.add(doc_id)
                            formatted_results.append({
                                "id": doc_id,
                                "text": doc,
                                "metadata": meta
                            })
            return formatted_results
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []

# Singleton instance
db = VectorStore()
