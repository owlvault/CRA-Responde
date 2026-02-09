"""Clustering service for question sampling"""

import logging
from typing import List, Dict, Any

import numpy as np
import hdbscan
from sklearn.feature_extraction.text import TfidfVectorizer

logger = logging.getLogger(__name__)


def cluster_questions_hdbscan(questions: List[str], min_cluster_size: int = 3, use_lite_mode: bool = False) -> Dict[str, Any]:
    """
    Cluster questions using HDBSCAN for intelligent sampling.
    Returns cluster assignments and representative samples from each cluster.
    """
    if len(questions) < min_cluster_size:
        return {"clusters": [-1] * len(questions), "n_clusters": 0, "method": "too_few_samples"}
    
    if use_lite_mode or len(questions) > 5000:
        logger.info(f"Using lite mode for {len(questions)} questions (random sampling)")
        return {"clusters": [-1] * len(questions), "n_clusters": 0, "method": "lite_random"}
    
    try:
        vectorizer = TfidfVectorizer(
            max_features=500,
            stop_words=None,
            ngram_range=(1, 2),
            min_df=1
        )
        tfidf_matrix = vectorizer.fit_transform(questions)
        
        clusterer = hdbscan.HDBSCAN(
            min_cluster_size=min_cluster_size,
            min_samples=1,
            metric='euclidean',
            cluster_selection_method='eom'
        )
        cluster_labels = clusterer.fit_predict(tfidf_matrix.toarray())
        
        n_clusters = len(set(cluster_labels)) - (1 if -1 in cluster_labels else 0)
        
        cluster_counts = {}
        for label in cluster_labels:
            cluster_counts[label] = cluster_counts.get(label, 0) + 1
        
        logger.info(f"HDBSCAN clustering: {n_clusters} clusters found, {cluster_counts.get(-1, 0)} noise points")
        
        return {
            "clusters": cluster_labels.tolist(),
            "n_clusters": n_clusters,
            "cluster_counts": cluster_counts,
            "method": "hdbscan"
        }
    except MemoryError:
        logger.warning("MemoryError in HDBSCAN - falling back to random sampling")
        return {"clusters": [-1] * len(questions), "n_clusters": 0, "method": "memory_fallback"}
    except Exception as e:
        logger.error(f"Error in HDBSCAN clustering: {e}")
        return {"clusters": [-1] * len(questions), "n_clusters": 0, "method": "error_fallback"}


def select_representative_samples(petitions: List[Dict], cluster_info: Dict, sample_size: int) -> List[str]:
    """
    Select representative samples from each cluster for balanced iteration sampling.
    """
    cluster_labels = cluster_info.get("clusters", [])
    n_clusters = cluster_info.get("n_clusters", 0)
    
    if n_clusters == 0 or len(cluster_labels) != len(petitions):
        indices = np.random.choice(len(petitions), min(sample_size, len(petitions)), replace=False)
        return [petitions[i]['id'] for i in indices]
    
    clusters = {}
    noise_points = []
    
    for i, (petition, label) in enumerate(zip(petitions, cluster_labels)):
        if label == -1:
            noise_points.append(petition['id'])
        else:
            if label not in clusters:
                clusters[label] = []
            clusters[label].append(petition['id'])
    
    selected_ids = []
    
    if clusters:
        total_clustered = sum(len(c) for c in clusters.values())
        samples_per_cluster = max(1, sample_size // (n_clusters + 1))
        
        for cluster_id, petition_ids in clusters.items():
            n_select = min(samples_per_cluster, len(petition_ids))
            selected = np.random.choice(petition_ids, n_select, replace=False).tolist()
            selected_ids.extend(selected)
    
    remaining_slots = sample_size - len(selected_ids)
    if remaining_slots > 0 and noise_points:
        n_noise = min(remaining_slots, len(noise_points))
        noise_selected = np.random.choice(noise_points, n_noise, replace=False).tolist()
        selected_ids.extend(noise_selected)
    
    if len(selected_ids) < sample_size:
        all_ids = [p['id'] for p in petitions]
        unselected = [pid for pid in all_ids if pid not in selected_ids]
        if unselected:
            additional = min(sample_size - len(selected_ids), len(unselected))
            additional_ids = np.random.choice(unselected, additional, replace=False).tolist()
            selected_ids.extend(additional_ids)
    
    logger.info(f"Selected {len(selected_ids)} samples from {n_clusters} clusters + {len(noise_points)} noise points")
    
    return selected_ids[:sample_size]
