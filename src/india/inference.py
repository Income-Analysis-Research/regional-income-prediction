"""
India Inference Module

Performs inference for India district-level income predictions.

Output format:
- Relative Income Index (0-100)
- Income Level bucket (Low / Middle / Upper-Middle / High)
- Model confidence (Low / Medium / High)
- Method identifier

Note: NO absolute ₹ currency values reported.
"""

import numpy as np
from pathlib import Path
from typing import Dict, Optional, Tuple
import joblib
import logging

logger = logging.getLogger(__name__)


class IndiaIncomePredictor:
    """
    Predicts district-level relative income using trained models.
    """
    
    # Income level thresholds (normalized to 0-100 scale)
    INCOME_LEVELS = {
        'Low': (0, 35),
        'Middle': (35, 60),
        'Upper-Middle': (60, 80),
        'High': (80, 100)
    }
    
    def __init__(self, model_path: Optional[Path] = None, scaler_path: Optional[Path] = None):
        """
        Initialize predictor.
        
        Args:
            model_path: Path to trained model
            scaler_path: Path to fitted scaler
        """
        self.model = None
        self.scaler = None
        self.model_path = model_path
        self.scaler_path = scaler_path
        
        if model_path and model_path.exists():
            self.load_model(model_path, scaler_path)
    
    def load_model(self, model_path: Path, scaler_path: Path) -> None:
        """
        Load trained model and scaler.
        
        Args:
            model_path: Path to model file
            scaler_path: Path to scaler file
        """
        logger.info(f"Loading India model from {model_path}")
        self.model = joblib.load(model_path)
        
        logger.info(f"Loading scaler from {scaler_path}")
        self.scaler = joblib.load(scaler_path)
    
    def predict_raw(self, features: np.ndarray) -> float:
        """
        Get raw prediction value.
        
        Args:
            features: Feature vector (9 dimensions)
            
        Returns:
            Raw predicted value
        """
        if self.model is None or self.scaler is None:
            raise ValueError("Model and scaler must be loaded first")
        
        # Reshape if needed
        if features.ndim == 1:
            features = features.reshape(1, -1)
        
        # Scale features
        features_scaled = self.scaler.transform(features)
        
        # Predict
        prediction = self.model.predict(features_scaled)[0]
        
        return float(prediction)
    
    def normalize_to_index(self, raw_value: float, min_val: float = 10000, max_val: float = 100000) -> float:
        """
        Convert raw prediction to 0-100 Relative Income Index.
        
        Args:
            raw_value: Raw predicted value
            min_val: Minimum reference value
            max_val: Maximum reference value
            
        Returns:
            Normalized index (0-100)
        """
        # Clip to reasonable range
        raw_value = np.clip(raw_value, min_val, max_val)
        
        # Normalize to 0-100
        index = ((raw_value - min_val) / (max_val - min_val)) * 100
        
        return float(np.clip(index, 0, 100))
    
    def classify_income_level(self, index: float) -> str:
        """
        Classify income index into level bucket.
        
        Args:
            index: Relative Income Index (0-100)
            
        Returns:
            Income level string
        """
        for level, (low, high) in self.INCOME_LEVELS.items():
            if low <= index < high:
                return level
        
        return 'High'  # If >= 80
    
    def calculate_confidence(self, features: np.ndarray) -> Tuple[str, float]:
        """
        Estimate prediction confidence based on feature quality.
        
        Args:
            features: Feature vector
            
        Returns:
            Confidence level (Low/Medium/High) and numeric score (0-1)
        """
        # Check feature completeness (no missing values = higher confidence)
        completeness = 1.0 if not np.any(np.isnan(features)) else 0.5
        
        # Check feature variance (more informative features = higher confidence)
        feature_std = np.std(features)
        variance_score = min(1.0, feature_std / 30.0)  # Normalize
        
        # Combined confidence
        confidence_score = (completeness * 0.7 + variance_score * 0.3)
        
        if confidence_score >= 0.7:
            confidence_level = 'High'
        elif confidence_score >= 0.5:
            confidence_level = 'Medium'
        else:
            confidence_level = 'Low'
        
        return confidence_level, confidence_score
    
    def predict(
        self, 
        state: str, 
        district: str, 
        features: np.ndarray
    ) -> Dict[str, any]:
        """
        Full prediction pipeline for India district.
        
        Args:
            state: State name
            district: District name
            features: Feature vector (9 dimensions)
            
        Returns:
            Prediction result dictionary
        """
        logger.info(f"Predicting for {state} - {district}")
        
        # Get raw prediction
        raw_value = self.predict_raw(features)
        
        # Convert to relative index
        income_index = self.normalize_to_index(raw_value)
        
        # Classify level
        income_level = self.classify_income_level(income_index)
        
        # Calculate confidence
        confidence_level, confidence_score = self.calculate_confidence(features)
        
        result = {
            'region': 'INDIA',
            'state': state,
            'district': district,
            'income_index': round(income_index, 1),
            'income_level': income_level,
            'confidence': confidence_level,
            'confidence_score': round(confidence_score, 2),
            'method': 'Proxy-based ML',
            'disclaimer': 'India predictions use socioeconomic proxies and represent relative income indices, not absolute income.',
            'raw_prediction': round(raw_value, 2)  # For debugging, not shown to user
        }
        
        logger.info(f"Prediction: Index={income_index:.1f}, Level={income_level}, Confidence={confidence_level}")
        
        return result
    
    def predict_batch(
        self, 
        features_list: list, 
        districts: list
    ) -> list:
        """
        Batch prediction for multiple districts.
        
        Args:
            features_list: List of feature vectors
            districts: List of (state, district) tuples
            
        Returns:
            List of prediction dictionaries
        """
        results = []
        
        for features, (state, district) in zip(features_list, districts):
            result = self.predict(state, district, features)
            results.append(result)
        
        return results


def predict_india(state: str, district: str, features: np.ndarray, model_dir: Path) -> Dict[str, any]:
    """
    Convenience function for single prediction.
    
    Args:
        state: State name
        district: District name
        features: Feature vector
        model_dir: Directory containing trained models
        
    Returns:
        Prediction result dictionary
    """
    model_path = model_dir / 'india_model.pkl'
    scaler_path = model_dir / 'scaler_india.pkl'
    
    predictor = IndiaIncomePredictor(model_path, scaler_path)
    return predictor.predict(state, district, features)
