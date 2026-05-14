from django.shortcuts import render, get_object_or_404
from .models import Theme
from quiz_module.models import Quiz


def theme_quizzes(request, theme_id):
    current_lang = request.session.get('lang', 'en')
    theme = get_object_or_404(Theme, id=theme_id)
    quizzes = Quiz.objects.filter(theme=theme, is_published=True, language=current_lang)
    
    context = {
        'theme': theme,
        'quizzes': quizzes,
    }
    return render(request, 'theme_quizzes.html', context)

