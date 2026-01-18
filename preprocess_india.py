"""
Preprocess India District Data

Loads raw India district-level data and prepares it for training.

Expected raw data structure:
- State name
- District name
- Demographic features (literacy, worker participation, etc.)
- Infrastructure features
- Nighttime lights data

Output: Processed CSV with 9 features per district
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.india.feature_mapping import IndiaFeatureMapper, calculate_asset_score
from src.logger import get_logger

logger = get_logger(__name__)

# Paths
BASE_DIR = Path(__file__).parent
DATA_INDIA_RAW = BASE_DIR / 'data_india_raw'
DATA_INDIA_PROCESSED = BASE_DIR / 'data_india_processed'

# Create output directory
DATA_INDIA_PROCESSED.mkdir(parents=True, exist_ok=True)


def load_raw_india_data() -> pd.DataFrame:
    """
    Load raw India district data from CSV files.
    
    Returns:
        Combined DataFrame with all raw features
    """
    logger.info("Loading raw India data...")
    
    # Check if raw data exists
    raw_files = list(DATA_INDIA_RAW.glob('*.csv'))
    
    if not raw_files:
        logger.warning("No raw India data found. Using synthetic data.")
        mapper = IndiaFeatureMapper()
        return mapper._generate_synthetic_data()
    
    # Load and merge raw files
    # TODO: Implement actual data loading when real datasets are available
    # Expected files:
    # - census_district.csv
    # - infrastructure_district.csv
    # - nightlights_district.csv
    
    logger.info(f"Found {len(raw_files)} raw data files")
    
    # Placeholder: Load first file
    df = pd.read_csv(raw_files[0])
    
    return df


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean and validate raw data.
    
    Args:
        df: Raw DataFrame
        
    Returns:
        Cleaned DataFrame
    """
    logger.info("Cleaning data...")
    
    initial_rows = len(df)
    
    # Remove duplicates
    df = df.drop_duplicates(subset=['state', 'district'])
    
    # Remove rows with missing critical fields
    df = df.dropna(subset=['state', 'district'])
    
    # Handle missing numerical values (impute with median)
    numerical_cols = df.select_dtypes(include=[np.number]).columns
    for col in numerical_cols:
        if df[col].isna().any():
            median_val = df[col].median()
            df[col].fillna(median_val, inplace=True)
            logger.info(f"Imputed {col} with median: {median_val:.2f}")
    
    logger.info(f"Cleaned: {initial_rows} -> {len(df)} rows")
    
    return df


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Engineer required features for India model.
    
    Args:
        df: Cleaned DataFrame
        
    Returns:
        DataFrame with engineered features
    """
    logger.info("Engineering features...")
    
    # Calculate asset score if not present
    if 'asset_score' not in df.columns:
        df['asset_score'] = calculate_asset_score(df)
    
    # Ensure all required features exist
    required_features = IndiaFeatureMapper.FEATURE_NAMES
    
    for feature in required_features:
        if feature not in df.columns:
            logger.warning(f"Missing feature: {feature}. Using default value.")
            # Add default value based on feature type
            if 'rate' in feature or 'ratio' in feature:
                df[feature] = 0.5
            elif 'access' in feature:
                df[feature] = 70.0
            elif 'household_size' in feature:
                df[feature] = 4.5
            elif 'nightlight' in feature:
                df[feature] = 0.3
            elif 'score' in feature:
                df[feature] = 50.0
            else:
                df[feature] = 0.0
    
    # Select only required columns
    output_cols = ['state', 'district'] + required_features
    
    # Add target variable if available (for training)
    if 'median_income' in df.columns or 'avg_income' in df.columns:
        target_col = 'median_income' if 'median_income' in df.columns else 'avg_income'
        output_cols.append(target_col)
        df = df.rename(columns={target_col: 'target_income'})
        output_cols = ['state', 'district'] + required_features + ['target_income']
    
    df_output = df[output_cols].copy()
    
    logger.info(f"Engineered {len(required_features)} features")
    
    return df_output


def validate_processed_data(df: pd.DataFrame) -> bool:
    """
    Validate processed data quality.
    
    Args:
        df: Processed DataFrame
        
    Returns:
        True if valid, raises exception otherwise
    """
    logger.info("Validating processed data...")
    
    # Check required columns
    required_cols = ['state', 'district'] + IndiaFeatureMapper.FEATURE_NAMES
    missing_cols = set(required_cols) - set(df.columns)
    
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    
    # Check for NaN values
    if df[IndiaFeatureMapper.FEATURE_NAMES].isna().any().any():
        raise ValueError("Processed data contains NaN values")
    
    # Check value ranges
    if (df['literacy_rate'] < 0).any() or (df['literacy_rate'] > 100).any():
        raise ValueError("literacy_rate out of range [0, 100]")
    
    if (df['urban_ratio'] < 0).any() or (df['urban_ratio'] > 1).any():
        raise ValueError("urban_ratio out of range [0, 1]")
    
    if (df['nightlight_mean'] < 0).any() or (df['nightlight_mean'] > 1).any():
        raise ValueError("nightlight_mean out of range [0, 1]")
    
    logger.info("✓ Validation passed")
    
    return True


def main():
    """Main preprocessing pipeline."""
    logger.info("=" * 60)
    logger.info("INDIA DATA PREPROCESSING")
    logger.info("=" * 60)
    
    # Load raw data
    df_raw = load_raw_india_data()
    logger.info(f"Loaded {len(df_raw)} districts")
    
    # Clean data
    df_clean = clean_data(df_raw)
    
    # Engineer features
    df_processed = engineer_features(df_clean)
    
    # Validate
    validate_processed_data(df_processed)
    
    # Save processed data
    output_path = DATA_INDIA_PROCESSED / 'india_districts_processed.csv'
    df_processed.to_csv(output_path, index=False)
    logger.info(f"✓ Saved processed data to {output_path}")
    
    # Print summary
    logger.info("=" * 60)
    logger.info("PREPROCESSING SUMMARY")
    logger.info("=" * 60)
    logger.info(f"Total districts: {len(df_processed)}")
    logger.info(f"Total states: {df_processed['state'].nunique()}")
    logger.info(f"Features: {len(IndiaFeatureMapper.FEATURE_NAMES)}")
    logger.info(f"Output file: {output_path}")
    
    # Show sample
    logger.info("\nSample districts:")
    print(df_processed.head())
    
    logger.info("\n✓ Preprocessing complete!")


if __name__ == '__main__':
    main()
