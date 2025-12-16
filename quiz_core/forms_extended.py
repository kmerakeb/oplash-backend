# quiz_core/forms_extended.py
"""
Extended Forms for Quiz Core - Enterprise Edition
==================================================
Forms for reviews, feedback, imports, and collaboration.
"""
from django import forms
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError

from .models import Question, Category, SubCategory, Tag, Choice
from .models_extended import (
    QuestionReview, QuestionComment, QuestionFeedback,
    QuestionPool, BulkImportLog
)


# ==================== REVIEW & COLLABORATION FORMS ====================

class QuestionReviewForm(forms.ModelForm):
    """Form for reviewing questions."""
    
    class Meta:
        model = QuestionReview
        fields = [
            'status',
            'clarity_rating',
            'difficulty_rating',
            'relevance_rating',
            'comments',
            'suggestions',
        ]
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
            'clarity_rating': forms.Select(
                choices=[(i, i) for i in range(1, 6)],
                attrs={'class': 'form-select'}
            ),
            'difficulty_rating': forms.Select(
                choices=[(i, i) for i in range(1, 6)],
                attrs={'class': 'form-select'}
            ),
            'relevance_rating': forms.Select(
                choices=[(i, i) for i in range(1, 6)],
                attrs={'class': 'form-select'}
            ),
            'comments': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': _('Provide detailed feedback on the question...')
            }),
            'suggestions': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': _('Suggest improvements...')
            }),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        status = cleaned_data.get('status')
        comments = cleaned_data.get('comments')
        
        # Require comments for rejected/needs_revision status
        if status in ['rejected', 'needs_revision'] and not comments:
            raise ValidationError({
                'comments': _('Comments are required when rejecting or requesting revisions.')
            })
        
        return cleaned_data


class QuestionCommentForm(forms.ModelForm):
    """Form for commenting on questions."""
    
    class Meta:
        model = QuestionComment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': _('Add your comment...'),
            }),
        }


class QuestionFeedbackForm(forms.ModelForm):
    """Form for submitting feedback on questions."""
    
    class Meta:
        model = QuestionFeedback
        fields = ['feedback_type', 'description']
        widgets = {
            'feedback_type': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': _('Please provide details about the issue...')
            }),
        }


# ==================== QUESTION CREATION FORMS ====================

class EnhancedQuestionForm(forms.ModelForm):
    """
    Enhanced question creation form with AI assistance.
    """
    
    # Additional fields for AI assistance
    auto_categorize = forms.BooleanField(
        required=False,
        initial=True,
        label=_('Auto-categorize using AI'),
        help_text=_('Let AI suggest the best category for this question')
    )
    
    predict_difficulty = forms.BooleanField(
        required=False,
        initial=True,
        label=_('Predict difficulty'),
        help_text=_('AI will estimate the difficulty level')
    )
    
    check_duplicates = forms.BooleanField(
        required=False,
        initial=True,
        label=_('Check for similar questions'),
        help_text=_('Search for potential duplicates')
    )
    
    class Meta:
        model = Question
        fields = [
            'text',
            'type',
            'explanation',
            'image',
            'category',
            'subcategory',
            'tags',
        ]
        widgets = {
            'text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': _('Enter your question here...')
            }),
            'type': forms.Select(attrs={'class': 'form-select'}),
            'explanation': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': _('Explain the correct answer...')
            }),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'subcategory': forms.Select(attrs={'class': 'form-select'}),
            'tags': forms.SelectMultiple(attrs={'class': 'form-control'}),
        }
    
    def clean_text(self):
        """Validate question text."""
        text = self.cleaned_data.get('text')
        
        if len(text) < 10:
            raise ValidationError(_('Question must be at least 10 characters long.'))
        
        if len(text) > 1000:
            raise ValidationError(_('Question is too long (max 1000 characters).'))
        
        # Check for question mark (helpful reminder)
        if '?' not in text and self.cleaned_data.get('type') != 'ES':
            # Warning, not error
            pass
        
        return text


