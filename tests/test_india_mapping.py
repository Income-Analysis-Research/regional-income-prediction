"""
Tests for India Feature Mapping

Tests correctness of:
- Feature vector generation
- State-district mapping
- Feature validation
- Synthetic data generation
"""

import unittest
import numpy as np
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.india.feature_mapping import IndiaFeatureMapper, calculate_asset_score
import pandas as pd


class TestIndiaFeatureMapping(unittest.TestCase):
    """Test suite for India feature mapping."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mapper = IndiaFeatureMapper()
        self.mapper.load_data()  # Loads synthetic data
    
    def test_feature_vector_dimension(self):
        """Test that feature vectors have correct dimension."""
        features = self.mapper.map_features('Maharashtra', 'Mumbai')
        self.assertIsNotNone(features)
        self.assertEqual(len(features), 9, "Feature vector should have 9 dimensions")
    
    def test_feature_names_order(self):
        """Test that feature names are in correct order."""
        expected_names = [
            'literacy_rate',
            'worker_participation',
            'urban_ratio',
            'avg_household_size',
            'asset_score',
            'electricity_access',
            'sanitation_access',
            'water_access',
            'nightlight_mean'
        ]
        self.assertEqual(IndiaFeatureMapper.FEATURE_NAMES, expected_names)
    
    def test_state_district_mapping(self):
        """Test state-district mapping is built correctly."""
        states = self.mapper.get_all_states()
        self.assertGreater(len(states), 0, "Should have at least one state")
        
        # Check Maharashtra has districts
        mh_districts = self.mapper.get_districts_by_state('Maharashtra')
        self.assertIn('Mumbai', mh_districts)
        self.assertIn('Pune', mh_districts)
    
    def test_feature_validation_valid(self):
        """Test validation passes for valid features."""
        valid_features = np.array([
            75.0,  # literacy_rate
            50.0,  # worker_participation
            0.6,   # urban_ratio
            4.5,   # avg_household_size
            65.0,  # asset_score
            85.0,  # electricity_access
            70.0,  # sanitation_access
            75.0,  # water_access
            0.5    # nightlight_mean
        ])
        
        self.assertTrue(self.mapper.validate_features(valid_features))
    
    def test_feature_validation_invalid_literacy(self):
        """Test validation fails for invalid literacy rate."""
        invalid_features = np.array([
            150.0,  # Invalid literacy_rate (> 100)
            50.0,
            0.6,
            4.5,
            65.0,
            85.0,
            70.0,
            75.0,
            0.5
        ])
        
        self.assertFalse(self.mapper.validate_features(invalid_features))
    
    def test_feature_validation_invalid_urban_ratio(self):
        """Test validation fails for invalid urban ratio."""
        invalid_features = np.array([
            75.0,
            50.0,
            1.5,   # Invalid urban_ratio (> 1)
            4.5,
            65.0,
            85.0,
            70.0,
            75.0,
            0.5
        ])
        
        self.assertFalse(self.mapper.validate_features(invalid_features))
    
    def test_feature_validation_nan(self):
        """Test validation fails for NaN values."""
        invalid_features = np.array([
            75.0,
            np.nan,  # NaN value
            0.6,
            4.5,
            65.0,
            85.0,
            70.0,
            75.0,
            0.5
        ])
        
        self.assertFalse(self.mapper.validate_features(invalid_features))
    
    def test_feature_validation_wrong_dimension(self):
        """Test validation fails for wrong dimension."""
        invalid_features = np.array([75.0, 50.0, 0.6])  # Only 3 features
        
        self.assertFalse(self.mapper.validate_features(invalid_features))
    
    def test_map_features_valid_district(self):
        """Test feature mapping for valid district."""
        features = self.mapper.map_features('Karnataka', 'Bangalore Urban')
        
        self.assertIsNotNone(features)
        self.assertEqual(len(features), 9)
        self.assertTrue(self.mapper.validate_features(features))
    
    def test_map_features_invalid_district(self):
        """Test feature mapping returns None for invalid district."""
        features = self.mapper.map_features('InvalidState', 'InvalidDistrict')
        self.assertIsNone(features)
    
    def test_synthetic_data_generation(self):
        """Test synthetic data is generated correctly."""
        df = self.mapper._generate_synthetic_data()
        
        self.assertGreater(len(df), 0, "Should generate at least one row")
        self.assertIn('state', df.columns)
        self.assertIn('district', df.columns)
        
        # Check all required features are present
        for feature in IndiaFeatureMapper.FEATURE_NAMES:
            self.assertIn(feature, df.columns)
    
    def test_calculate_asset_score(self):
        """Test asset score calculation."""
        test_data = pd.DataFrame({
            'tv_ownership': [0.8, 0.6, 0.9],
            'vehicle_ownership': [0.5, 0.4, 0.7],
            'refrigerator_ownership': [0.7, 0.5, 0.8]
        })
        
        scores = calculate_asset_score(test_data)
        
        self.assertEqual(len(scores), 3)
        self.assertTrue(all(0 <= score <= 100 for score in scores))
    
    def test_all_states_have_districts(self):
        """Test that all states have at least one district."""
        states = self.mapper.get_all_states()
        
        for state in states:
            districts = self.mapper.get_districts_by_state(state)
            self.assertGreater(len(districts), 0, f"{state} should have at least one district")


if __name__ == '__main__':
    unittest.main()
