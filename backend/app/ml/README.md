# Collaborative Interaction Score (CIS) ML Engine

## Overview
The `backend/app/ml` package implements the Collaborative Interaction Score (CIS) machine learning engine. It models multi-modal student interactions (forum replies, peer chat messages, assignment collaborations) as a directed network graph, computes centralities and PageRank scores, normalizes engagement metrics, classifies learners into behavioral tiers, and persists scored results to the relational database.

## Interface
- `build_graph(db: Session) -> nx.DiGraph` [cis_engine.py:build_graph]
- `compute_scores(db: Session) -> dict[int, float]` [cis_engine.py:compute_scores]
- `classify(score: float) -> str` [cis_engine.py:classify]
- `get_top_collaborators(db: Session, student_id: int, n: int = 5) -> list[dict]` [cis_engine.py:get_top_collaborators]
- `save_scores(db: Session, scores: dict[int, float]) -> None` [cis_engine.py:save_scores]

## Invariants
- Interaction edge weights are defined as: 1.0 per ForumInteraction, 0.5 per peer message count, and 2.0 per AssignmentHelp; directed edge weights are summed cumulatively [cis_engine.py:build_graph]
- Graph emptiness guard: returns empty dictionary `{}` if `graph.number_of_nodes() == 0` [cis_engine.py:compute_scores]
- Composite scoring: combines PageRank (alpha=0.85, weighted by 60.0), out-degree (weight 0.3), and in-degree (weight 0.1) [cis_engine.py:compute_scores]
- Normalization: if `max_value` and `min_value` are close (`np.isclose`), scores normalize to 100.0 (if max > 0) else 0.0; otherwise min-max normalized to `[0.0, 100.0]` [cis_engine.py:compute_scores]
- Behavioral classification tiers: score >= 75 as 'Knowledge connector', >= 45 as 'Active contributor', >= 20 as 'Occasional participant', and < 20 as 'Isolated learner' [cis_engine.py:classify]
- Collaborator selection: returns top `n` collaborators ordered by descending interaction weight with student ID ascending as tiebreaker [cis_engine.py:get_top_collaborators]
- Guard condition: returns early without executing database updates if `scores` is empty or falsy [cis_engine.py:save_scores]

## Side Effects
- Executes MySQL bulk upsert statement into `cis_scores` table (`on_duplicate_key_update` for score, label, computed_at) [cis_engine.py:save_scores]
- Commits active database transaction via `db.commit()` [cis_engine.py:save_scores]

## Verification
- Run: `pytest`
