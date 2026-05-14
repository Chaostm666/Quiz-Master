from django.shortcuts import render
from django.db.models import Max, OuterRef, Subquery
from user.models import Profile
from quiz_module.models import Quiz, QuizSession


def leaderboard(request):
    current_lang = request.session.get('lang', 'en')
    
    # Global top players
    global_leaderboard = Profile.objects.select_related('user').order_by('-total_points')[:20]
    
    quiz_leaderboard = {}
    top_quizzes = Quiz.objects.filter(is_published=True, language=current_lang).order_by('-plays_count')[:10]
    
    for quiz in top_quizzes:
        # For each quiz, get the best session per user
        # We use a subquery to find the best percentage for each user
        best_sessions = QuizSession.objects.filter(quiz=quiz).values('user').annotate(max_pct=Max('percentage'))
        
        # Now fetch the session objects that match those best percentages (deduplicated)
        top_scores = QuizSession.objects.filter(
            quiz=quiz,
            user__id__in=[s['user'] for s in best_sessions],
            percentage__in=[s['max_pct'] for s in best_sessions]
        ).select_related('user').order_by('-percentage', '-completed_at')[:5]
        
        # Extra step to ensure one entry per user if multiple sessions have same max score
        unique_scores = []
        seen_users = set()
        for score in top_scores:
            if score.user.id not in seen_users:
                unique_scores.append(score)
                seen_users.add(score.user.id)
        
        quiz_leaderboard[quiz.id] = unique_scores
    
    # Prepare the specific structure the template expects
    per_quiz_leaderboards = []
    for quiz in top_quizzes:
        per_quiz_leaderboards.append({
            'quiz': quiz,
            'top_scores': quiz_leaderboard.get(quiz.id, [])
        })

    context = {
        'top_players': global_leaderboard,
        'per_quiz_leaderboards': per_quiz_leaderboards,
    }
    return render(request, 'leaderboard.html', context)

