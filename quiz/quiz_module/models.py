from django.db import models
from django.contrib.auth.models import User


class Quiz(models.Model):
    DIFFICULTY_CHOICES = [
        ('easy', 'Facile'),
        ('medium', 'Moyen'),
        ('hard', 'Difficile'),
    ]
    
    LANGUAGE_CHOICES = [
        ('en', 'English'),
        ('fr', 'Français'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    theme = models.ForeignKey('theme.Theme', on_delete=models.CASCADE, related_name='quizzes')
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='quizzes')
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='medium')
    time_limit = models.IntegerField(default=0, help_text="Temps limite en secondes (0 = illimité)")
    random_order = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    plays_count = models.IntegerField(default=0)
    average_score = models.FloatField(default=0)
    language = models.CharField(max_length=2, choices=LANGUAGE_CHOICES, default='en')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def update_stats(self):
        sessions = self.sessions.all()
        if sessions:
            self.plays_count = sessions.count()
            self.average_score = sum(s.score for s in sessions) / sessions.count()
            self.save()
    
    def __str__(self):
        return self.title


class QuizSession(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sessions')
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='sessions')
    score = models.IntegerField(default=0)
    max_score = models.IntegerField(default=0)
    percentage = models.FloatField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    def calculate_percentage(self):
        if self.max_score > 0:
            self.percentage = (self.score / self.max_score) * 100
        else:
            self.percentage = 0
        self.save()
    
    def __str__(self):
        return f"{self.user.username} - {self.quiz.title} - {self.score}/{self.max_score}"

