"""
Embeddings / Vectorization layer.

MVP approach: use TF-IDF vectorizer from scikit-learn to create numeric vectors
for both control templates and uploaded policy clauses. This avoids heavyweight
model installs and allows deterministic matching today.

This module builds control vectors on demand from data/controls.json.
"""
import json
import os
from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np

_CONTROL_JSON = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'controls.json')
_vectorizer = None
_control_texts = None
_control_meta = None
_control_vectors = None

def _load_controls():
    global _control_texts, _control_meta
    if _control_meta is not None and _control_texts is not None:
        return
    path = os.path.abspath(_CONTROL_JSON)
    if not os.path.exists(path):
        _control_meta = []
        _control_texts = []
        return
    with open(path, 'r', encoding='utf-8') as f:
        _control_meta = json.load(f)
    texts = []
    for c in _control_meta:
        parts = []
        if c.get('title'):
            parts.append(c['title'])
        if c.get('description'):
            parts.append(c['description'])
        # include example clauses if present
        if isinstance(c.get('example_clauses'), list):
            parts.extend(c['example_clauses'])
        texts.append(' . '.join(parts))
    _control_texts = texts

def _ensure_vectorizer():
    global _vectorizer, _control_vectors
    if _vectorizer is not None and _control_vectors is not None:
        return
    _load_controls()
    if not _control_texts:
        # nothing to vectorize
        _vectorizer = TfidfVectorizer(stop_words='english', max_features=3000)
        _control_vectors = np.zeros((0, 3000))
        return
    _vectorizer = TfidfVectorizer(stop_words='english', max_features=3000)
    all_texts = _control_texts[:]  # control texts
    _vectorizer.fit(all_texts)
    _control_vectors = _vectorizer.transform(_control_texts).toarray()

def embed_texts(texts):
    """
    Return numpy array (n_texts, dim) for list of texts.
    """
    _ensure_vectorizer()
    if isinstance(texts, str):
        texts = [texts]
    if not texts:
        return np.zeros((0, _vectorizer.max_features))
    return _vectorizer.transform(texts).toarray()

def load_control_vectors_and_meta():
    _ensure_vectorizer()
    return _control_vectors, _control_meta
