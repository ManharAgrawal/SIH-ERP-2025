"""
Management command to train the hostel allocation ML model
"""

from django.core.management.base import BaseCommand
from allocations.ml_models import HostelAllocationPredictor


class Command(BaseCommand):
    help = 'Train the hostel allocation ML model'

    def add_arguments(self, parser):
        parser.add_argument(
            '--samples',
            type=int,
            default=2000,
            help='Number of training samples to generate (default: 2000)',
        )
        parser.add_argument(
            '--save',
            action='store_true',
            help='Save the trained model to file',
        )
        parser.add_argument(
            '--filepath',
            type=str,
            default='hostel_allocation_model.pkl',
            help='Path to save the model file (default: hostel_allocation_model.pkl)',
        )

    def handle(self, *args, **options):
        samples = options['samples']
        save_model = options['save']
        filepath = options['filepath']

        self.stdout.write(self.style.SUCCESS('Starting hostel allocation model training...'))
        
        # Create predictor instance
        predictor = HostelAllocationPredictor()
        
        # Generate training data
        self.stdout.write(f'Generating {samples} training samples...')
        X, y = predictor.generate_training_data(n_samples=samples)
        
        # Train model
        self.stdout.write('Training Random Forest model...')
        accuracy = predictor.train_model()
        
        self.stdout.write(self.style.SUCCESS(f'✓ Model trained successfully!'))
        self.stdout.write(self.style.SUCCESS(f'✓ Training accuracy: {accuracy:.2%}'))
        
        # Save model if requested
        if save_model:
            self.stdout.write(f'Saving model to {filepath}...')
            predictor.save_model(filepath)
            self.stdout.write(self.style.SUCCESS(f'✓ Model saved to {filepath}'))
        
        # Display feature importance
        self.stdout.write('\nFeature Importance:')
        feature_names = ['Distance', 'Available Seats', 'Occupancy Rate', 
                        'Entrance Score', 'Priority Score']
        for name, importance in zip(feature_names, predictor.model.feature_importances_):
            self.stdout.write(f'  {name}: {importance * 100:.2f}%')
        
        self.stdout.write(self.style.SUCCESS('\n✓ Training complete!'))
