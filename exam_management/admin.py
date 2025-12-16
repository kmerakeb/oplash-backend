#exam_management/admin.py

from django.contrib import admin
from django import forms
from django.contrib import admin
from django.utils.safestring import mark_safe
from django import forms
from django.utils.safestring import mark_safe

from django.contrib.admin.widgets import FilteredSelectMultiple
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.admin import UserAdmin
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy as _
from django.contrib.admin.widgets import FilteredSelectMultiple
from .models import Exam, ExamQuestion,SharedExam
from quiz_core.models import (
    Question, Choice, Tag, Category, SubCategory, TrueFalseQuestion, MultipleChoiceQuestion, EssayQuestion, ImageSelectQuestion, OrderingQuestion, ImageLabelQuestion, MatchingQuestion
)
from resources.models import Training

class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 0  # Let admin decide how many to show
    min_num = 2  # Minimum number of choices required
    ordering = ['order'] 

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "type", "category", "subcategory", "created_at", "image_tag")
    search_fields = ("text",)
    list_filter = ("type", "category", "subcategory")
    inlines = [ChoiceInline]

    def image_tag(self, obj):
        if obj.image:
            return mark_safe(f'<img src="{obj.image.url}" width="50" />')
        return "-"
    image_tag.short_description = "Image"

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

        if obj.type == 'TF':
            # Delete any non-True/False choices to avoid clutter
            obj.choices.exclude(text__in=["True", "False"]).delete()

            # Ensure only one of each choice exists
            true_choice, created = Choice.objects.get_or_create(question=obj, text="True")
            false_choice, created = Choice.objects.get_or_create(question=obj, text="False")

            # Default both to False initially
            true_choice.is_correct = true_choice.is_correct or False
            false_choice.is_correct = false_choice.is_correct or False

            true_choice.save()
            false_choice.save()


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name",)

class ExamAdminForm(forms.ModelForm):
    questions = forms.ModelMultipleChoiceField(
        queryset=Question.objects.all(),
        required=False,
        label=_("Questions"),
        widget=FilteredSelectMultiple(verbose_name=_("Questions"), is_stacked=False)
    )

    class Meta:
        model = Exam
        exclude = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            initial_questions = self.instance.exam_questions.values_list("question", flat=True)
            self.fields["questions"].initial = initial_questions

    def save(self, commit=True):
        instance = super().save(commit=False)
        if commit:
            instance.save()
        if instance.pk:
            instance.exam_questions.all().delete()
            for index, question in enumerate(self.cleaned_data["questions"]):
                ExamQuestion.objects.create(exam=instance, question=question, order=index)
        return instance

@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ("title", "status", "shuffle_questions")
    search_fields = ("title", "description", "tags")
    list_filter = ("status", "exam_type", "difficulty", "shuffle_questions", "shuffle_choices")


@admin.register(ExamQuestion)
class ExamQuestionAdmin(admin.ModelAdmin):
    list_display = ("exam_name", "question_text", "question_type", "question_category", "order")
    search_fields = ("exam__name", "question__text")
    list_filter = ("exam",)
    ordering = ("exam", "order")

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("exam", "question")

    def exam_name(self, obj):
        return obj.exam.name

    def question_text(self, obj):
        return obj.question.text[:50]

    def question_type(self, obj):
        return obj.question.get_type_display()

    def question_category(self, obj):
        return obj.question.category

@admin.register(ImageSelectQuestion)
class ImageSelectQuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "category", "subcategory", "created_at")
    inlines = [ChoiceInline]
    readonly_fields = ("type",)

    def get_queryset(self, request):
        return super().get_queryset(request).filter(type="IMG")

    def save_model(self, request, obj, form, change):
        obj.type = "IMG"
        super().save_model(request, obj, form, change)

class TrueFalseChoiceInline(admin.TabularInline):
    model = Choice
    extra = 0
    max_num = 2
    min_num = 2

    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)

        class CustomFormset(formset):
            def get_initial(self):
                if obj and obj.choices.count() == 2:
                    return []
                return [
                    {'text': 'True', 'is_correct': False, 'order': 0},
                    {'text': 'False', 'is_correct': False, 'order': 1},
                ]

        return CustomFormset



