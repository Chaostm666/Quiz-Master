from django.urls import path
from . import views

urlpatterns = [
    path('theme/<int:theme_id>/', views.theme_quizzes, name='theme_quizzes'),
]
