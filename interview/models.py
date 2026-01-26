from django.db import models
import json


class InterviewSession(models.Model):
    """Stores an interview session with metadata and scores"""
    
    INTERVIEW_TYPES = [
        ('HR', 'HR'),
        ('Technical', 'Technical'),
        ('Behavioral', 'Behavioral'),
    ]
    
    interview_type = models.CharField(max_length=20, choices=INTERVIEW_TYPES)
    user_context = models.JSONField(default=dict)  # Stores resume, role, skills, etc.
    is_complete = models.BooleanField(default=False)
    overall_score = models.FloatField(null=True, blank=True)
    start_time = models.DateTimeField(auto_now_add=True)
    end_time = models.DateTimeField(null=True, blank=True)
    next_difficulty = models.CharField(max_length=10, default='easy')
    
    class Meta:
        ordering = ['-start_time']
    
    def __str__(self):
        return f"{self.interview_type} Interview - {self.start_time.strftime('%Y-%m-%d %H:%M')}"


class Question(models.Model):
    """Individual interview question"""
    
    DIFFICULTY_LEVELS = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]
    
    INTERVIEW_TYPES = [
        ('HR', 'HR'),
        ('Technical', 'Technical'),
        ('Behavioral', 'Behavioral'),
    ]
    
    session = models.ForeignKey(InterviewSession, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_LEVELS)
    question_type = models.CharField(max_length=20, choices=INTERVIEW_TYPES)
    timestamp = models.DateTimeField(auto_now_add=True)
    question_id = models.CharField(max_length=100, unique=True)
    
    class Meta:
        ordering = ['timestamp']
    
    def __str__(self):
        return f"{self.difficulty} - {self.text[:50]}..."


class Answer(models.Model):
    """User's answer to a question"""
    
    question = models.OneToOneField(Question, on_delete=models.CASCADE, related_name='answer')
    text = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Answer to: {self.question.text[:30]}..."


class Evaluation(models.Model):
    """AI-generated evaluation of an answer"""
    
    answer = models.OneToOneField(Answer, on_delete=models.CASCADE, related_name='evaluation')
    score = models.FloatField()  # 0-100
    feedback = models.TextField()
    strength = models.TextField()
    improvement = models.TextField()
    dimensions = models.JSONField(default=dict, blank=True)  # relevance, depth, clarity, etc.
    
    def __str__(self):
        return f"Evaluation - Score: {self.score}"


class QAPair(models.Model):
    """Links question, answer, and evaluation together"""
    
    session = models.ForeignKey(InterviewSession, on_delete=models.CASCADE, related_name='qa_pairs')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    answer = models.ForeignKey(Answer, on_delete=models.CASCADE)
    evaluation = models.ForeignKey(Evaluation, on_delete=models.CASCADE)
    score = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"QA Pair - Score: {self.score}"
