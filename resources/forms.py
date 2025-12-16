# forms.py
from django import forms
from .models import Article

class GeneratedArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = ['title', 'overview', 'image', 'content']
        widgets = {
            'overview': forms.Textarea(attrs={'rows': 2}),
            'content': forms.Textarea(attrs={'rows': 10}),
        }
