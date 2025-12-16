# exam_management/forms_extended.py
"""
Extended Forms for Exam Management - Enterprise Edition
========================================================
Complete forms package from EMPTY forms.py!

Forms for exam creation, taking, grading, and management.
"""
from django import forms
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
from django.db.models import Q

from .models import Exam, ExamAttempt, UserAnswer, ExamQuestion, SharedExam
from .models_extended import (
    ExamSettings, ExamInvitation, GradingRubric, ManualGrade,
    ExamFeedback, ExamCertificate
)
from quiz_core.models import Question, Category, SubCategory, Tag


# ==================== EXAM CREATION & MANAGEMENT ====================

class ExamCreateForm(forms.ModelForm):
    """
    Rich form for creating exams with all settings.
    """
    
    # Additional fields for question selection
    select_questions_from = forms.ChoiceField(
        choices=[
            ('manual', _('Select Manually')),
            ('category', _('Auto-select by Category')),
            ('random', _('Random Selection')),
        ],
        initial='manual',
        widget=forms.RadioSelect,
        label=_('Question Selection Method')
    )
    
    questions = forms.ModelMultipleChoiceField(
        queryset=Question.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label=_('Select Questions')
    )
    
    class Meta:
        model = Exam
        fields = [
            'name',
            'description',
            'category',
            'subcategory',
            'image',
            'difficulty',
            'is_active',
            'is_published',
            'is_featured',
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Enter exam name')
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': _('Describe the exam...')
            }),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'subcategory': forms.Select(attrs={'class': 'form-select'}),
            'difficulty': forms.Select(attrs={'class': 'form-select'}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_published': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_featured': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Make fields required
        self.fields['name'].required = True
        self.fields['category'].required = False
        
        # If editing, populate questions
        if self.instance.pk:
            self.fields['questions'].initial = self.instance.exam_questions.values_list(
                'question_id', flat=True
            )
    
    def clean_name(self):
        """Validate exam name."""
        name = self.cleaned_data.get('name')
        if len(name) < 3:
            raise ValidationError(_('Exam name must be at least 3 characters long.'))
        return name
    
    def save(self, commit=True):
        """Save exam and create questions."""
        instance = super().save(commit=commit)
        
        if commit and self.cleaned_data.get('questions'):
            # Clear existing questions
            instance.exam_questions.all().delete()
            
            # Add selected questions
            for order, question in enumerate(self.cleaned_data['questions']):
                ExamQuestion.objects.create(
                    exam=instance,
                    question=question,
                    order=order
                )
            
            # Update total
            instance.total_questions = self.cleaned_data['questions'].count()
            instance.save()
        
        return instance


class ExamSettingsForm(forms.ModelForm):
    """
    Form for configuring exam settings.
    """
    
    class Meta:
        model = ExamSettings
        fields = [
            'time_limit_minutes',
            'extra_time_percent',
            'passing_score',
            'allow_partial_credit',
            'max_attempts',
            'retake_delay_hours',
            'show_correct_answers',
            'show_correct_after_minutes',
            'start_time',
            'end_time',
            'show_results_immediately',
            'show_score_breakdown',
            'show_question_feedback',
            'require_webcam',
            'lock_browser',
            'detect_tab_switches',
            'prevent_copy_paste',
            'randomize_questions',
            'randomize_choices',
        ]
        widgets = {
            'time_limit_minutes': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': _('Leave blank for no limit')
            }),
            'extra_time_percent': forms.NumberInput(attrs={'class': 'form-control'}),
            'passing_score': forms.NumberInput(attrs={'class': 'form-control'}),
            'max_attempts': forms.NumberInput(attrs={'class': 'form-control'}),
            'retake_delay_hours': forms.NumberInput(attrs={'class': 'form-control'}),
            'show_correct_after_minutes': forms.NumberInput(attrs={'class': 'form-control'}),
            'start_time': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'end_time': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'allow_partial_credit': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'show_correct_answers': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'show_results_immediately': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'show_score_breakdown': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'show_question_feedback': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'require_webcam': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'lock_browser': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'detect_tab_switches': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'prevent_copy_paste': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'randomize_questions': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'randomize_choices': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def clean(self):
        """Validate settings."""
        cleaned_data = super().clean()
        
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        
        if start_time and end_time and start_time >= end_time:
            raise ValidationError({
                'end_time': _('End time must be after start time.')
            })
        
        passing_score = cleaned_data.get('passing_score')
        if passing_score and (passing_score < 0 or passing_score > 100):
            raise ValidationError({
                'passing_score': _('Passing score must be between 0 and 100.')
            })
        
        return cleaned_data


