"""
High-level analysis pipeline: parse -> embed -> match -> summary.
"""
from .parser import extract_clauses
from .embeddings import embed_texts, load_control_vectors_and_meta
from .matcher import match_clauses_to_controls
import os

def analyze_policy(filepath, policy_id):
    try:
        clauses = extract_clauses(filepath)
    except Exception as e:
        return {'error': f'parser_error: {e}'}
    clause_texts = [c['text'] for c in clauses] if clauses else []
    if not clause_texts:
        return {'error': 'no_text_extracted'}

    try:
        clause_vectors = embed_texts(clause_texts)
    except Exception as e:
        return {'error': f'embedding_error: {e}'}

    try:
        control_vectors, control_meta = load_control_vectors_and_meta()
    except Exception as e:
        control_vectors, control_meta = None, None

    try:
        matches = match_clauses_to_controls(clause_texts, clause_vectors, control_vectors, control_meta)
    except Exception as e:
        return {'error': f'matcher_error: {e}'}

    # summarize: controls matched and gaps
    gap_count = sum(1 for m in matches if m.get('gap'))
    matched_controls = []
    for m in matches:
        ctrl = m.get('matched_control')
        if ctrl and ctrl.get('control_id'):
            matched_controls.append({'control_id': ctrl.get('control_id'), 'title': ctrl.get('title'), 'score': m.get('score')})
    summary = {
        'policy_id': policy_id,
        'clauses_count': len(clause_texts),
        'matches': matches,
        'gaps_count': gap_count,
        'matched_controls_sample': matched_controls[:20]
    }
    return summary
