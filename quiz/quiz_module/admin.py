from django.contrib import admin
from .models import Quiz, QuizSession


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ['title', 'theme', 'creator', 'difficulty', 'plays_count', 'average_score']
    list_filter = ['theme', 'difficulty', 'is_published']
    search_fields = ['title', 'description']


@admin.register(QuizSession)
class QuizSessionAdmin(admin.ModelAdmin):
    list_display = ['user', 'quiz', 'score', 'percentage', 'completed_at']
    list_filter = ['quiz', 'completed_at']
    search_fields = ['user__username', 'quiz__title']
