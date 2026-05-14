from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Avg
from django.utils import timezone
from .models import Quiz, QuizSession
from .forms import QuizCreateForm
from theme.models import Theme
from questions.models import Question, Answer
from questions.models import UserAnswer
from user.models import Profile
import random


def index(request):
    current_lang = request.session.get('lang', 'en')
    search_query = request.GET.get('search')
    
    popular_quizzes = Quiz.objects.filter(is_published=True, language=current_lang)
    recent_quizzes = Quiz.objects.filter(is_published=True, language=current_lang)
    
    if search_query:
        from django.db.models import Q
        popular_quizzes = popular_quizzes.filter(
            Q(title__icontains=search_query) | Q(description__icontains=search_query)
        )
        recent_quizzes = recent_quizzes.filter(
            Q(title__icontains=search_query) | Q(description__icontains=search_query)
        )
    
    popular_quizzes = popular_quizzes.order_by('-plays_count')[:6]
    recent_quizzes = recent_quizzes.order_by('-created_at')[:6]
    
    themes = Theme.objects.annotate(quiz_count=Count('quizzes'))
    total_quizzes = Quiz.objects.filter(is_published=True, language=current_lang).count()
    from django.contrib.auth.models import User
    total_players = User.objects.count()
    total_plays = QuizSession.objects.filter(quiz__language=current_lang).count()
    
    context = {
        'popular_quizzes': popular_quizzes,
        'recent_quizzes': recent_quizzes,
        'themes': themes,
        'total_quizzes': total_quizzes,
        'total_players': total_players,
        'total_plays': total_plays,
        'search_query': search_query,
    }
    return render(request, 'index.html', context)


@login_required
def create_quiz(request):
    if request.method == 'POST':
        form = QuizCreateForm(request.POST)
        if form.is_valid():
            quiz = form.save(commit=False)
            quiz.creator = request.user
            quiz.save()
            return redirect('add_questions', quiz_id=quiz.id)
    else:
        form = QuizCreateForm()
    
    themes = Theme.objects.all()
    return render(request, 'create_quiz.html', {'form': form, 'themes': themes})


def quiz_detail(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id, is_published=True)
    questions = quiz.questions.all().order_by('order')
    total_points = sum(q.points for q in questions)
    
    user_best_score = None
    if request.user.is_authenticated:
        user_best_score = QuizSession.objects.filter(
            user=request.user, quiz=quiz
        ).order_by('-percentage').first()
    
    context = {
        'quiz': quiz,
        'questions': questions,
        'total_points': total_points,
        'user_best_score': user_best_score,
    }
    return render(request, 'quiz_detail.html', context)


@login_required
def play_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    questions = list(quiz.questions.all())
    
    if quiz.random_order:
        random.shuffle(questions)
    
    if request.method == 'POST':
        session = QuizSession.objects.create(
            user=request.user,
            quiz=quiz,
            max_score=sum(q.points for q in questions)
        )
        
        score = 0
        for question in questions:
            answer_key = f'question_{question.id}'
            user_answer = request.POST.get(answer_key, '').strip()
            is_correct = False
            
            # Skip if no answer was provided
            if not user_answer:
                continue
            
            if question.question_type in ['qcm', 'truefalse']:
                try:
                    selected_answer = Answer.objects.get(id=int(user_answer))
                    is_correct = selected_answer.is_correct
                    if is_correct:
                        score += question.points
                    UserAnswer.objects.create(
                        session=session,
                        question=question,
                        selected_answer=selected_answer,
                        is_correct=is_correct
                    )
                except (ValueError, Answer.DoesNotExist):
                    # Invalid answer ID, skip this question
                    continue
        
        session.score = score
        session.completed_at = timezone.now()
        session.calculate_percentage()
        session.save()
        
        profile = request.user.profile
        profile.total_points += score
        profile.quizzes_played += 1
        profile.update_level()
        
        if score == session.max_score:
            profile.add_badge("Perfect Score")
        if profile.quizzes_played == 10:
            profile.add_badge("Quiz Enthusiast")
        profile.save()
        
        quiz.update_stats()
        
        return redirect('quiz_results', session_id=session.id)
    
    context = {
        'quiz': quiz,
        'questions': questions,
        'total_questions': len(questions),
    }
    return render(request, 'play_quiz.html', context)


@login_required
def quiz_results(request, session_id):
    session = get_object_or_404(QuizSession, id=session_id, user=request.user)
    answers = session.answers.all().select_related('question', 'selected_answer')
    
    context = {
        'session': session,
        'answers': answers,
        'quiz': session.quiz,
    }
    return render(request, 'quiz_results.html', context)


@login_required
def my_quizzes(request):
    created = Quiz.objects.filter(creator=request.user)
    played = QuizSession.objects.filter(user=request.user).select_related('quiz').order_by('-completed_at')
    
    context = {
        'created_quizzes': created,
        'played_sessions': played,
    }
    return render(request, 'my_quizzes.html', context)

@login_required
def edit_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id, creator=request.user)
    if request.method == 'POST':
        form = QuizCreateForm(request.POST, instance=quiz)
        if form.is_valid():
            form.save()
            messages.success(request, 'Quiz mis à jour !')
            return redirect('add_questions', quiz_id=quiz.id)
    else:
        form = QuizCreateForm(instance=quiz)
    
    themes = Theme.objects.all()
    return render(request, 'create_quiz.html', {'form': form, 'themes': themes, 'edit_mode': True})


@login_required
def delete_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id, creator=request.user)
    quiz.delete()
    messages.success(request, 'Quiz supprimé !')
    return redirect('my_quizzes')
