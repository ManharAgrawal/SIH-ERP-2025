"""
Machine Learning models for hostel allocation prediction
Uses distance calculation and availability to predict allocation chances
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
import pickle
import os
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
import logging

logger = logging.getLogger('allocations')


class HostelAllocationPredictor:
    """
    ML model to predict hostel allocation chances based on:
    - Distance from college to student's permanent address
    - Available seats in hostel
    - Hostel occupancy rate
    - Student's admission status
    """
    
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.geolocator = Nominatim(user_agent="erp_hostel_allocation")
        self.is_trained = False
        
        # Default hostel configuration
        self.default_rooms_per_hostel = 30
        self.capacity_per_room = 4
        
    def get_coordinates(self, address):
        """
        Get latitude and longitude from address
        
        Args:
            address: Full address string
            
        Returns:
            tuple: (latitude, longitude) or None if not found
        """
        try:
            location = self.geolocator.geocode(address, timeout=10)
            if location:
                return (location.latitude, location.longitude)
            return None
        except Exception as e:
            logger.error(f"Error geocoding address {address}: {str(e)}")
            return None
    
    def calculate_distance(self, college_address, student_address):
        """
        Calculate distance between college and student address in kilometers
        
        Args:
            college_address: College/school address
            student_address: Student's permanent address
            
        Returns:
            float: Distance in kilometers, or None if calculation fails
        """
        try:
            college_coords = self.get_coordinates(college_address)
            student_coords = self.get_coordinates(student_address)
            
            if college_coords and student_coords:
                distance = geodesic(college_coords, student_coords).kilometers
                logger.info(f"Distance calculated: {distance:.2f} km")
                return distance
            else:
                logger.warning("Could not calculate distance - coordinates not found")
                return None
        except Exception as e:
            logger.error(f"Error calculating distance: {str(e)}")
            return None
    
    def calculate_hostel_capacity(self, hostel):
        """
        Calculate total capacity and availability of a hostel
        
        Args:
            hostel: Hostel model instance
            
        Returns:
            dict: Capacity information
        """
        # Use hostel's total_seats if available, otherwise calculate from rooms
        total_capacity = hostel.total_seats
        booked_seats = hostel.get_booked_seats()
        available_seats = hostel.get_available_seats()
        occupancy_rate = (booked_seats / total_capacity * 100) if total_capacity > 0 else 0
        
        return {
            'total_capacity': total_capacity,
            'booked_seats': booked_seats,
            'available_seats': available_seats,
            'occupancy_rate': occupancy_rate
        }
    
    def generate_training_data(self, n_samples=1000):
        """
        Generate synthetic training data for the model
        This simulates historical hostel allocation decisions
        
        Returns:
            tuple: (X, y) training data
        """
        np.random.seed(42)
        
        # Features: distance, available_seats, occupancy_rate, entrance_score, priority_score
        distances = np.random.uniform(0, 100, n_samples)  # 0-100 km
        available_seats = np.random.randint(0, 120, n_samples)  # 0-120 seats
        occupancy_rates = np.random.uniform(0, 100, n_samples)  # 0-100%
        entrance_scores = np.random.uniform(40, 100, n_samples)  # 40-100 marks
        
        # Priority score based on multiple factors
        priority_scores = np.random.uniform(0, 100, n_samples)
        
        X = np.column_stack([
            distances,
            available_seats,
            occupancy_rates,
            entrance_scores,
            priority_scores
        ])
        
        # Generate labels based on logical rules
        # Higher chance if: closer distance, more available seats, lower occupancy, higher scores
        y = np.zeros(n_samples)
        
        for i in range(n_samples):
            score = 0
            
            # Distance factor (closer is better)
            if distances[i] < 20:
                score += 40
            elif distances[i] < 50:
                score += 25
            elif distances[i] < 80:
                score += 10
            
            # Availability factor
            if available_seats[i] > 50:
                score += 30
            elif available_seats[i] > 20:
                score += 20
            elif available_seats[i] > 5:
                score += 10
            
            # Occupancy factor (lower is better)
            if occupancy_rates[i] < 50:
                score += 15
            elif occupancy_rates[i] < 75:
                score += 10
            elif occupancy_rates[i] < 90:
                score += 5
            
            # Academic performance
            if entrance_scores[i] > 80:
                score += 10
            elif entrance_scores[i] > 60:
                score += 5
            
            # Priority score
            if priority_scores[i] > 70:
                score += 5
            
            # Allocation decision (allocated if score > 60)
            y[i] = 1 if score > 60 else 0
        
        return X, y
    
    def train_model(self):
        """
        Train the Random Forest model for hostel allocation prediction
        """
        logger.info("Training hostel allocation model...")
        
        # Generate training data
        X, y = self.generate_training_data(n_samples=2000)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train Random Forest model
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            class_weight='balanced'
        )
        
        self.model.fit(X_scaled, y)
        self.is_trained = True
        
        logger.info("Model training completed successfully")
        
        # Calculate and log training accuracy
        train_accuracy = self.model.score(X_scaled, y)
        logger.info(f"Training accuracy: {train_accuracy:.2%}")
        
        return train_accuracy
    
    def predict_allocation_chance(self, distance, available_seats, occupancy_rate, 
                                 entrance_score=75, priority_score=50):
        """
        Predict the chance of getting hostel allocation
        
        Args:
            distance: Distance from college in km
            available_seats: Number of available seats
            occupancy_rate: Current occupancy rate (0-100)
            entrance_score: Student's entrance exam score (0-100)
            priority_score: Priority score based on other factors (0-100)
            
        Returns:
            dict: Prediction results with probability and recommendation
        """
        if not self.is_trained:
            logger.warning("Model not trained yet. Training now...")
            self.train_model()
        
        # Prepare features
        features = np.array([[
            distance,
            available_seats,
            occupancy_rate,
            entrance_score,
            priority_score
        ]])
        
        # Scale features
        features_scaled = self.scaler.transform(features)
        
        # Get prediction and probability
        prediction = self.model.predict(features_scaled)[0]
        probability = self.model.predict_proba(features_scaled)[0]
        
        allocation_chance = probability[1] * 100  # Probability of class 1 (allocated)
        
        # Generate recommendation
        if allocation_chance >= 80:
            recommendation = "Very High - Excellent chance of allocation"
            status = "excellent"
        elif allocation_chance >= 60:
            recommendation = "High - Good chance of allocation"
            status = "good"
        elif allocation_chance >= 40:
            recommendation = "Moderate - Fair chance of allocation"
            status = "moderate"
        elif allocation_chance >= 20:
            recommendation = "Low - Limited chance of allocation"
            status = "low"
        else:
            recommendation = "Very Low - Unlikely to get allocation"
            status = "very_low"
        
        # Feature importance analysis
        feature_names = ['Distance', 'Available Seats', 'Occupancy Rate', 
                        'Entrance Score', 'Priority Score']
        feature_importance = dict(zip(feature_names, self.model.feature_importances_))
        
        return {
            'allocation_chance_percentage': round(allocation_chance, 2),
            'prediction': 'Likely Allocated' if prediction == 1 else 'Unlikely Allocated',
            'recommendation': recommendation,
            'status': status,
            'factors': {
                'distance_km': round(distance, 2),
                'available_seats': int(available_seats),
                'occupancy_rate': round(occupancy_rate, 2),
                'entrance_score': round(entrance_score, 2),
                'priority_score': round(priority_score, 2)
            },
            'feature_importance': {k: round(v * 100, 2) for k, v in feature_importance.items()}
        }
    
    def save_model(self, filepath='hostel_allocation_model.pkl'):
        """Save trained model and scaler to file"""
        if not self.is_trained:
            raise ValueError("Model must be trained before saving")
        
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'is_trained': self.is_trained
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
        
        logger.info(f"Model saved to {filepath}")
    
    def load_model(self, filepath='hostel_allocation_model.pkl'):
        """Load trained model and scaler from file"""
        if os.path.exists(filepath):
            with open(filepath, 'rb') as f:
                model_data = pickle.load(f)
            
            self.model = model_data['model']
            self.scaler = model_data['scaler']
            self.is_trained = model_data['is_trained']
            
            logger.info(f"Model loaded from {filepath}")
            return True
        else:
            logger.warning(f"Model file {filepath} not found")
            return False


# Global predictor instance
_predictor_instance = None

def get_predictor():
    """Get or create global predictor instance"""
    global _predictor_instance
    if _predictor_instance is None:
        _predictor_instance = HostelAllocationPredictor()
        # Try to load existing model, otherwise train new one
        if not _predictor_instance.load_model():
            _predictor_instance.train_model()
    return _predictor_instance
