
from django import forms
from django.forms.widgets import RadioSelect, Textarea, HiddenInput, CheckboxSelectMultiple
from .models import Question, Choice, Tag
from django import forms
import json
from django.contrib.auth.forms import UserCreationForm
from django.forms.widgets import RadioSelect, Textarea, HiddenInput, CheckboxSelectMultiple
from exam_management.models import UserAnswer

from django.utils.safestring import mark_safe

def get_form_for_question(question, data=None):
    # Now accepts an optional `data` argument
    if question.type == "MC":
        return MultipleChoiceForm(question=question, data=data)
    elif question.type == "TF":
        return TrueFalseForm(question=question, data=data)
    elif question.type == "ES":
        return EssayForm(question=question, data=data)
    elif question.type == "ORD":
        return OrderingForm(question=question, data=data)
    elif question.type == "IMG":
        return ImageSelectForm(question=question, data=data)
    elif question.type == "IML":
        return ImageLabelSelectForm(question, data)
    elif question.type == "MTC":
        return MatchingForm(question=question, data=data)
    else:
        raise ValueError(f"Unsupported question type: '{question.type}'")
    
    
class MultipleChoiceForm(forms.Form):
    def __init__(self, question, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choices = [(choice.id, choice.text) for choice in question.choices.all()]
        if question.is_multi_select():
            self.fields['answer'] = forms.MultipleChoiceField(
                choices=choices,
                widget=forms.CheckboxSelectMultiple,
                label=question.text
            )
        else:
            self.fields['answer'] = forms.ChoiceField(
                choices=choices,
                widget=RadioSelect,
                label=question.text
            )

    def save(self, user, exam, question):
        selected_choices = self.cleaned_data['answer']
        if not isinstance(selected_choices, list):
            selected_choices = [selected_choices]  # For single choice, make it a list for consistency
        for choice_id in selected_choices:
            choice = Choice.objects.get(id=choice_id)
            is_correct = choice.is_correct
            UserAnswer.objects.create(
                user=user,
                exam=exam,
                question=question,
                selected_choice=choice,
                is_correct=is_correct
            )


class TrueFalseForm(forms.Form):
    def __init__(self, question, *args, **kwargs):
        super().__init__(*args, **kwargs)
        tf_choices = question.choices.filter(text__in=["True", "False"])
        choices = [(choice.id, choice.text) for choice in tf_choices]
        self.fields['answer'] = forms.ChoiceField(
            choices=choices,
            widget=RadioSelect,
            label=question.text
        )



class EssayForm(forms.Form):
    def __init__(self, question, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['answer'] = forms.CharField(
            label=question.text,
            widget=Textarea(attrs={"rows": 5, "cols": 80}),
            required=True  # Ensure that answer is required for essay questions
        )

    def save(self, user, exam, question):
        essay_text = self.cleaned_data['answer']
        # Save answer to the database
        user_answer = UserAnswer.objects.create(
            user=user,
            exam=exam,
            question=question,
            answer_text=essay_text,
            is_correct=False  # No automatic grading
        )
        return user_answer



from django.forms import HiddenInput, CharField

class OrderingForm(forms.Form):
    def __init__(self, question, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.choices = question.choices.order_by("order")

        for idx, choice in enumerate(self.choices):
            self.fields[f'choice_{idx}'] = CharField(
                initial=choice.id,  # use ID for validation
                widget=HiddenInput(),
                label=choice.text  # label used in template
            )
    def save(self, user, exam, question):
        ordered_ids = [
            int(self.cleaned_data[key])
            for key in sorted(self.cleaned_data.keys(), key=lambda x: int(x.split('_')[1]))
        ]
        correct_order = list(
            question.choices.order_by("order").values_list("id", flat=True)
        )
        is_correct = ordered_ids == correct_order

        UserAnswer.objects.create(
            user=user,
            exam=exam,
            question=question,
            is_correct=is_correct,
            answer_text=json.dumps(ordered_ids)
        )


class ImageSelectForm(forms.Form):
    def __init__(self, question, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choices = [
            (choice.id, mark_safe(f'<img src="{choice.image.url}" width="100">'))
            for choice in question.choices.all() if choice.image
        ]
        self.fields['answer'] = forms.ChoiceField(
            choices=choices,
            widget=RadioSelect,
            label=mark_safe(question.text)
        )

class AnswerForm(forms.Form):
    answer = forms.ModelChoiceField(
        queryset=Choice.objects.none(),
        widget=forms.RadioSelect,
        empty_label=None
    )

    def __init__(self, question, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['answer'].queryset = question.choices.all()

    def save(self, user, exam, question):
        # Assuming this method saves the user's choice after validating
        choice = self.cleaned_data['answer']
        user_answer = UserAnswer.objects.create(
            user=user,
            exam=exam,
            question=question,
            selected_choice=choice,
            is_correct=choice.is_correct
        )
        return user_answer

class ImageSelectForm(forms.Form):
    def __init__(self, question, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choices = [
            (choice.id, mark_safe(f'<img src="{choice.image.url}" width="100">'))
            for choice in question.choices.all() if choice.image
        ]
        self.fields['answer'] = forms.ChoiceField(
            choices=choices,
            widget=RadioSelect,
            label=mark_safe(question.text)
        )

class ImageLabelSelectForm(forms.Form):
    def __init__(self, question, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['answer'] = forms.ChoiceField(
            choices=[
                (choice.id, mark_safe(
                    f'<div style="text-align:center">'
                    f'<img src="{choice.image.url}" width="100"><br>{choice.text}'
                    f'</div>'
                ))
                for choice in question.choices.all() if choice.image
            ],
            widget=RadioSelect,
            label=mark_safe(question.text)
        )

class MatchingForm(forms.Form):
    def __init__(self, question, *args, **kwargs):
        super().__init__(*args, **kwargs)

        valid_choices = question.choices.filter(text__contains="::")

        # Extract correct and distractor pairs
        correct_pairs = []
        distractor_rights = []

        for choice in valid_choices:
            try:
                left, right = map(str.strip, choice.text.split("::", 1))
                if choice.is_correct:
                    correct_pairs.append((left, right))
                    print(f"Correct pair: {left} :: {right}")
                else:
                    distractor_rights.append(right)
            except ValueError:
                continue  # skip invalid format silently
                
        left_items = [left for left, _ in correct_pairs]
        right_items = sorted(set([right for _, right in correct_pairs] + distractor_rights))
       
        # Build form fields
        for idx, left_text in enumerate(left_items):
            self.fields[f'match_{idx}'] = forms.ChoiceField(
                label=left_text,
                choices=[(item, item) for item in right_items],
                widget=forms.Select
            )
        
        # For grading
        self.correct_pairs = {left: right for left, right in correct_pairs}
    def is_correct(self):
        user_pairs = {
            field.label: self.cleaned_data[name]
            for name, field in self.fields.items()
        }
        return user_pairs == self.correct_pairs
    
    def save(self, user, exam, question):
        user_pairs = {
            field.label: self.cleaned_data[name]
            for name, field in self.fields.items()
        }

        is_correct = user_pairs == self.correct_pairs

        UserAnswer.objects.create(
            user=user,
            exam=exam,
            question=question,
            is_correct=is_correct,
            answer_text=json.dumps(user_pairs)
        )
# discussion_forum/forms.py

from django import forms
from .models import Thread, Post
from .utils import get_default_category
from ckeditor.widgets import CKEditorWidget

class ThreadCreateForm(forms.ModelForm):
    content = forms.CharField(widget=forms.Textarea, label="Post Content", required=False)
    class Meta:
        model = Thread
        fields = ['title', 'category', 'content']
        widgets = {
            'content': CKEditorWidget(),
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].initial = get_default_category()

class PostCreateForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Write your reply...'}),
        }


class PostEditForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['content']
        widgets = {
            'content': CKEditorWidget(),
        }

