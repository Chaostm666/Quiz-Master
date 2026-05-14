from django.urls import path
from . import views

urlpatterns = [
    path('quiz/<int:quiz_id>/add/', views.add_questions, name='add_questions'),
    path('question/<int:question_id>/delete/', views.delete_question, name='delete_question'),
    path('question/<int:question_id>/edit/', views.edit_question, name='edit_question'),
]
