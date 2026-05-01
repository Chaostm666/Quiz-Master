from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver
import json

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    bio = models.TextField(max_length=500, blank=True)
    total_points = models.IntegerField(default=0)
    quizzes_played = models.IntegerField(default=0)
    quizzes_created = models.IntegerField(default=0)
    level = models.IntegerField(default=1)
    badges = models.TextField(default='[]')
    
    def get_badges(self):
        return json.loads(self.badges)
    
    def add_badge(self, badge_name):
        badges = self.get_badges()
        if badge_name not in badges:
            badges.append(badge_name)
            self.badges = json.dumps(badges)
            self.save()
    
    def update_level(self):
        self.level = 1 + (self.total_points // 1000)
        self.save()
    
    def __str__(self):
        return self.user.username

class Theme(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, default='fas fa-question-circle')
    
    def __str__(self):
        return self.name

class Quiz(models.Model):
    DIFFICULTY_CHOICES = [
        ('easy', 'Facile'),
        ('medium', 'Moyen'),
        ('hard', 'Difficile'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    theme = models.ForeignKey(Theme, on_delete=models.CASCADE, related_name='quizzes')
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='quizzes')
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='medium')
    time_limit = models.IntegerField(default=0, help_text="Temps limite en secondes (0 = illimité)")
    random_order = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    plays_count = models.IntegerField(default=0)
    average_score = models.FloatField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def update_stats(self):
        sessions = self.sessions.all()
        if sessions:
            self.plays_count = sessions.count()
            self.average_score = sum(s.score for s in sessions) / sessions.count()
            self.save()
    
    def __str__(self):
        return self.title

class Question(models.Model):
    QUESTION_TYPES = [
        ('qcm', 'QCM'),
        ('truefalse', 'Vrai/Faux'),
        ('short', 'Réponse courte'),
    ]
    
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    question_type = models.CharField(max_length=10, choices=QUESTION_TYPES, default='qcm')
    points = models.IntegerField(default=10)
    order = models.IntegerField(default=0)
    
    def __str__(self):
        return self.text[:50]

class Answer(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='answers')
    text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)
    
    def __str__(self):
        return self.text[:50]

class ShortAnswer(models.Model):
    question = models.OneToOneField(Question, on_delete=models.CASCADE, related_name='correct_answer')
    correct_text = models.CharField(max_length=500)
    
    def check_answer(self, user_answer):
        return user_answer.strip().lower() == self.correct_text.strip().lower()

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

class UserAnswer(models.Model):
    session = models.ForeignKey(QuizSession, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_answer = models.ForeignKey(Answer, on_delete=models.CASCADE, null=True, blank=True)
    short_answer_text = models.TextField(blank=True)
    is_correct = models.BooleanField(default=False)
    time_taken = models.FloatField(default=0)
    
    def __str__(self):
        return f"Q{self.question.id}: {'Correct' if self.is_correct else 'Incorrect'}"

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.get_or_create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    try:
        instance.profile.save()
    except Profile.DoesNotExist:
        Profile.objects.create(user=instance)