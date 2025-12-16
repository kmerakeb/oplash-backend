#ai_tutor/forms.py
from django import forms

class MessageForm(forms.Form):
    message = forms.CharField(widget=forms.Textarea(attrs={
        'rows': 2,
        'placeholder': 'Ask your AI tutor...',
        'class': 'form-control'
    }))


from django import forms
from exam_management.models import Exam 

class ExamEditForm(forms.ModelForm):
    class Meta:
        model = Exam
        fields = ['name', 'description', 'total_questions', 'difficulty', 'question_types']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

