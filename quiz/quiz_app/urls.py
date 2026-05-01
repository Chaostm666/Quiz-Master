from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('register/', views.register_view, name='register'),
    path('profile/', views.profile_view, name='profile'),
    path('create/', views.create_quiz, name='create_quiz'),
    path('quiz/<int:quiz_id>/add/', views.add_questions, name='add_questions'),
    path('quiz/<int:quiz_id>/', views.quiz_detail, name='quiz_detail'),
    path('quiz/<int:quiz_id>/play/', views.play_quiz, name='play_quiz'),
    path('results/<int:session_id>/', views.quiz_results, name='quiz_results'),
    path('leaderboard/', views.leaderboard, name='leaderboard'),
    path('my-quizzes/', views.my_quizzes, name='my_quizzes'),
    path('theme/<int:theme_id>/', views.theme_quizzes, name='theme_quizzes'),
    path('question/<int:question_id>/delete/', views.delete_question, name='delete_question'),
]