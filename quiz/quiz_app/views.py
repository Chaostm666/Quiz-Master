from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate
from django.contrib import messages
from django.db.models import Count, Avg
from django.utils import timezone
from .models import *
from .forms import *
import random

def index(request):
    current_lang = request.session.get('lang', 'en')
    
    popular_quizzes = Quiz.objects.filter(is_published=True, language=current_lang).order_by('-plays_count')[:6]
    recent_quizzes = Quiz.objects.filter(is_published=True, language=current_lang).order_by('-created_at')[:6]
    themes = Theme.objects.annotate(quiz_count=Count('quizzes'))
    total_quizzes = Quiz.objects.filter(is_published=True, language=current_lang).count()
    total_players = User.objects.count()
    total_plays = QuizSession.objects.filter(quiz__language=current_lang).count()
    
    context = {
        'popular_quizzes': popular_quizzes,
        'recent_quizzes': recent_quizzes,
        'themes': themes,
        'total_quizzes': total_quizzes,
        'total_players': total_players,
        'total_plays': total_plays,
    }
    return render(request, 'index.html', context)

def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Inscription réussie ! Bienvenue sur QuizMaster.')
            return redirect('index')
    else:
        form = RegisterForm()
    return render(request, 'register.html', {'form': form})

@login_required
def profile_view(request):
    profile = request.user.profile
    user_sessions = QuizSession.objects.filter(user=request.user).order_by('-completed_at')[:10]
    created_quizzes = Quiz.objects.filter(creator=request.user)
    
    stats = {
        'total_quizzes_played': QuizSession.objects.filter(user=request.user).count(),
        'total_points': profile.total_points,
        'average_score': QuizSession.objects.filter(user=request.user).aggregate(Avg('percentage'))['percentage__avg'] or 0,
        'best_score': QuizSession.objects.filter(user=request.user).order_by('-percentage').first(),
    }
    
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profil mis à jour !')
            return redirect('profile')
    else:
        form = ProfileForm(instance=profile)
    
    context = {
        'profile': profile,
        'form': form,
        'stats': stats,
        'user_sessions': user_sessions,
        'created_quizzes': created_quizzes,
        'badges': profile.get_badges(),
    }
    return render(request, 'profile.html', context)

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

@login_required
def add_questions(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id, creator=request.user)
    
    if request.method == 'POST':
        form = QuestionForm(request.POST)
        if form.is_valid():
            question = Question.objects.create(
                quiz=quiz,
                text=form.cleaned_data['text'],
                question_type=form.cleaned_data['question_type'],
                points=form.cleaned_data['points'],
                order=quiz.questions.count()
            )
            
            if question.question_type == 'qcm':
                answers_data = [
                    (form.cleaned_data['answer1'], form.cleaned_data['correct_answer'] == '1'),
                    (form.cleaned_data['answer2'], form.cleaned_data['correct_answer'] == '2'),
                    (form.cleaned_data['answer3'], form.cleaned_data['correct_answer'] == '3'),
                    (form.cleaned_data['answer4'], form.cleaned_data['correct_answer'] == '4'),
                ]
                for text, is_correct in answers_data:
                    if text:
                        Answer.objects.create(question=question, text=text, is_correct=is_correct)
            
            elif question.question_type == 'truefalse':
                Answer.objects.create(question=question, text='Vrai', is_correct=False)
                Answer.objects.create(question=question, text='Faux', is_correct=False)
            
            elif question.question_type == 'short':
                ShortAnswer.objects.create(
                    question=question,
                    correct_text=form.cleaned_data['short_correct']
                )
            
            messages.success(request, 'Question ajoutée !')
            
            if 'save_and_continue' in request.POST:
                return redirect('add_questions', quiz_id=quiz.id)
            else:
                return redirect('quiz_detail', quiz_id=quiz.id)
    else:
        form = QuestionForm()
    
    questions = quiz.questions.all().order_by('order')
    total_points = sum(q.points for q in questions)
    
    context = {
        'quiz': quiz,
        'form': form,
        'questions': questions,
        'total_points': total_points,
    }
    return render(request, 'add_questions.html', context)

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
            
            elif question.question_type == 'short':
                correct = question.correct_answer
                is_correct = correct.check_answer(user_answer)
                if is_correct:
                    score += question.points
                UserAnswer.objects.create(
                    session=session,
                    question=question,
                    short_answer_text=user_answer,
                    is_correct=is_correct
                )
        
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

def leaderboard(request):
    global_leaderboard = Profile.objects.select_related('user').order_by('-total_points')[:20]
    
    quiz_leaderboard = {}
    top_quizzes = Quiz.objects.filter(is_published=True).order_by('-plays_count')[:10]
    for quiz in top_quizzes:
        top_scores = QuizSession.objects.filter(quiz=quiz).select_related('user').order_by('-percentage')[:5]
        quiz_leaderboard[quiz.id] = top_scores
    
    context = {
        'global_leaderboard': global_leaderboard,
        'quiz_leaderboard': quiz_leaderboard,
        'top_quizzes': top_quizzes,
    }
    return render(request, 'leaderboard.html', context)

@login_required
def my_quizzes(request):
    created = Quiz.objects.filter(creator=request.user)
    played = QuizSession.objects.filter(user=request.user).select_related('quiz').order_by('-completed_at')
    
    context = {
        'created_quizzes': created,
        'played_sessions': played,
    }
    return render(request, 'my_quizzes.html', context)

def theme_quizzes(request, theme_id):
    current_lang = request.session.get('lang', 'en')
    theme = get_object_or_404(Theme, id=theme_id)
    quizzes = Quiz.objects.filter(theme=theme, is_published=True, language=current_lang)
    
    context = {
        'theme': theme,
        'quizzes': quizzes,
    }
    return render(request, 'theme_quizzes.html', context)

@login_required
def delete_question(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    quiz_id = question.quiz.id
    if question.quiz.creator == request.user:
        question.delete()
        messages.success(request, 'Question supprimée')
    return redirect('add_questions', quiz_id=quiz_id)