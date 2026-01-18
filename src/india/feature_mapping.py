"""
India Feature Mapping Module

Maps district-level socioeconomic data to feature vectors for income prediction.

Features used (9 total):
- literacy_rate: District literacy rate (%)
- worker_participation: Labor force participation rate (%)
- urban_ratio: Urban population ratio (0-1)
- avg_household_size: Average household size
- asset_score: Composite asset ownership score (0-100)
- electricity_access: % households with electricity
- sanitation_access: % households with sanitation
- water_access: % households with piped water
- nightlight_mean: Normalized nighttime light intensity (0-1)

Note: NO PIN codes used. District-level aggregation only.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class IndiaFeatureMapper:
    """
    Maps raw district data to ML-ready feature vectors.
    """
    
    FEATURE_NAMES = [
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
    
    def __init__(self, data_path: Optional[Path] = None):
        """
        Initialize mapper.
        
        Args:
            data_path: Path to processed India district data
        """
        self.data_path = data_path
        self.data = None
        self.state_district_mapping = {}
    
    def load_data(self) -> pd.DataFrame:
        """
        Load preprocessed India district data.
        
        Returns:
            DataFrame with district-level features
        """
        if self.data_path is None or not self.data_path.exists():
            logger.warning("No India data found. Using synthetic data for demo.")
            return self._generate_synthetic_data()
        
        logger.info(f"Loading India data from {self.data_path}")
        self.data = pd.read_csv(self.data_path)
        
        # Build state-district mapping
        self._build_mapping()
        
        return self.data
    
    def _build_mapping(self) -> None:
        """Build state -> district lookup dictionary."""
        if self.data is None:
            return
        
        for _, row in self.data.iterrows():
            state = row['state']
            district = row['district']
            
            if state not in self.state_district_mapping:
                self.state_district_mapping[state] = []
            
            if district not in self.state_district_mapping[state]:
                self.state_district_mapping[state].append(district)
    
    def get_districts_by_state(self, state: str) -> List[str]:
        """
        Get all districts for a given state.
        
        Args:
            state: State name
            
        Returns:
            List of district names
        """
        return self.state_district_mapping.get(state, [])
    
    def get_all_states(self) -> List[str]:
        """Get list of all states."""
        return sorted(self.state_district_mapping.keys())
    
    def map_features(self, state: str, district: str) -> Optional[np.ndarray]:
        """
        Map state + district to feature vector.
        
        Args:
            state: State name
            district: District name
            
        Returns:
            Feature vector (9 dimensions) or None if not found
        """
        if self.data is None:
            self.load_data()
        
        # Find matching row
        mask = (self.data['state'] == state) & (self.data['district'] == district)
        matches = self.data[mask]
        
        if matches.empty:
            logger.warning(f"No data for {state} - {district}")
            return None
        
        # Extract features in correct order
        features = matches[self.FEATURE_NAMES].values[0]
        return features
    
    def validate_features(self, features: np.ndarray) -> bool:
        """
        Validate feature vector.
        
        Args:
            features: Feature vector
            
        Returns:
            True if valid, False otherwise
        """
        if features is None or len(features) != 9:
            return False
        
        # Check for NaNs
        if np.any(np.isnan(features)):
            return False
        
        # Check reasonable ranges
        if features[0] < 0 or features[0] > 100:  # literacy_rate
            return False
        if features[2] < 0 or features[2] > 1:    # urban_ratio
            return False
        if features[8] < 0 or features[8] > 1:    # nightlight_mean
            return False
        
        return True
    
    def _generate_synthetic_data(self) -> pd.DataFrame:
        """
        Generate synthetic district data for demo/testing.
        
        Returns:
            DataFrame with synthetic district data
        """
        logger.info("Generating synthetic India district data")
        
        states = ['Maharashtra', 'Karnataka', 'Tamil Nadu', 'Kerala', 'Gujarat', 
                  'Rajasthan', 'Uttar Pradesh', 'West Bengal', 'Delhi']
        
        districts_per_state = {
            'Maharashtra': ['Mumbai', 'Pune', 'Nagpur', 'Nashik'],
            'Karnataka': ['Bangalore Urban', 'Mysore', 'Mangalore'],
            'Tamil Nadu': ['Chennai', 'Coimbatore', 'Madurai'],
            'Kerala': ['Thiruvananthapuram', 'Kochi', 'Kozhikode'],
            'Gujarat': ['Ahmedabad', 'Surat', 'Vadodara'],
            'Rajasthan': ['Jaipur', 'Jodhpur', 'Udaipur'],
            'Uttar Pradesh': ['Lucknow', 'Kanpur', 'Agra', 'Varanasi'],
            'West Bengal': ['Kolkata', 'Howrah', 'Darjeeling'],
            'Delhi': ['Central Delhi', 'South Delhi', 'North Delhi']
        }
        
        rows = []
        np.random.seed(42)
        
        for state, districts in districts_per_state.items():
            # State-level baseline (higher for developed states)
            state_factor = np.random.uniform(0.7, 1.3)
            
            for district in districts:
                # District variation
                district_factor = np.random.uniform(0.85, 1.15)
                combined = state_factor * district_factor
                
                row = {
                    'state': state,
                    'district': district,
                    'literacy_rate': min(95, max(40, 70 + combined * 15)),
                    'worker_participation': min(70, max(30, 45 + combined * 10)),
                    'urban_ratio': min(0.95, max(0.1, 0.4 + combined * 0.3)),
                    'avg_household_size': max(3.0, min(6.5, 5.5 - combined * 0.8)),
                    'asset_score': min(95, max(20, 50 + combined * 25)),
                    'electricity_access': min(100, max(50, 75 + combined * 15)),
                    'sanitation_access': min(100, max(30, 60 + combined * 20)),
                    'water_access': min(100, max(35, 55 + combined * 25)),
                    'nightlight_mean': min(0.95, max(0.05, 0.3 + combined * 0.35))
                }
                rows.append(row)
        
        df = pd.DataFrame(rows)
        
        # Build mapping for synthetic data
        self.data = df
        self._build_mapping()
        
        return df


def calculate_asset_score(df: pd.DataFrame) -> pd.Series:
    """
    Calculate composite asset score from census data.
    
    Expected columns: tv_ownership, vehicle_ownership, refrigerator_ownership, etc.
    
    Args:
        df: DataFrame with asset ownership columns
        
    Returns:
        Asset score series (0-100)
    """
    asset_columns = [col for col in df.columns if 'ownership' in col.lower()]
    
    if not asset_columns:
        return pd.Series(50.0, index=df.index)  # Default medium score
    
    # Average across available assets, scale to 0-100
    asset_score = df[asset_columns].mean(axis=1) * 100
    return asset_score.clip(0, 100)
