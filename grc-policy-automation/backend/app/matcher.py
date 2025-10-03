"""
Matcher computes similarity between clause vectors and control vectors.
"""
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

THRESH = 0.45  # tuned for TF-IDF based similarity

def match_clauses_to_controls(clause_texts, clause_vectors, control_vectors, control_meta):
    """
    Returns list of match dicts for each clause.
    Each item contains matched control, score, and gap flag.
    """
    results = []
    # handle empty controls gracefully
    if control_vectors is None or control_vectors.shape[0] == 0:
        for i, text in enumerate(clause_texts):
            results.append({
                'clause_index': i,
                'clause_text': text[:600],
                'matched_control': None,
                'score': 0.0,
                'gap': True
            })
        return results

    sims = cosine_similarity(clause_vectors, control_vectors)  # (n_clauses, n_controls)
    for i in range(sims.shape[0]):
        row = sims[i]
        top_idx = int(row.argmax())
        top_score = float(row[top_idx])
        matched_control = control_meta[top_idx] if control_meta and len(control_meta) > top_idx else None
        gap = top_score < THRESH
        results.append({
            'clause_index': i,
            'clause_text': clause_texts[i][:600],
            'matched_control': matched_control,
            'score': round(top_score, 4),
            'gap': bool(gap)
        })
    return results
