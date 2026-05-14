from django.contrib import admin
from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'level', 'total_points', 'quizzes_played']
    search_fields = ['user__username']
