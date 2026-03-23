"""
Services for recommendation algorithms.
"""
import numpy as np
from django.db.models import Q, Count, Avg
from apps.users.models import Student
from apps.content.models import Exercise, Concept
from apps.analytics.models import Interaction, Recommendation
from .models import RecommendationConfig, StudentSimilarity, ExerciseVector
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
import logging

logger = logging.getLogger(__name__)


class CollaborativeFilteringService:
    """Collaborative filtering recommendation service."""
    
    def __init__(self, config: RecommendationConfig = None):
        self.config = config or self._get_default_config()
    
    @staticmethod
    def _get_default_config():
        """Get or create default configuration."""
        config, _ = RecommendationConfig.objects.get_or_create(
            name='default',
            defaults={
                'collaborative_weight': 0.5,
                'content_based_weight': 0.5,
                'max_recommendations': 5
            }
        )
        return config
    
    def get_student_similarity(self, student: Student, k: int = 5) -> dict:
        """
        Get k most similar students using precomputed similarities.
        """
        similarities = StudentSimilarity.objects.filter(
            student=student
        ).order_by('-similarity_score')[:k]
        
        return {
            sim.similar_student.id: sim.similarity_score
            for sim in similarities
        }
    
    def get_recommendations(self, student: Student, n: int = None) -> list:
        """
        Generate recommendations based on similar students' preferences.
        
        Algorithm:
        1. Find k most similar students
        2. Get exercises completed by similar students
        3. Filter out already completed by target student
        4. Score based on completion rate and similarity
        """
        n = n or self.config.max_recommendations
        
        # Get similar students and their similarity scores
        similar_students = self.get_student_similarity(student, k=10)
        
        if not similar_students:
            logger.warning(f"No similar students found for {student}")
            return []
        
        # Get exercises completed by similar students
        completed_by_similar = Interaction.objects.filter(
            student__id__in=similar_students.keys(),
            completed=True
        ).values('exercise_id').distinct()
        
        # Exercises already completed by target student
        student_completed = Interaction.objects.filter(
            student=student,
            completed=True
        ).values_list('exercise_id', flat=True)
        
        # Get candidate exercises
        candidates = Exercise.objects.filter(
            id__in=completed_by_similar
        ).exclude(id__in=student_completed)
        
        # Score exercises
        recommendations = []
        for exercise in candidates:
            # Calculate score as weighted average of similar students' preferences
            score = 0
            count = 0
            
            for similar_id, sim_score in similar_students.items():
                interaction = Interaction.objects.filter(
                    student_id=similar_id,
                    exercise=exercise
                ).first()
                
                if interaction:
                    # Weight by similarity and exercise score
                    exercise_score = interaction.score or 0
                    weighted_score = (exercise_score * 0.7 + sim_score * 100 * 0.3)
                    score += weighted_score * sim_score
                    count += sim_score
            
            if count > 0:
                recommendations.append({
                    'exercise_id': exercise.id,
                    'score': score / count,
                    'algorithm': 'collaborative'
                })
        
        # Sort by score and return top n
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        return recommendations[:n]