@admin.register(TrueFalseQuestion)
class TrueFalseQuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "category", "subcategory", "created_at")
    inlines = [TrueFalseChoiceInline]
    readonly_fields = ("type",)

    def get_queryset(self, request):
        return super().get_queryset(request).filter(type="TF")

    def save_model(self, request, obj, form, change):
        obj.type = 'TF'
        super().save_model(request, obj, form, change)
        obj.choices.exclude(text__in=["True", "False"]).delete()



@admin.register(MultipleChoiceQuestion)
class MultipleChoiceQuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "category", "subcategory", "created_at")
    inlines = [ChoiceInline]
    readonly_fields = ("type",)

    def get_queryset(self, request):
        return super().get_queryset(request).filter(type="MC")

    def save_model(self, request, obj, form, change):
        obj.type = "MC"
        super().save_model(request, obj, form, change)

@admin.register(EssayQuestion)
class EssayQuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "category", "subcategory", "created_at")
    readonly_fields = ("type",)

    def get_queryset(self, request):
        return super().get_queryset(request).filter(type="ES")

    def save_model(self, request, obj, form, change):
        obj.type = "ES"
        super().save_model(request, obj, form, change)
        # Remove any old choices that shouldn't exist
        obj.choices.all().delete()
admin.site.unregister(Question)


@admin.register(OrderingQuestion)
class OrderingQuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "category", "subcategory", "created_at")
    inlines = [ChoiceInline]
    readonly_fields = ("type",)

    def get_queryset(self, request):
        return super().get_queryset(request).filter(type="ORD")

    def save_model(self, request, obj, form, change):
        obj.type = "ORD"  # force type to ordering
        super().save_model(request, obj, form, change)

@admin.register(ImageLabelQuestion)
class ImageLabelQuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "category", "subcategory", "created_at")
    inlines = [ChoiceInline]
    readonly_fields = ("type",)

    def get_queryset(self, request):
        return super().get_queryset(request).filter(type="IML")

    def save_model(self, request, obj, form, change):
        obj.type = "IML"
        super().save_model(request, obj, form, change)



from django import forms
from quiz_core.models import Choice

class MatchingChoiceForm(forms.ModelForm):
    class Meta:
        model = Choice
        fields = ["text", "is_correct", "order"]

    def clean_text(self):
        text = self.cleaned_data["text"]
        if "::" not in text:
            raise forms.ValidationError("Each matching pair must be in the format 'left :: right'.")
        return text

class MatchingChoiceInline(admin.TabularInline):
    model = Choice
    form = MatchingChoiceForm  # Use the form above
    extra = 0
    min_num = 2
    ordering = ['order']


@admin.register(MatchingQuestion)
class MatchingQuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "category", "subcategory", "created_at")
    inlines = [MatchingChoiceInline]
    readonly_fields = ("type",)
    fieldsets = (
        (None, {
            "fields": ("text", "type", "category", "subcategory"),
            "description": "Enter matching pairs in format: <code>Left side :: Right side</code>. Use <strong>is_correct</strong> to mark valid matches."
        }),
    )
    def get_queryset(self, request):
        return super().get_queryset(request).filter(type="MTC")

    def save_model(self, request, obj, form, change):
        obj.type = "MTC"
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        
        # Validate choices after they're saved
        question = form.instance
        invalid_choices = []
        for choice in question.choices.all():
            if "::" not in choice.text:
                invalid_choices.append(choice.text)

        if invalid_choices:
            from django.contrib import messages
            messages.warning(
                request,
                f"The following choices are not valid matching pairs (missing '::'): {', '.join(invalid_choices)}"
            )

admin.site.register(SharedExam)


### dictionary admin

from django.contrib import admin

from django.contrib import admin
from .models import Dialect, DictionaryEntry

@admin.register(DictionaryEntry)
class DictionaryEntryAdmin(admin.ModelAdmin):
    list_display = ('term_latin', 'dialect', 'part_of_speech', 'translation_en')
    search_fields = ('term_latin', 'term_tifinagh', 'translation_en', 'translation_fr')
    list_filter = ('dialect', 'part_of_speech')

admin.site.register(Dialect)
