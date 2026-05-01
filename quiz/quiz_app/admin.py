from django.contrib import admin
from .models import *

@admin.register(Theme)
class ThemeAdmin(admin.ModelAdmin):
    list_display = ['name', 'quiz_count']
    def quiz_count(self, obj):
        return obj.quizzes.count()

@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ['title', 'theme', 'creator', 'difficulty', 'plays_count', 'average_score']
    list_filter = ['theme', 'difficulty', 'is_published']
    search_fields = ['title', 'description']

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['text', 'quiz', 'question_type', 'points']

@admin.register(QuizSession)
class QuizSessionAdmin(admin.ModelAdmin):
    list_display = ['user', 'quiz', 'score', 'percentage', 'completed_at']

admin.site.register(Profile)
admin.site.register(Answer)
admin.site.register(ShortAnswer)