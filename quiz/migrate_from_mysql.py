"""
Migration script: MySQL quiz_db -> new SQLite database
Run with: python migrate_from_mysql.py
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'quiz.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

import pymysql
from django.contrib.auth.models import User
from django.db import transaction
from theme.models import Theme
from quiz_module.models import Quiz, QuizSession
from questions.models import Question, Answer, ShortAnswer, UserAnswer
from user.models import Profile

# ── Connect to old MySQL DB ──────────────────────────────────────────────────
print("Connecting to MySQL quiz_db...")
conn = pymysql.connect(
    host='localhost', user='root', password='', port=3306,
    db='quiz_db', charset='utf8mb4',
    cursorclass=pymysql.cursors.DictCursor
)
cursor = conn.cursor()
print("Connected!\n")

# ID mapping tables (old_id -> new_id)
user_id_map   = {}
theme_id_map  = {}
quiz_id_map   = {}
question_id_map = {}
answer_id_map = {}
session_id_map = {}

# ── 1. USERS ─────────────────────────────────────────────────────────────────
print("=== Migrating Users ===")
cursor.execute("SELECT * FROM auth_user ORDER BY id")
old_users = cursor.fetchall()

for u in old_users:
    existing = User.objects.filter(username=u['username']).first()
    if existing:
        print(f"  User '{u['username']}' already exists -> reusing id={existing.id}")
        user_id_map[u['id']] = existing.id
    else:
        new_user = User(
            username=u['username'],
            email=u['email'],
            first_name=u['first_name'],
            last_name=u['last_name'],
            is_staff=u['is_staff'],
            is_active=u['is_active'],
            is_superuser=u['is_superuser'],
            date_joined=u['date_joined'],
            last_login=u['last_login'],
            password=u['password'],   # Keep the original hashed password
        )
        new_user.save()
        user_id_map[u['id']] = new_user.id
        print(f"  Created user '{new_user.username}' -> id={new_user.id}")

print(f"  User map: {user_id_map}\n")

# ── 2. THEMES ────────────────────────────────────────────────────────────────
print("=== Migrating Themes ===")
cursor.execute("SELECT * FROM quiz_app_theme ORDER BY id")
old_themes = cursor.fetchall()

for t in old_themes:
    existing = Theme.objects.filter(name=t['name']).first()
    if existing:
        print(f"  Theme '{t['name']}' already exists -> reusing id={existing.id}")
        theme_id_map[t['id']] = existing.id
    else:
        new_theme = Theme.objects.create(
            name=t['name'],
            description=t.get('description', ''),
            icon=t.get('icon', 'fas fa-question-circle'),
        )
        theme_id_map[t['id']] = new_theme.id
        print(f"  Created theme '{new_theme.name}' -> id={new_theme.id}")

print(f"  Theme map: {theme_id_map}\n")

# ── 3. PROFILES ──────────────────────────────────────────────────────────────
print("=== Migrating Profiles ===")
cursor.execute("SELECT * FROM quiz_app_profile ORDER BY id")
old_profiles = cursor.fetchall()

for p in old_profiles:
    new_user_id = user_id_map.get(p['user_id'])
    if not new_user_id:
        print(f"  Skipping profile for missing user_id={p['user_id']}")
        continue
    try:
        profile = Profile.objects.get(user_id=new_user_id)
        # Update existing profile with old data
        profile.bio           = p.get('bio', '')
        profile.total_points  = p.get('total_points', 0)
        profile.quizzes_played = p.get('quizzes_played', 0)
        profile.quizzes_created = p.get('quizzes_created', 0)
        profile.level         = p.get('level', 1)
        profile.badges        = p.get('badges', '[]')
        profile.save()
        print(f"  Updated profile for user_id={new_user_id}")
    except Profile.DoesNotExist:
        Profile.objects.create(
            user_id=new_user_id,
            bio=p.get('bio', ''),
            total_points=p.get('total_points', 0),
            quizzes_played=p.get('quizzes_played', 0),
            quizzes_created=p.get('quizzes_created', 0),
            level=p.get('level', 1),
            badges=p.get('badges', '[]'),
        )
        print(f"  Created profile for user_id={new_user_id}")

print()

# ── 4. QUIZZES ───────────────────────────────────────────────────────────────
print("=== Migrating Quizzes ===")
cursor.execute("SELECT * FROM quiz_app_quiz ORDER BY id")
old_quizzes = cursor.fetchall()

for q in old_quizzes:
    new_creator_id = user_id_map.get(q['creator_id'])
    new_theme_id   = theme_id_map.get(q['theme_id'])

    if not new_creator_id:
        print(f"  Skipping quiz id={q['id']} - missing creator")
        continue
    if not new_theme_id:
        print(f"  Skipping quiz id={q['id']} - missing theme")
        continue

    new_quiz = Quiz.objects.create(
        title=q['title'],
        description=q['description'],
        difficulty=q['difficulty'],
        time_limit=q.get('time_limit', 0),
        random_order=bool(q.get('random_order', False)),
        is_published=bool(q.get('is_published', True)),
        plays_count=q.get('plays_count', 0),
        average_score=q.get('average_score', 0),
        creator_id=new_creator_id,
        theme_id=new_theme_id,
    )
    # Preserve original created_at
    Quiz.objects.filter(pk=new_quiz.pk).update(created_at=q['created_at'])
    quiz_id_map[q['id']] = new_quiz.id
    print(f"  Created quiz '{new_quiz.title}' -> id={new_quiz.id}")

print(f"  Quiz map: {quiz_id_map}\n")

# ── 5. QUESTIONS ─────────────────────────────────────────────────────────────
print("=== Migrating Questions ===")
cursor.execute("SELECT * FROM quiz_app_question ORDER BY id")
old_questions = cursor.fetchall()

for q in old_questions:
    new_quiz_id = quiz_id_map.get(q['quiz_id'])
    if not new_quiz_id:
        print(f"  Skipping question id={q['id']} - missing quiz")
        continue

    new_q = Question.objects.create(
        quiz_id=new_quiz_id,
        text=q['text'],
        question_type=q.get('question_type', 'qcm'),
        points=q.get('points', 10),
        order=q.get('order', 0),
    )
    question_id_map[q['id']] = new_q.id
    print(f"  Created question id={new_q.id}: {str(q['text'])[:40]}")

print(f"  Question map: {question_id_map}\n")

# ── 6. ANSWERS ───────────────────────────────────────────────────────────────
print("=== Migrating Answers ===")
cursor.execute("SELECT * FROM quiz_app_answer ORDER BY id")
old_answers = cursor.fetchall()

for a in old_answers:
    new_q_id = question_id_map.get(a['question_id'])
    if not new_q_id:
        print(f"  Skipping answer id={a['id']} - missing question")
        continue

    new_a = Answer.objects.create(
        question_id=new_q_id,
        text=a['text'],
        is_correct=bool(a['is_correct']),
    )
    answer_id_map[a['id']] = new_a.id
    print(f"  Created answer id={new_a.id}: {a['text'][:40]}")

print(f"  Answer map: {answer_id_map}\n")

# ── 7. SHORT ANSWERS ─────────────────────────────────────────────────────────
print("=== Migrating Short Answers ===")
cursor.execute("SELECT * FROM quiz_app_shortanswer ORDER BY id")
old_shorts = cursor.fetchall()

for s in old_shorts:
    new_q_id = question_id_map.get(s['question_id'])
    if not new_q_id:
        print(f"  Skipping short answer - missing question")
        continue
    ShortAnswer.objects.create(
        question_id=new_q_id,
        correct_text=s['correct_text'],
    )
    print(f"  Created short answer for question_id={new_q_id}")

print()

# ── 8. QUIZ SESSIONS ─────────────────────────────────────────────────────────
print("=== Migrating Quiz Sessions ===")
cursor.execute("SELECT * FROM quiz_app_quizsession ORDER BY id")
old_sessions = cursor.fetchall()

for s in old_sessions:
    new_user_id = user_id_map.get(s['user_id'])
    new_quiz_id = quiz_id_map.get(s['quiz_id'])

    if not new_user_id or not new_quiz_id:
        print(f"  Skipping session id={s['id']} - missing user or quiz")
        continue

    new_s = QuizSession.objects.create(
        user_id=new_user_id,
        quiz_id=new_quiz_id,
        score=s.get('score', 0),
        max_score=s.get('max_score', 0),
        percentage=s.get('percentage', 0),
        completed_at=s.get('completed_at'),
    )
    QuizSession.objects.filter(pk=new_s.pk).update(started_at=s['started_at'])
    session_id_map[s['id']] = new_s.id
    print(f"  Created session id={new_s.id} (user={new_user_id}, quiz={new_quiz_id})")

print(f"  Sessions migrated: {len(session_id_map)}\n")

# ── 9. USER ANSWERS ──────────────────────────────────────────────────────────
print("=== Migrating User Answers ===")
cursor.execute("SELECT * FROM quiz_app_useranswer ORDER BY id")
old_useranswers = cursor.fetchall()

migrated_ua = 0
for ua in old_useranswers:
    new_session_id  = session_id_map.get(ua['session_id'])
    new_question_id = question_id_map.get(ua['question_id'])
    new_answer_id   = answer_id_map.get(ua.get('selected_answer_id')) if ua.get('selected_answer_id') else None

    if not new_session_id or not new_question_id:
        print(f"  Skipping user answer id={ua['id']} - missing session or question")
        continue

    UserAnswer.objects.create(
        session_id=new_session_id,
        question_id=new_question_id,
        selected_answer_id=new_answer_id,
        short_answer_text=ua.get('short_answer_text', ''),
        is_correct=bool(ua.get('is_correct', False)),
        time_taken=ua.get('time_taken', 0),
    )
    migrated_ua += 1

print(f"  User answers migrated: {migrated_ua}\n")

# ── SUMMARY ──────────────────────────────────────────────────────────────────
conn.close()

print("=" * 50)
print("MIGRATION COMPLETE! Final counts in SQLite:")
print(f"  Users:        {User.objects.count()}")
print(f"  Themes:       {Theme.objects.count()}")
print(f"  Quizzes:      {Quiz.objects.count()}")
print(f"  Questions:    {Question.objects.count()}")
print(f"  Answers:      {Answer.objects.count()}")
print(f"  QuizSessions: {QuizSession.objects.count()}")
print(f"  UserAnswers:  {UserAnswer.objects.count()}")
print("=" * 50)