class QuestionSelectionForm(forms.Form):
    """
    Form for selecting questions for an exam.
    """
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label=_('Filter by Category')
    )
    
    subcategory = forms.ModelChoiceField(
        queryset=SubCategory.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label=_('Filter by Subcategory')
    )
    
    question_type = forms.ChoiceField(
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label=_('Filter by Type')
    )
    
    difficulty = forms.ChoiceField(
        required=False,
        choices=[('', _('All'))] + [
            ('easy', _('Easy')),
            ('medium', _('Medium')),
            ('hard', _('Hard'))
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
        label=_('Filter by Difficulty')
    )
    
    num_questions = forms.IntegerField(
        required=False,
        min_value=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': _('Number of questions to select')
        }),
        label=_('Number of Questions')
    )


# ==================== EXAM TAKING ====================

class ExamStartForm(forms.Form):
    """
    Form displayed before starting an exam.
    Accept terms and conditions.
    """
    accept_terms = forms.BooleanField(
        required=True,
        label=_('I have read and accept the exam rules'),
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    webcam_enabled = forms.BooleanField(
        required=False,
        label=_('Webcam is enabled (if required)'),
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )


class AnswerSubmissionForm(forms.Form):
    """
    Generic form for submitting answers.
    Actual fields are dynamically added based on question type.
    """
    question_id = forms.UUIDField(widget=forms.HiddenInput())
    
    def __init__(self, question, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.question = question
        self.fields['question_id'].initial = question.id
        
        # Add answer field based on question type
        if question.type in ['MC', 'TF']:
            # Multiple choice or True/False
            choices = [(c.id, c.text) for c in question.choices.all()]
            
            if question.is_multi_select():
                self.fields['answer'] = forms.MultipleChoiceField(
                    choices=choices,
                    widget=forms.CheckboxSelectMultiple,
                    required=False
                )
            else:
                self.fields['answer'] = forms.ChoiceField(
                    choices=choices,
                    widget=forms.RadioSelect,
                    required=False
                )
        
        elif question.type == 'ES':
            # Essay question
            self.fields['answer'] = forms.CharField(
                widget=forms.Textarea(attrs={
                    'class': 'form-control',
                    'rows': 10,
                    'placeholder': _('Type your answer here...')
                }),
                required=False
            )


# ==================== GRADING ====================

class ManualGradeForm(forms.ModelForm):
    """
    Form for manually grading essay questions.
    """
    
    class Meta:
        model = ManualGrade
        fields = ['points_awarded', 'max_points', 'feedback', 'rubric_scores']
        widgets = {
            'points_awarded': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.5'
            }),
            'max_points': forms.NumberInput(attrs={'class': 'form-control'}),
            'feedback': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': _('Provide feedback to the student...')
            }),
            'rubric_scores': forms.HiddenInput(),
        }
    
    def clean(self):
        """Validate grading."""
        cleaned_data = super().clean()
        
        points_awarded = cleaned_data.get('points_awarded')
        max_points = cleaned_data.get('max_points')
        
        if points_awarded and max_points and points_awarded > max_points:
            raise ValidationError({
                'points_awarded': _('Points awarded cannot exceed maximum points.')
            })
        
        return cleaned_data


class GradingRubricForm(forms.ModelForm):
    """
    Form for creating grading rubrics.
    """
    
    class Meta:
        model = GradingRubric
        fields = ['name', 'description', 'criteria', 'max_points']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Rubric name')
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
            'criteria': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 6,
                'placeholder': _('Enter criteria as JSON')
            }),
            'max_points': forms.NumberInput(attrs={'class': 'form-control'}),
        }


