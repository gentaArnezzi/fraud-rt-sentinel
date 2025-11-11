"""Drift monitoring with PSI (Population Stability Index) and KS (Kolmogorov-Smirnov) tests."""
import numpy as np
from typing import Dict, List, Any, Optional
from collections import Counter
import logging

logger = logging.getLogger(__name__)


def calculate_psi(expected: List[float], actual: List[float], bins: int = 10) -> float:
    """
    Calculate Population Stability Index (PSI) between two distributions.
    
    PSI thresholds:
    - PSI < 0.1: No significant population change (GREEN)
    - 0.1 <= PSI < 0.25: Moderate population change (AMBER)
    - PSI >= 0.25: Significant population change (RED)
    
    Args:
        expected: Baseline distribution (list of values)
        actual: Current distribution (list of values)
        bins: Number of bins for histogram
        
    Returns:
        PSI value (float)
    """
    if not expected or not actual:
        return 0.0
    
    # Convert to numpy arrays
    expected_arr = np.array(expected)
    actual_arr = np.array(actual)
    
    # Create bins based on expected distribution
    min_val = min(min(expected_arr), min(actual_arr))
    max_val = max(max(expected_arr), max(actual_arr))
    
    # Avoid division by zero
    if max_val == min_val:
        return 0.0
    
    bin_edges = np.linspace(min_val, max_val, bins + 1)
    
    # Calculate histograms
    expected_hist, _ = np.histogram(expected_arr, bins=bin_edges)
    actual_hist, _ = np.histogram(actual_arr, bins=bin_edges)
    
    # Normalize to probabilities
    expected_prob = expected_hist / len(expected) if len(expected) > 0 else expected_hist
    actual_prob = actual_hist / len(actual) if len(actual) > 0 else actual_hist
    
    # Avoid log(0) by adding small epsilon
    epsilon = 1e-10
    expected_prob = expected_prob + epsilon
    actual_prob = actual_prob + epsilon
    
    # Normalize again after adding epsilon
    expected_prob = expected_prob / expected_prob.sum()
    actual_prob = actual_prob / actual_prob.sum()
    
    # Calculate PSI
    psi = np.sum((actual_prob - expected_prob) * np.log(actual_prob / expected_prob))
    
    return float(psi)


def calculate_ks(expected: List[float], actual: List[float]) -> float:
    """
    Calculate Kolmogorov-Smirnov statistic between two distributions.
    
    KS statistic ranges from 0 to 1:
    - KS < 0.1: Distributions are similar (GREEN)
    - 0.1 <= KS < 0.2: Moderate difference (AMBER)
    - KS >= 0.2: Significant difference (RED)
    
    Args:
        expected: Baseline distribution (list of values)
        actual: Current distribution (list of values)
        
    Returns:
        KS statistic (float)
    """
    if not expected or not actual:
        return 0.0
    
    # Convert to numpy arrays and sort
    expected_sorted = np.sort(np.array(expected))
    actual_sorted = np.sort(np.array(actual))
    
    # Calculate empirical CDFs
    n_expected = len(expected_sorted)
    n_actual = len(actual_sorted)
    
    # Combine and sort all values
    all_values = np.sort(np.concatenate([expected_sorted, actual_sorted]))
    
    # Calculate CDF at each point
    cdf_expected = np.array([np.sum(expected_sorted <= x) / n_expected for x in all_values])
    cdf_actual = np.array([np.sum(actual_sorted <= x) / n_actual for x in all_values])
    
    # Calculate KS statistic (maximum difference)
    ks = np.max(np.abs(cdf_expected - cdf_actual))
    
    return float(ks)


def get_psi_status(psi: float) -> str:
    """Get status based on PSI value."""
    if psi < 0.1:
        return "GREEN"
    elif psi < 0.25:
        return "AMBER"
    else:
        return "RED"


def get_ks_status(ks: float) -> str:
    """Get status based on KS statistic."""
    if ks < 0.1:
        return "GREEN"
    elif ks < 0.2:
        return "AMBER"
    else:
        return "RED"


class DriftMonitor:
    """Monitor data drift for transaction features."""
    
    def __init__(self):
        """Initialize drift monitor."""
        self.features_to_monitor = [
            "amount",
            "is_crypto_merchant",  # Will be converted to 0/1
        ]
    
    def extract_feature_values(self, transactions: List[Dict[str, Any]], feature: str) -> List[float]:
        """Extract feature values from transactions."""
        values = []
        for tx in transactions:
            value = tx.get(feature)
            if value is None:
                continue
            
            # Convert boolean to numeric
            if isinstance(value, bool):
                value = 1.0 if value else 0.0
            
            # Convert to float
            try:
                values.append(float(value))
            except (ValueError, TypeError):
                continue
        
        return values
    
    def calculate_drift_metrics(
        self,
        baseline_transactions: List[Dict[str, Any]],
        current_transactions: List[Dict[str, Any]],
        feature: str
    ) -> Dict[str, Any]:
        """
        Calculate drift metrics (PSI and KS) for a feature.
        
        Args:
            baseline_transactions: Baseline transaction data
            current_transactions: Current transaction data
            feature: Feature name to monitor
            
        Returns:
            Dictionary with PSI, KS, and status
        """
        baseline_values = self.extract_feature_values(baseline_transactions, feature)
        current_values = self.extract_feature_values(current_transactions, feature)
        
        if not baseline_values or not current_values:
            return {
                "feature": feature,
                "psi": 0.0,
                "ks": 0.0,
                "psi_status": "GREEN",
                "ks_status": "GREEN",
                "baseline_count": len(baseline_values),
                "current_count": len(current_values),
            }
        
        # Calculate PSI
        psi = calculate_psi(baseline_values, current_values)
        psi_status = get_psi_status(psi)
        
        # Calculate KS
        ks = calculate_ks(baseline_values, current_values)
        ks_status = get_ks_status(ks)
        
        return {
            "feature": feature,
            "psi": psi,
            "ks": ks,
            "psi_status": psi_status,
            "ks_status": ks_status,
            "baseline_count": len(baseline_values),
            "current_count": len(current_values),
            "baseline_mean": float(np.mean(baseline_values)) if baseline_values else 0.0,
            "current_mean": float(np.mean(current_values)) if current_values else 0.0,
        }

