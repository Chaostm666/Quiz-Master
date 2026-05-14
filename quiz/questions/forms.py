from django import forms


class QuestionForm(forms.Form):
    text = forms.CharField(widget=forms.Textarea(attrs={'rows': 4, 'class': 'form-control', 'placeholder': 'Input the question payload...'}), label="Question")
    question_type = forms.ChoiceField(
        choices=[('qcm', 'QCM'), ('truefalse', 'Vrai/Faux')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    points = forms.IntegerField(
        min_value=1, max_value=100, initial=10,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