class BulkGradingForm(forms.Form):
    """
    Form for grading multiple answers at once.
    """
    user_answer_ids = forms.MultipleChoiceField(
        widget=forms.CheckboxSelectMultiple,
        label=_('Select Answers to Grade')
    )
    
    points_awarded = forms.FloatField(
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label=_('Points Awarded (for all)')
    )
    
    feedback = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3
        }),
        required=False,
        label=_('Feedback (for all)')
    )


# ==================== SHARING & INVITATIONS ====================

class ShareExamForm(forms.ModelForm):
    """
    Form for sharing exams with specific users.
    """
    
    users = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': _('Enter usernames or emails, one per line')
        }),
        label=_('Share with Users'),
        help_text=_('Enter usernames or emails separated by commas or new lines')
    )
    
    class Meta:
        model = SharedExam
        fields = ['notes']
        widgets = {
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': _('Optional message...')
            }),
        }
    
    def clean_users(self):
        """Parse and validate users."""
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        users_input = self.cleaned_data.get('users', '')
        usernames = [u.strip() for u in users_input.replace(',', '\n').split('\n') if u.strip()]
        
        if not usernames:
            raise ValidationError(_('Please enter at least one username or email.'))
        
        users = User.objects.filter(
            Q(username__in=usernames) | Q(email__in=usernames)
        )
        
        if users.count() == 0:
            raise ValidationError(_('No valid users found.'))
        
        return users


class ExamInvitationForm(forms.ModelForm):
    """
    Form for sending exam invitations.
    """
    
    class Meta:
        model = ExamInvitation
        fields = ['user', 'expires_at', 'notes']
        widgets = {
            'user': forms.Select(attrs={'class': 'form-select'}),
            'expires_at': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2
            }),
        }


# ==================== FEEDBACK & CERTIFICATES ====================

class ExamFeedbackForm(forms.ModelForm):
    """
    Form for students to provide feedback on exams.
    """
    
    class Meta:
        model = ExamFeedback
        fields = [
            'difficulty_rating',
            'quality_rating',
            'time_adequate',
            'comments',
            'suggested_improvements'
        ]
        widgets = {
            'difficulty_rating': forms.RadioSelect(
                choices=ExamFeedback.RATING_CHOICES
            ),
            'quality_rating': forms.RadioSelect(
                choices=ExamFeedback.RATING_CHOICES
            ),
            'time_adequate': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'comments': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': _('Your feedback...')
            }),
            'suggested_improvements': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': _('How can we improve?')
            }),
        }


class CertificateRequestForm(forms.Form):
    """
    Form for requesting a certificate.
    """
    full_name = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('Full name as it should appear on certificate')
        }),
        label=_('Full Name')
    )
    issued_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label=_('Date of Issue')
    )

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': _('Email address for delivery')
        }),
        label=_('Email Address')
    )


# ==================== SEARCH & FILTERS ====================

class ExamSearchForm(forms.Form):
    """
    Advanced search form for exams.
    """
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('Search exams...'),
            'autocomplete': 'off'
        }),
        label=_('Search')
    )
    
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label=_('All Categories')
    )
    
    difficulty = forms.ChoiceField(
        required=False,
        choices=[('', _('All Difficulties'))] + list(Exam._meta.get_field('difficulty').choices),
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    status = forms.ChoiceField(
        required=False,
        choices=[
            ('', _('All')),
            ('not_started', _('Not Started')),
            ('in_progress', _('In Progress')),
            ('completed', _('Completed')),
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
        label=_('My Status')
    )
    
    sort_by = forms.ChoiceField(
        required=False,
        choices=[
            ('-created_at', _('Newest First')),
            ('created_at', _('Oldest First')),
            ('name', _('Name A-Z')),
            ('-name', _('Name Z-A')),
        ],
        initial='-created_at',
        widget=forms.Select(attrs={'class': 'form-select'})
    )


# ==================== ADMIN UTILITIES ====================

class ExamDuplicateForm(forms.Form):
    """
    Form for duplicating exams with options.
    """
    new_name = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('New exam name')
        }),
        label=_('New Exam Name')
    )
    
    copy_questions = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label=_('Copy Questions')
    )
    
    copy_settings = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label=_('Copy Settings')
    )
    
    set_as_draft = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label=_('Set as Draft')
    )
