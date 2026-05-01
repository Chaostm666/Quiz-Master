from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Quiz, Question, Answer, ShortAnswer, Theme, Profile

class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
        return user

class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['bio', 'avatar']

class QuizCreateForm(forms.ModelForm):
    class Meta:
        model = Quiz
        fields = ['title', 'description', 'theme', 'difficulty', 'time_limit', 'random_order']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }

class QuestionForm(forms.Form):
    text = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), label="Question")
    question_type = forms.ChoiceField(choices=[('qcm', 'QCM'), ('truefalse', 'Vrai/Faux'), ('short', 'Réponse courte')])
    points = forms.IntegerField(min_value=1, max_value=100, initial=10)
    
    
    answer1 = forms.CharField(max_length=500, required=False, label="Réponse 1")
    answer2 = forms.CharField(max_length=500, required=False, label="Réponse 2")
    answer3 = forms.CharField(max_length=500, required=False, label="Réponse 3")
    answer4 = forms.CharField(max_length=500, required=False, label="Réponse 4")
    correct_answer = forms.ChoiceField(choices=[('1', 'Réponse 1'), ('2', 'Réponse 2'), ('3', 'Réponse 3'), ('4', 'Réponse 4')], required=False)
    
   
    short_correct = forms.CharField(max_length=500, required=False, label="Réponse correcte")