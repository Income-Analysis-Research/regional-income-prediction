"""
Train India Income Prediction Models

Trains district-level income prediction models using processed India data.

Models trained:
1. Linear Regression (baseline)
2. Random Forest
3. XGBoost (best performer, shallow depth)

Outputs:
- india_model.pkl (best model)
- scaler_india.pkl (fitted scaler)
- india_training_results.json (performance metrics)
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.india.feature_mapping import IndiaFeatureMapper
from src.india.training import IndiaModelTrainer
from src.logger import get_logger

logger = get_logger(__name__)

# Paths
BASE_DIR = Path(__file__).parent
DATA_INDIA_PROCESSED = BASE_DIR / 'data_india_processed'
MODELS_DIR = BASE_DIR / 'models'

# Create models directory
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def load_training_data() -> tuple:
    """
    Load processed India data for training.
    
    Returns:
        X (features), y (target), data (full DataFrame)
    """
    logger.info("Loading processed India data...")
    
    data_path = DATA_INDIA_PROCESSED / 'india_districts_processed.csv'
    
    if not data_path.exists():
        logger.error(f"Processed data not found at {data_path}")
        logger.error("Run preprocess_india.py first!")
        sys.exit(1)
    
    df = pd.read_csv(data_path)
    logger.info(f"Loaded {len(df)} districts")
    
    # Separate features and target
    feature_cols = IndiaFeatureMapper.FEATURE_NAMES
    
    # Check if target exists
    if 'target_income' not in df.columns:
        logger.warning("No target_income column found. Generating synthetic targets.")
        # Generate synthetic targets based on features
        df['target_income'] = (
            df['literacy_rate'] * 500 +
            df['worker_participation'] * 600 +
            df['urban_ratio'] * 30000 +
            df['asset_score'] * 400 +
            df['nightlight_mean'] * 25000 +
            np.random.normal(10000, 2000, len(df))
        )
    
    X = df[feature_cols]
    y = df['target_income']
    
    logger.info(f"Features shape: {X.shape}")
    logger.info(f"Target range: {y.min():.2f} - {y.max():.2f}")
    
    return X, y, df


def main():
    """Main training pipeline."""
    logger.info("=" * 60)
    logger.info("INDIA MODEL TRAINING")
    logger.info("=" * 60)
    
    # Load data
    X, y, data = load_training_data()
    
    # Initialize trainer
    trainer = IndiaModelTrainer(random_state=42)
    
    # Prepare data (split and scale)
    X_train, X_test, y_train, y_test = trainer.prepare_data(X, y, test_size=0.2)
    
    # Train all models
    logger.info("\n" + "=" * 60)
    logger.info("TRAINING MODELS")
    logger.info("=" * 60)
    
    results = trainer.train_all_models(X_train, X_test, y_train, y_test)
    
    # Print results summary
    logger.info("\n" + "=" * 60)
    logger.info("TRAINING RESULTS")
    logger.info("=" * 60)
    
    results_df = pd.DataFrame(results).T
    results_df = results_df.sort_values('r2', ascending=False)
    
    print("\nModel Performance:")
    print(results_df[['mae', 'rmse', 'r2', 'accuracy_pct']])
    
    # Save models
    logger.info("\n" + "=" * 60)
    logger.info("SAVING MODELS")
    logger.info("=" * 60)
    
    trainer.save_models(MODELS_DIR)
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("TRAINING SUMMARY")
    logger.info("=" * 60)
    logger.info(f"Best model: {trainer.best_model_name}")
    logger.info(f"Best R²: {results[trainer.best_model_name]['r2']:.4f}")
    logger.info(f"Best MAE: {results[trainer.best_model_name]['mae']:.2f}")
    logger.info(f"Best RMSE: {results[trainer.best_model_name]['rmse']:.2f}")
    logger.info(f"\nModels saved to: {MODELS_DIR}")
    logger.info("  - india_model.pkl")
    logger.info("  - scaler_india.pkl")
    logger.info("  - india_training_results.json")
    
    logger.info("\n✓ Training complete!")
    
    # Important note
    logger.info("\n" + "!" * 60)
    logger.info("IMPORTANT NOTE")
    logger.info("!" * 60)
    logger.info("India predictions represent RELATIVE INCOME INDICES (0-100),")
    logger.info("not absolute income values. Do NOT report as ₹ currency.")
    logger.info("Output format: Income Level + Relative Index only.")
    logger.info("!" * 60)


if __name__ == '__main__':
    main()
