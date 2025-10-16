"""FAISS index manager for vector similarity search."""

import os
import json
import pathlib
from typing import List, Dict, Any, Optional, Tuple

import numpy as np
import faiss

from app.core.config import settings


class FaissIndexManager:
    """Manage FAISS indexes per logical `index_name` with persistence."""

    def __init__(self, base_dir: Optional[str] = None):
        self.base_dir = base_dir or os.path.join(os.getcwd(), "faiss_indexes")
        self.dimension = settings.vector_dimension
        self._indexes: Dict[str, faiss.Index] = {}
        self._id_maps: Dict[str, faiss.IndexIDMap2] = {}
        self._metas: Dict[str, Dict[int, Dict[str, Any]]] = {}
        pathlib.Path(self.base_dir).mkdir(parents=True, exist_ok=True)

    def _index_paths(self, index_name: str, user_id: str = None) -> Tuple[str, str]:
        if user_id:
            index_path = os.path.join(self.base_dir, f"user_{user_id}_{index_name}.faiss")
            meta_path = os.path.join(self.base_dir, f"user_{user_id}_{index_name}.meta.json")
        else:
            index_path = os.path.join(self.base_dir, f"{index_name}.faiss")
            meta_path = os.path.join(self.base_dir, f"{index_name}.meta.json")
        return index_path, meta_path

    def _create_index(self, use_ivf: bool = False, nlist: int = 1024) -> faiss.Index:
        if use_ivf:
            quantizer = faiss.IndexFlatIP(self.dimension)
            index = faiss.IndexIVFFlat(quantizer, self.dimension, nlist, faiss.METRIC_INNER_PRODUCT)
        else:
            index = faiss.IndexFlatIP(self.dimension)
        return index

    def load(self, index_name: str, user_id: str = None) -> None:
        """Load an index and metadata from disk if present; else create new."""
        index_path, meta_path = self._index_paths(index_name, user_id)
        if os.path.exists(index_path):
            # Load existing index directly as IDMap (it should already be wrapped)
            try:
                id_map = faiss.read_index(index_path)
                # Check if it's already an IDMap
                if hasattr(id_map, 'id_map'):
                    self._id_maps[index_name] = id_map
                    self._indexes[index_name] = id_map.id_map
                else:
                    # If it's a raw index, create a new IDMap wrapper
                    self._indexes[index_name] = id_map
                    self._id_maps[index_name] = faiss.IndexIDMap2(id_map)
            except Exception:
                # If loading fails, create fresh index
                index = self._create_index(use_ivf=False)
                self._indexes[index_name] = index
                self._id_maps[index_name] = faiss.IndexIDMap2(index)
        else:
            # Create new index
            index = self._create_index(use_ivf=False)
            self._indexes[index_name] = index
            self._id_maps[index_name] = faiss.IndexIDMap2(index)
        
        # Load metadata
        if os.path.exists(meta_path):
            try:
                with open(meta_path, "r", encoding="utf-8") as f:
                    self._metas[index_name] = {int(k): v for k, v in json.load(f).items()}
            except (json.JSONDecodeError, ValueError, KeyError) as e:
                print(f"Warning: Corrupted metadata file for {index_name}, starting fresh: {e}")
                self._metas[index_name] = {}
        else:
            self._metas[index_name] = {}

    def save(self, index_name: str, user_id: str = None) -> None:
        """Persist index and metadata to disk."""
        if index_name not in self._id_maps:
            return
        index_path, meta_path = self._index_paths(index_name, user_id)
        # Save the IDMap (not the raw index)
        faiss.write_index(self._id_maps[index_name], index_path)
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump({str(k): v for k, v in self._metas[index_name].items()}, f)

    def ensure_loaded(self, index_name: str, user_id: str = None) -> None:
        if index_name not in self._indexes:
            self.load(index_name, user_id)
    
    def cleanup_corrupted_files(self, index_name: str) -> None:
        """Remove corrupted FAISS files and start fresh."""
        index_path, meta_path = self._index_paths(index_name)
        if os.path.exists(index_path):
            try:
                os.remove(index_path)
                print(f"Removed corrupted FAISS index: {index_path}")
            except Exception as e:
                print(f"Could not remove corrupted index file: {e}")
        if os.path.exists(meta_path):
            try:
                os.remove(meta_path)
                print(f"Removed corrupted metadata: {meta_path}")
            except Exception as e:
                print(f"Could not remove corrupted metadata file: {e}")
        # Reset in-memory state
        if index_name in self._indexes:
            del self._indexes[index_name]
        if index_name in self._id_maps:
            del self._id_maps[index_name]
        if index_name in self._metas:
            del self._metas[index_name]

    def reset(self, index_name: str, use_ivf: bool = False, nlist: int = 1024) -> None:
        """Drop any existing in-memory index and create a fresh one."""
        index = self._create_index(use_ivf=use_ivf, nlist=nlist)
        self._indexes[index_name] = index
        self._id_maps[index_name] = faiss.IndexIDMap2(index)
        self._metas[index_name] = {}
        # Remove old files
        index_path, meta_path = self._index_paths(index_name)
        if os.path.exists(index_path):
            os.remove(index_path)
        if os.path.exists(meta_path):
            os.remove(meta_path)

    def add(self, index_name: str, embeddings: List[List[float]], metas: List[Dict[str, Any]], user_id: str = None) -> int:
        """Add vectors with metadata; returns number added.
        Assigns int64 ids; stores metadata keyed by id.
        """
        self.ensure_loaded(index_name)
        if not embeddings:
            return 0
        vectors = np.asarray(embeddings, dtype="float32")
        # Normalize for cosine similarity using inner product
        norms = np.linalg.norm(vectors, axis=1, keepdims=True) + 1e-12
        vectors = (vectors / norms).astype("float32")
        id_map = self._id_maps[index_name]
        start_id = max(self._metas[index_name].keys(), default=0) + 1
        ids = np.arange(start_id, start_id + vectors.shape[0], dtype="int64")
        id_map.add_with_ids(vectors, ids)
        for i, _id in enumerate(ids):
            self._metas[index_name][_id] = metas[i] if i < len(metas) else {}
        return vectors.shape[0]

    def search(self, index_name: str, query_embedding: List[float], top_k: int = 5, user_id: str = None) -> List[Dict[str, Any]]:
        """Search nearest neighbors; returns list of {id, score, meta}."""
        try:
            self.ensure_loaded(index_name)
            if not self._indexes[index_name].is_trained and isinstance(self._indexes[index_name], faiss.IndexIVF):
                raise RuntimeError("IVF index not trained. Rebuild or train with data.")
            q = np.asarray([query_embedding], dtype="float32")
            q = q / (np.linalg.norm(q, axis=1, keepdims=True) + 1e-12)
            D, I = self._id_maps[index_name].search(q, top_k)
            results: List[Dict[str, Any]] = []
            for score, _id in zip(D[0].tolist(), I[0].tolist()):
                if _id == -1:
                    continue
                meta = self._metas[index_name].get(_id, {})
                results.append({"id": int(_id), "score": float(score), "meta": meta})
            return results
        except Exception as e:
            print(f"FAISS search error for {index_name}: {e}")
            # Clean up corrupted files and return empty results
            self.cleanup_corrupted_files(index_name)
            return []

    def rebuild_from(self, index_name: str, embeddings: List[List[float]], metas: List[Dict[str, Any]], use_ivf: bool = False, nlist: int = 1024, user_id: str = None) -> int:
        """Rebuild entire index from given vectors and metadata."""
        self.reset(index_name, use_ivf=use_ivf, nlist=nlist)
        count = self.add(index_name, embeddings, metas)
        # Train IVF if applicable
        if isinstance(self._indexes[index_name], faiss.IndexIVF):
            vecs = np.asarray(embeddings, dtype="float32")
            vecs = vecs / (np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-12)
            self._indexes[index_name].train(vecs)
        self.save(index_name)
        return count


# Global instance
faiss_manager = FaissIndexManager()
