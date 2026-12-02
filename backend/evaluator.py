"""
Semaine 3 — Module d'Évaluation Quantitative du Pipeline RAG.
Calcule les métriques de récupération documentaire (Recall@1, Recall@K, MRR, latence moyenne)
sur un jeu de requêtes d'ingénierie croisant datasheets PDF et datasets CSV/JSON.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

from backend.vectorizer import SemanticVectorStore


@dataclass
class BenchmarkCase:
    case_id: str
    category: str
    question: str
    expected_doc_substr: str
    expected_source_ref: str


DEFAULT_BENCHMARK_SUITE: list[BenchmarkCase] = [
    BenchmarkCase(
        case_id="T-01",
        category="Spécifications Électriques (Datasheet PDF)",
        question="Quelles sont les limites de tension d'alimentation VDD et pourquoi le BME280 n'est pas tolérant au 5V ?",
        expected_doc_substr="BME280_Datasheet",
        expected_source_ref="Page 1",
    ),
    BenchmarkCase(
        case_id="T-02",
        category="Brochage & Bus I2C (Datasheet PDF)",
        question="Comment sélectionner l'adresse I2C 0x76 ou 0x77 avec la broche SDO et quelles résistances pull-up câbler ?",
        expected_doc_substr="BME280_Datasheet",
        expected_source_ref="Page 2",
    ),
    BenchmarkCase(
        case_id="T-03",
        category="Registres Internes & Débogage (Datasheet PDF)",
        question="Quel est l'ordre d'écriture obligatoire entre les registres 0xF2 (ctrl_hum) et 0xF4 (ctrl_meas) ?",
        expected_doc_substr="BME280_Datasheet",
        expected_source_ref="Page 3",
    ),
    BenchmarkCase(
        case_id="T-04",
        category="Anomalie Thermique (Dataset CSV)",
        question="Quelle erreur de température et quel courant observe-t-on lors de l'auto-échauffement dans l'essai EXP-06 ?",
        expected_doc_substr="BME280_Dataset_Essais",
        expected_source_ref="Ligne 6 (EXP-06)",
    ),
    BenchmarkCase(
        case_id="T-05",
        category="Précision Altimétrique Drone (Dataset CSV)",
        question="Quel bruit RMS en pression obtient-on pour le maintien d'altitude drone avec filtre IIR 16 dans l'essai EXP-05 ?",
        expected_doc_substr="BME280_Dataset_Essais",
        expected_source_ref="Ligne 5 (EXP-05)",
    ),
    BenchmarkCase(
        case_id="T-06",
        category="Arbitrage Multi-Composants (Dataset JSON)",
        question="Quelle alternative compatible 5V natif choisir entre BME280, BMP280 et Sensirion SHT31-D ?",
        expected_doc_substr="Comparatif_Composants",
        expected_source_ref="SENSIRION-SHT31-D",
    ),
]


def evaluate_rag_retrieval(store: SemanticVectorStore, top_k: int = 3) -> dict[str, Any]:
    """Exécute la campagne de benchmark Semaine 3 et calcule Recall@1, Recall@K, MRR et latence moyenne."""
    results: list[dict[str, Any]] = []
    hits_at_1 = 0
    hits_at_k = 0
    reciprocal_ranks: list[float] = []
    total_latency_ms = 0.0

    for case in DEFAULT_BENCHMARK_SUITE:
        t0 = time.perf_counter()
        passages = store.search(case.question, top_k=top_k)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        total_latency_ms += elapsed_ms

        matched_rank = 0
        for idx, p in enumerate(passages, start=1):
            doc_match = case.expected_doc_substr.lower() in p.chunk.doc_name.lower()
            ref_match = (
                case.expected_source_ref.lower() in p.chunk.source_ref.lower()
                or case.expected_source_ref.lower() in p.chunk.content.lower()
            )
            if doc_match and ref_match:
                matched_rank = idx
                break

        if matched_rank == 1:
            hits_at_1 += 1
        if matched_rank > 0:
            hits_at_k += 1
            reciprocal_ranks.append(1.0 / matched_rank)
        else:
            reciprocal_ranks.append(0.0)

        top_hit = passages[0] if passages else None
        results.append(
            {
                "case_id": case.case_id,
                "category": case.category,
                "question": case.question,
                "expected": f"{case.expected_doc_substr} — {case.expected_source_ref}",
                "retrieved_top1": (
                    f"{top_hit.chunk.doc_name} — {top_hit.chunk.source_ref}"
                    if top_hit
                    else "Aucun"
                ),
                "top1_score": round(top_hit.similarity_score, 4) if top_hit else 0.0,
                "matched_rank": matched_rank,
                "latency_ms": round(elapsed_ms, 2),
                "passed": matched_rank > 0,
            }
        )

    n = len(DEFAULT_BENCHMARK_SUITE)
    return {
        "total_cases": n,
        "top_k": top_k,
        "recall_at_1": round(hits_at_1 / n, 4) if n else 0.0,
        "recall_at_k": round(hits_at_k / n, 4) if n else 0.0,
        "mrr": round(sum(reciprocal_ranks) / n, 4) if n else 0.0,
        "avg_latency_ms": round(total_latency_ms / n, 2) if n else 0.0,
        "vector_dimension": store.vector_dimension,
        "embedding_backend": store.embedding_backend_name,
        "cases": results,
    }
