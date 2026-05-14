from django.db import models


class Question(models.Model):
    QUESTION_TYPES = [
        ('qcm', 'QCM'),
        ('truefalse', 'Vrai/Faux'),
    ]
    
    quiz = models.ForeignKey('quiz_module.Quiz', on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    question_type = models.CharField(max_length=10, choices=QUESTION_TYPES, default='qcm')
    points = models.IntegerField(default=10)
    order = models.IntegerField(default=0)
    
    def __str__(self):
        return self.text[:50]


class Answer(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='answers')
    text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)
    
    def __str__(self):
        return self.text[:50]


class UserAnswer(models.Model):
    session = models.ForeignKey('quiz_module.QuizSession', on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_answer = models.ForeignKey(Answer, on_delete=models.CASCADE, null=True, blank=True)
    is_correct = models.BooleanField(default=False)
    
    def __str__(self):
        return f"Q{self.question.id}: {'Correct' if self.is_correct else 'Incorrect'}"