class BulkChoiceForm(forms.Form):
    """Form for adding multiple choices at once."""
    
    choices_text = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 10,
            'placeholder': _(
                'Enter one choice per line.\n'
                'Prefix correct answers with * or +\n'
                'Example:\n'
                '* Correct answer\n'
                'Wrong answer 1\n'
                'Wrong answer 2'
            )
        }),
        label=_('Choices'),
        help_text=_('Enter choices, one per line. Mark correct answers with * or +')
    )
    
    def clean_choices_text(self):
        """Parse and validate choices."""
        text = self.cleaned_data.get('choices_text')
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        if len(lines) < 2:
            raise ValidationError(_('At least 2 choices are required.'))
        
        if len(lines) > 10:
            raise ValidationError(_('Maximum 10 choices allowed.'))
        
        # Check for at least one correct answer
        correct_count = sum(1 for line in lines if line.startswith(('*', '+')))
        if correct_count == 0:
            raise ValidationError(_('At least one correct answer must be marked with * or +'))
        
        return text
    
    def get_choices_list(self):
        """Return parsed choices as list of dicts."""
        text = self.cleaned_data.get('choices_text', '')
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        choices = []
        for order, line in enumerate(lines):
            is_correct = line.startswith(('*', '+'))
            choice_text = line[1:].strip() if is_correct else line
            
            choices.append({
                'text': choice_text,
                'is_correct': is_correct,
                'order': order
            })
        
        return choices


# ==================== POOL MANAGEMENT FORMS ====================

class QuestionPoolForm(forms.ModelForm):
    """Form for creating/editing question pools."""
    
    class Meta:
        model = QuestionPool
        fields = ['name', 'description', 'is_public', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Pool name')
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': _('Describe the purpose of this question pool...')
            }),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class AddQuestionsToPoolForm(forms.Form):
    """Form for adding questions to a pool."""
    
    questions = forms.ModelMultipleChoiceField(
        queryset=Question.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        label=_('Select Questions')
    )
    
    def __init__(self, *args, **kwargs):
        pool = kwargs.pop('pool', None)
        super().__init__(*args, **kwargs)
        
        if pool:
            # Exclude questions already in pool
            self.fields['questions'].queryset = Question.objects.exclude(
                pools=pool
            )


# ==================== IMPORT FORMS ====================

class BulkImportForm(forms.ModelForm):
    """Form for bulk importing questions."""
    
    class Meta:
        model = BulkImportLog
        fields = ['file_path', 'file_type']
        widgets = {
            'file_path': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.csv,.json,.xlsx,.xml'
            }),
            'file_type': forms.Select(attrs={'class': 'form-select'}),
        }
    
    def clean_file_path(self):
        """Validate uploaded file."""
        file = self.cleaned_data.get('file_path')
        
        if not file:
            raise ValidationError(_('Please select a file.'))
        
        # Check file size (max 10MB)
        if file.size > 10 * 1024 * 1024:
            raise ValidationError(_('File size must be less than 10MB.'))
        
        # Check file extension
        allowed_extensions = ['.csv', '.json', '.xlsx', '.xml']
        file_ext = file.name.lower().split('.')[-1]
        if f'.{file_ext}' not in allowed_extensions:
            raise ValidationError(
                _('Invalid file type. Allowed: CSV, JSON, XLSX, XML')
            )
        
        return file


# ==================== SEARCH & FILTER FORMS ====================

