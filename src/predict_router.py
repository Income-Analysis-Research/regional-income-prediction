"""
Unified Prediction Router

Routes predictions to US or India pipelines based on region parameter.

Usage:
    result = predict(region='US', zip_code='10001', method='hybrid')
    result = predict(region='INDIA', state='Maharashtra', district='Mumbai')
"""

import numpy as np
from pathlib import Path
from typing import Dict, Optional

# US imports (existing)
try:
    from src.modeling import ModelTrainer
    from src.features import FeatureEngineer
except ImportError:
    pass

# India imports (new)
from src.india.feature_mapping import IndiaFeatureMapper
from src.india.inference import IndiaIncomePredictor


def predict_us(zip_code: str, method: str = 'hybrid') -> Dict:
    """
    Predict income for US ZIP code (existing functionality).
    
    Args:
        zip_code: 5-digit US ZIP code
        method: Prediction method (traditional / ml / hybrid)
        
    Returns:
        US prediction result dictionary
    """
    # This is a placeholder - actual implementation would call existing US prediction logic
    # The actual API routes already handle this
    raise NotImplementedError("Use existing API routes for US predictions: /api/predict-{method}")


def predict_india(state: str, district: str, model_dir: Optional[Path] = None) -> Dict:
    """
    Predict income for India district.
    
    Args:
        state: State name
        district: District name
        model_dir: Directory containing trained models
        
    Returns:
        India prediction result dictionary
    """
    if model_dir is None:
        model_dir = Path(__file__).parent.parent / 'models'
    
    # Initialize mapper and predictor
    mapper = IndiaFeatureMapper()
    mapper.load_data()
    
    predictor = IndiaIncomePredictor(
        model_path=model_dir / 'india_model.pkl',
        scaler_path=model_dir / 'scaler_india.pkl'
    )
    
    # Map state + district to features
    features = mapper.map_features(state, district)
    
    if features is None:
        return {
            'success': False,
            'error': f'District not found: {state} - {district}',
            'available_states': mapper.get_all_states()
        }
    
    # Validate features
    if not mapper.validate_features(features):
        return {
            'success': False,
            'error': 'Invalid feature values detected'
        }
    
    # Predict
    result = predictor.predict(state, district, features)
    
    return {
        'success': True,
        'data': result
    }


def predict(region: str, **kwargs) -> Dict:
    """
    Unified prediction interface.
    
    Args:
        region: 'US' or 'INDIA'
        **kwargs: Region-specific parameters
            For US: zip_code, method
            For INDIA: state, district
            
    Returns:
        Prediction result dictionary
        
    Examples:
        >>> predict(region='US', zip_code='10001', method='hybrid')
        >>> predict(region='INDIA', state='Maharashtra', district='Mumbai')
    """
    region = region.upper()
    
    if region == 'US':
        zip_code = kwargs.get('zip_code')
        method = kwargs.get('method', 'hybrid')
        
        if not zip_code:
            return {'success': False, 'error': 'zip_code required for US predictions'}
        
        return predict_us(zip_code, method)
    
    elif region == 'INDIA':
        state = kwargs.get('state')
        district = kwargs.get('district')
        
        if not state or not district:
            return {'success': False, 'error': 'state and district required for India predictions'}
        
        return predict_india(state, district)
    
    else:
        return {
            'success': False,
            'error': f'Unknown region: {region}. Supported: US, INDIA'
        }


# Convenience functions
def get_available_states_india() -> list:
    """Get list of available Indian states."""
    mapper = IndiaFeatureMapper()
    mapper.load_data()
    return mapper.get_all_states()


def get_districts_by_state_india(state: str) -> list:
    """Get districts for a given Indian state."""
    mapper = IndiaFeatureMapper()
    mapper.load_data()
    return mapper.get_districts_by_state(state)
