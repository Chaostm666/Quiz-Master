from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Question, Answer
from .forms import QuestionForm
from quiz_module.models import Quiz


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
                answer_texts = request.POST.getlist('answer_text[]')
                correct_index = request.POST.get('correct_answer_index')
                
                for i, text in enumerate(answer_texts):
                    if text.strip():
                        is_correct = (str(i) == correct_index)
                        Answer.objects.create(
                            question=question,
                            text=text.strip(),
                            is_correct=is_correct
                        )
            
            elif question.question_type == 'truefalse':
                correct_val = request.POST.get('tf_correct')
                Answer.objects.create(
                    question=question, 
                    text='Vrai', 
                    is_correct=(correct_val == 'true')
                )
                Answer.objects.create(
                    question=question, 
                    text='Faux', 
                    is_correct=(correct_val == 'false')
                )
            
            messages.success(request, 'Question ajoutée !')
            
            if 'save_and_continue' in request.POST:
                return redirect('add_questions', quiz_id=quiz.id)
            else:
                return redirect('quiz_detail', quiz_id=quiz.id)
        else:
            if 'save_and_continue' not in request.POST:
                if not request.POST.get('text') and quiz.questions.exists():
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


@login_required
def delete_question(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    quiz_id = question.quiz.id
    if question.quiz.creator == request.user:
        question.delete()
        messages.success(request, 'Question supprimée')
    return redirect('add_questions', quiz_id=quiz_id)

@login_required
def edit_question(request, question_id):
    question = get_object_or_404(Question, id=question_id, quiz__creator=request.user)
    quiz = question.quiz
    
    if request.method == 'POST':
        form = QuestionForm(request.POST)
        if form.is_valid():
            question.text = form.cleaned_data['text']
            question.question_type = form.cleaned_data['question_type']
            question.points = form.cleaned_data['points']
            question.save()
            
            # Delete old answers and recreate
            question.answers.all().delete()
            
            if question.question_type == 'qcm':
                answer_texts = request.POST.getlist('answer_text[]')
                correct_index = request.POST.get('correct_answer_index')
                for i, text in enumerate(answer_texts):
                    if text.strip():
                        is_correct = (str(i) == correct_index)
                        Answer.objects.create(question=question, text=text.strip(), is_correct=is_correct)
            elif question.question_type == 'truefalse':
                correct_val = request.POST.get('tf_correct')
                Answer.objects.create(question=question, text='Vrai', is_correct=(correct_val == 'true'))
                Answer.objects.create(question=question, text='Faux', is_correct=(correct_val == 'false'))
                
            messages.success(request, 'Question mise à jour !')
            return redirect('add_questions', quiz_id=quiz.id)
    else:
        form = QuestionForm(initial={
            'text': question.text,
            'question_type': question.question_type,
            'points': question.points,
        })
    
    context = {
        'quiz': quiz,
        'form': form,
        'edit_question': question,
        'edit_mode': True,
        'questions': quiz.questions.all().order_by('order'),
        'total_points': sum(q.points for q in quiz.questions.all()),
    }
    return render(request, 'add_questions.html', context)