class QuestionSearchForm(forms.Form):
    """Advanced question search form."""
    
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('Search questions...'),
            'autocomplete': 'off'
        }),
        label=_('Search')
    )
    
    type = forms.ChoiceField(
        required=False,
        choices=[('', _('All Types'))] + Question._meta.get_field('type').choices,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label=_('Question Type')
    )
    
    category = forms.ModelChoiceField(
        required=False,
        queryset=Category.objects.all(),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label=_('Category'),
        empty_label=_('All Categories')
    )
    
    subcategory = forms.ModelChoiceField(
        required=False,
        queryset=SubCategory.objects.all(),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label=_('Subcategory'),
        empty_label=_('All Subcategories')
    )
    
    tags = forms.ModelMultipleChoiceField(
        required=False,
        queryset=Tag.objects.all(),
        widget=forms.SelectMultiple(attrs={'class': 'form-control'}),
        label=_('Tags')
    )
    
    difficulty_min = forms.FloatField(
        required=False,
        min_value=0.0,
        max_value=1.0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.1',
            'placeholder': '0.0'
        }),
        label=_('Min Difficulty')
    )
    
    difficulty_max = forms.FloatField(
        required=False,
        min_value=0.0,
        max_value=1.0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.1',
            'placeholder': '1.0'
        }),
        label=_('Max Difficulty')
    )
    
    quality_min = forms.FloatField(
        required=False,
        min_value=0.0,
        max_value=1.0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.1',
            'placeholder': '0.0'
        }),
        label=_('Min Quality')
    )
    
    sort_by = forms.ChoiceField(
        required=False,
        choices=[
            ('created_at', _('Newest First')),
            ('-created_at', _('Oldest First')),
            ('text', _('Question Text A-Z')),
            ('-text', _('Question Text Z-A')),
            ('analytics__difficulty_score', _('Easiest First')),
            ('-analytics__difficulty_score', _('Hardest First')),
            ('analytics__quality_score', _('Lowest Quality')),
            ('-analytics__quality_score', _('Highest Quality')),
            ('analytics__times_used', _('Least Used')),
            ('-analytics__times_used', _('Most Used')),
        ],
        initial='-created_at',
        widget=forms.Select(attrs={'class': 'form-select'}),
        label=_('Sort By')
    )


# ==================== ANALYTICS FORMS ====================

class AnalyticsFilterForm(forms.Form):
    """Form for filtering analytics reports."""
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label=_('From Date')
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label=_('To Date')
    )
    
    category = forms.ModelChoiceField(
        required=False,
        queryset=Category.objects.all(),
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label=_('All Categories')
    )
    
    include_archived = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label=_('Include archived questions')
    )


# ==================== EXPORT FORMS ====================

class ExportQuestionsForm(forms.Form):
    """Form for exporting questions in various formats."""
    
    FORMAT_CHOICES = [
        ('json', 'JSON'),
        ('csv', 'CSV'),
        ('xlsx', 'Excel'),
        ('pdf', 'PDF'),
        ('docx', 'Word Document'),
    ]
    
    format = forms.ChoiceField(
        choices=FORMAT_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label=_('Export Format')
    )
    
    include_choices = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label=_('Include choices')
    )
    
    include_explanations = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label=_('Include explanations')
    )
    
    include_analytics = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label=_('Include analytics data')
    )
    
    include_images = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label=_('Include images')
    )


# ==================== CATEGORY MANAGEMENT FORMS ====================

class CategoryForm(forms.ModelForm):
    """Form for creating/editing categories."""
    
    class Meta:
        model = Category
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Category name')
            }),
        }


class SubCategoryForm(forms.ModelForm):
    """Form for creating/editing subcategories."""
    
    class Meta:
        model = SubCategory
        fields = ['name', 'category', 'order']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Subcategory name')
            }),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'order': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0
            }),
        }


class TagForm(forms.ModelForm):
    """Form for creating/editing tags."""
    
    class Meta:
        model = Tag
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Tag name')
            }),
        }


# ==================== QUICK ACTIONS FORMS ====================

class QuickEditQuestionForm(forms.ModelForm):
    """Quick edit form for common fields."""
    
    class Meta:
        model = Question
        fields = ['text', 'explanation', 'category', 'subcategory', 'tags']
        widgets = {
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'explanation': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'subcategory': forms.Select(attrs={'class': 'form-select'}),
            'tags': forms.SelectMultiple(attrs={'class': 'form-control'}),
        }