class ContentBasedService:
    """Content-based recommendation service."""
    
    def __init__(self, config: RecommendationConfig = None):
        self.config = config or CollaborativeFilteringService._get_default_config()
    
    def get_student_profile(self, student: Student) -> dict:
        """
        Build a profile of student based on completed exercises:
        - Preferred difficulty
        - Covered concepts
        - Strong topics
        """
        interactions = Interaction.objects.filter(
            student=student,
            completed=True
        ).select_related('exercise')
        
        if not interactions.exists():
            return {}
        
        profile = {
            'avg_score': interactions.aggregate(Avg('score'))['score__avg'] or 0,
            'difficulty_distribution': {},
            'concept_proficiency': {},
            'topic_proficiency': {}
        }
        
        for interaction in interactions:
            exercise = interaction.exercise
            
            # Difficulty distribution
            difficulty = exercise.difficulty
            profile['difficulty_distribution'][difficulty] = \
                profile['difficulty_distribution'].get(difficulty, 0) + 1
            
            # Concept proficiency
            for concept in exercise.concepts.all():
                if concept.id not in profile['concept_proficiency']:
                    profile['concept_proficiency'][concept.id] = []
                profile['concept_proficiency'][concept.id].append(interaction.score or 0)
            
            # Topic proficiency
            if exercise.topic:
                if exercise.topic.id not in profile['topic_proficiency']:
                    profile['topic_proficiency'][exercise.topic.id] = []
                profile['topic_proficiency'][exercise.topic.id].append(interaction.score or 0)
        
        # Calculate averages
        profile['concept_avg'] = {
            cid: np.mean(scores)
            for cid, scores in profile['concept_proficiency'].items()
        }
        profile['topic_avg'] = {
            tid: np.mean(scores)
            for tid, scores in profile['topic_proficiency'].items()
        }
        
        return profile
    
    def get_recommendations(self, student: Student, n: int = None) -> list:
        """
        Generate recommendations based on student's profile.
        
        Strategy:
        1. Identify weak concepts (low average score)
        2. Find exercises covering those concepts
        3. Filter out completed exercises
        4. Score by concept difficulty gap
        """
        n = n or self.config.max_recommendations
        
        profile = self.get_student_profile(student)
        
        if not profile:
            logger.warning(f"Student {student} has no interaction history")
            return []
        
        # Find weak concepts (below 70% mastery)
        weak_concepts = [
            cid for cid, avg in profile['concept_avg'].items()
            if avg < 70
        ]
        
        if not weak_concepts:
            weak_concepts = list(profile['concept_avg'].keys())
        
        # Get exercises covering weak concepts
        candidate_exercises = Exercise.objects.filter(
            concepts__id__in=weak_concepts
        ).exclude(
            interactions__student=student,
            interactions__completed=True
        ).distinct()
        
        # Score exercises
        recommendations = []
        for exercise in candidate_exercises:
            score = 0
            covered_weak = 0
            
            for concept in exercise.concepts.all():
                if concept.id in weak_concepts:
                    concept_avg = profile['concept_avg'].get(concept.id, 0)
                    # Score inversely proportional to current proficiency
                    score += (100 - concept_avg)
                    covered_weak += 1
            
            if covered_weak > 0:
                # Bonus for difficulty progression
                difficulty_scores = {'easy': 10, 'medium': 20, 'hard': 30}
                score += difficulty_scores.get(exercise.difficulty, 15)
                
                recommendations.append({
                    'exercise_id': exercise.id,
                    'score': score,
                    'algorithm': 'content_based'
                })
        
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        return recommendations[:n]


class HybridRecommendationService:
    """Hybrid recommendation service combining multiple algorithms."""
    
    def __init__(self, config: RecommendationConfig = None):
        self.config = config or CollaborativeFilteringService._get_default_config()
        self.collaborative = CollaborativeFilteringService(config)
        self.content_based = ContentBasedService(config)
    
    def get_recommendations(self, student: Student, n: int = None) -> list:
        """
        Get hybrid recommendations by combining collaborative and content-based.
        
        Cold start handling:
        - Few interactions: weight towards content-based
        - Enough interactions: use hybrid approach
        """
        n = n or self.config.max_recommendations
        
        interaction_count = Interaction.objects.filter(student=student).count()
        
        # Adjust weights based on interaction count
        collab_weight = self.config.collaborative_weight
        content_weight = self.config.content_based_weight
        
        # Cold start: reduce collaborative weight
        if interaction_count < self.config.min_interactions_collaborative:
            collab_weight = 0.2
            content_weight = 0.8
        elif interaction_count < self.config.min_interactions_content:
            collab_weight = 0.3
            content_weight = 0.7
        
        # Get recommendations from both algorithms
        collab_recs = self.collaborative.get_recommendations(student, n=n*2)
        content_recs = self.content_based.get_recommendations(student, n=n*2)
        
        # Merge recommendations
        merged = {}
        
        for rec in collab_recs:
            exercise_id = rec['exercise_id']
            merged[exercise_id] = {
                'exercise_id': exercise_id,
                'collab_score': rec['score'],
                'content_score': 0,
                'count': 1
            }
        
        for rec in content_recs:
            exercise_id = rec['exercise_id']
            if exercise_id in merged:
                merged[exercise_id]['content_score'] = rec['score']
                merged[exercise_id]['count'] = 2
            else:
                merged[exercise_id] = {
                    'exercise_id': exercise_id,
                    'collab_score': 0,
                    'content_score': rec['score'],
                    'count': 1
                }
        
        # Calculate hybrid scores
        recommendations = []
        for exercise_id, data in merged.items():
            hybrid_score = (
                data['collab_score'] * collab_weight +
                data['content_score'] * content_weight
            ) / (data['count'] / 2 if data['count'] > 0 else 1)
            
            recommendations.append({
                'exercise_id': exercise_id,
                'score': hybrid_score,
                'algorithm': 'hybrid'
            })
        
        # Sort and return top n
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        return recommendations[:n]
    
    def save_recommendations(self, student: Student, recommendations: list) -> int:
        """
        Save recommendations to database.
        """
        created_count = 0
        for idx, rec in enumerate(recommendations):
            try:
                Recommendation.objects.create(
                    student=student,
                    exercise_id=rec['exercise_id'],
                    algorithm=rec['algorithm'],
                    confidence_score=min(rec['score'], 100),
                    ranking_position=idx + 1
                )
                created_count += 1
            except Exception as e:
                logger.error(f"Error saving recommendation: {e}")
        
        return created_count
