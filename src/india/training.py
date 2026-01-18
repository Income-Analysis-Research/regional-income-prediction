"""
India Model Training Module

Trains district-level income prediction models using socioeconomic proxies.

Models:
1. Linear Regression (baseline)
2. Random Forest (moderate complexity)
3. XGBoost (best performance, shallow depth)

Note: NO stacked ensemble for India (simpler by design).
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Tuple, Optional
import joblib
import logging
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import xgboost as xgb

logger = logging.getLogger(__name__)


class IndiaModelTrainer:
    """
    Trains and evaluates income prediction models for India districts.
    """
    
    def __init__(self, random_state: int = 42):
        """
        Initialize trainer.
        
        Args:
            random_state: Random seed for reproducibility
        """
        self.random_state = random_state
        self.scaler = StandardScaler()
        self.models = {}
        self.results = {}
        self.best_model = None
        self.best_model_name = None
    
    def prepare_data(
        self, 
        X: pd.DataFrame, 
        y: pd.Series, 
        test_size: float = 0.2
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        Split and scale data.
        
        Args:
            X: Feature matrix
            y: Target variable (actual income values for training)
            test_size: Test set proportion
            
        Returns:
            X_train, X_test, y_train, y_test
        """
        logger.info(f"Splitting data (test_size={test_size})")
        
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=self.random_state
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        logger.info(f"Train size: {len(X_train)}, Test size: {len(X_test)}")
        
        return X_train_scaled, X_test_scaled, y_train.values, y_test.values
    
    def train_linear_regression(
        self, 
        X_train: np.ndarray, 
        y_train: np.ndarray
    ) -> LinearRegression:
        """
        Train linear regression baseline.
        
        Args:
            X_train: Training features
            y_train: Training targets
            
        Returns:
            Trained model
        """
        logger.info("Training Linear Regression...")
        
        model = LinearRegression()
        model.fit(X_train, y_train)
        
        self.models['linear'] = model
        logger.info("Linear Regression training complete")
        
        return model
    
    def train_random_forest(
        self, 
        X_train: np.ndarray, 
        y_train: np.ndarray,
        n_estimators: int = 100,
        max_depth: int = 15
    ) -> RandomForestRegressor:
        """
        Train Random Forest model.
        
        Args:
            X_train: Training features
            y_train: Training targets
            n_estimators: Number of trees
            max_depth: Maximum tree depth
            
        Returns:
            Trained model
        """
        logger.info("Training Random Forest...")
        
        model = RandomForestRegressor(
            n_estimators=n_estimators,
            max_depth=max_depth,
            random_state=self.random_state,
            n_jobs=-1
        )
        model.fit(X_train, y_train)
        
        self.models['random_forest'] = model
        logger.info("Random Forest training complete")
        
        return model
    
    def train_xgboost(
        self, 
        X_train: np.ndarray, 
        y_train: np.ndarray,
        max_depth: int = 5,
        n_estimators: int = 100,
        learning_rate: float = 0.1
    ) -> xgb.XGBRegressor:
        """
        Train XGBoost model (shallow depth for India).
        
        Args:
            X_train: Training features
            y_train: Training targets
            max_depth: Maximum tree depth (kept shallow)
            n_estimators: Number of boosting rounds
            learning_rate: Learning rate
            
        Returns:
            Trained model
        """
        logger.info("Training XGBoost...")
        
        model = xgb.XGBRegressor(
            max_depth=max_depth,
            n_estimators=n_estimators,
            learning_rate=learning_rate,
            random_state=self.random_state,
            n_jobs=-1,
            objective='reg:squarederror'
        )
        model.fit(X_train, y_train)
        
        self.models['xgboost'] = model
        logger.info("XGBoost training complete")
        
        return model
    
    def evaluate_model(
        self, 
        model, 
        X_test: np.ndarray, 
        y_test: np.ndarray,
        model_name: str
    ) -> Dict[str, float]:
        """
        Evaluate model performance.
        
        Args:
            model: Trained model
            X_test: Test features
            y_test: Test targets
            model_name: Model identifier
            
        Returns:
            Dictionary of metrics
        """
        logger.info(f"Evaluating {model_name}...")
        
        y_pred = model.predict(X_test)
        
        mae = mean_absolute_error(y_test, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        r2 = r2_score(y_test, y_pred)
        
        results = {
            'model': model_name,
            'mae': mae,
            'rmse': rmse,
            'r2': r2,
            'accuracy_pct': r2 * 100
        }
        
        self.results[model_name] = results
        
        logger.info(f"{model_name} - R²: {r2:.4f}, MAE: {mae:.2f}, RMSE: {rmse:.2f}")
        
        return results
    
    def train_all_models(
        self, 
        X_train: np.ndarray, 
        X_test: np.ndarray,
        y_train: np.ndarray, 
        y_test: np.ndarray
    ) -> Dict[str, Dict[str, float]]:
        """
        Train and evaluate all models.
        
        Args:
            X_train: Training features
            X_test: Test features
            y_train: Training targets
            y_test: Test targets
            
        Returns:
            Dictionary of results for all models
        """
        logger.info("Training all India models...")
        
        # Train models
        self.train_linear_regression(X_train, y_train)
        self.train_random_forest(X_train, y_train)
        self.train_xgboost(X_train, y_train)
        
        # Evaluate all
        all_results = {}
        for model_name, model in self.models.items():
            results = self.evaluate_model(model, X_test, y_test, model_name)
            all_results[model_name] = results
        
        # Select best model
        self._select_best_model()
        
        return all_results
    
    def _select_best_model(self) -> None:
        """Select best performing model based on R²."""
        best_r2 = -float('inf')
        
        for model_name, results in self.results.items():
            if results['r2'] > best_r2:
                best_r2 = results['r2']
                self.best_model_name = model_name
                self.best_model = self.models[model_name]
        
        logger.info(f"Best model: {self.best_model_name} (R² = {best_r2:.4f})")
    
    def save_models(self, model_dir: Path) -> None:
        """
        Save trained models and scaler.
        
        Args:
            model_dir: Directory to save models
        """
        model_dir.mkdir(parents=True, exist_ok=True)
        
        # Save best model
        if self.best_model is not None:
            model_path = model_dir / 'india_model.pkl'
            joblib.dump(self.best_model, model_path)
            logger.info(f"Saved best model ({self.best_model_name}) to {model_path}")
        
        # Save scaler
        scaler_path = model_dir / 'scaler_india.pkl'
        joblib.dump(self.scaler, scaler_path)
        logger.info(f"Saved scaler to {scaler_path}")
        
        # Save results
        results_path = model_dir / 'india_training_results.json'
        import json
        with open(results_path, 'w') as f:
            json.dump(self.results, f, indent=2)
        logger.info(f"Saved training results to {results_path}")
    
    def load_models(self, model_dir: Path) -> None:
        """
        Load trained models and scaler.
        
        Args:
            model_dir: Directory containing saved models
        """
        model_path = model_dir / 'india_model.pkl'
        scaler_path = model_dir / 'scaler_india.pkl'
        
        if model_path.exists():
            self.best_model = joblib.load(model_path)
            logger.info(f"Loaded India model from {model_path}")
        
        if scaler_path.exists():
            self.scaler = joblib.load(scaler_path)
            logger.info(f"Loaded scaler from {scaler_path}")
