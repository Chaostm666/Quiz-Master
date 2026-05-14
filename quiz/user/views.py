from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Avg
from .models import Profile
from .forms import RegisterForm, ProfileForm
from quiz_module.models import QuizSession, Quiz
import base64
from django.core.files.base import ContentFile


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


def profile_view(request, username=None):
    if username:
        viewed_user = get_object_or_404(User, username=username)
    else:
        if not request.user.is_authenticated:
            return redirect('login')
        viewed_user = request.user
    
    profile = viewed_user.profile
    user_sessions = QuizSession.objects.filter(user=viewed_user).order_by('-completed_at')[:10]
    created_quizzes = Quiz.objects.filter(creator=viewed_user)
    
    stats = {
        'total_quizzes_played': QuizSession.objects.filter(user=viewed_user).count(),
        'total_points': profile.total_points,
        'average_score': QuizSession.objects.filter(user=viewed_user).aggregate(Avg('percentage'))['percentage__avg'] or 0,
        'best_score': QuizSession.objects.filter(user=viewed_user).order_by('-percentage').first(),
    }
    
    form = None
    is_owner = (request.user == viewed_user)
    
    if is_owner:
        if request.method == 'POST':
            form = ProfileForm(request.POST, request.FILES, instance=profile)
            cropped_image_data = request.POST.get('cropped_image')
            
            if cropped_image_data:
                format, imgstr = cropped_image_data.split(';base64,')
                ext = format.split('/')[-1]
                data = ContentFile(base64.b64decode(imgstr), name=f'{viewed_user.username}_avatar.{ext}')
                profile.avatar = data
                profile.save()

            if form.is_valid():
                form.save()
                messages.success(request, 'Identité synchronisée avec succès !')
                return redirect('profile')
        else:
            form = ProfileForm(instance=profile)
    
    context = {
        'viewed_user': viewed_user,
        'profile': profile,
        'profile_form': form,
        'total_score': profile.total_points,
        'total_plays': stats['total_quizzes_played'],
        'played_sessions': user_sessions,
        'created_quizzes': created_quizzes,
        'badges': profile.get_badges(),
        'is_owner': is_owner,
    }
    return render(request, 'profile.html', context)

