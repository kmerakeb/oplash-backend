from django import template
from quiz_core.models import Choice  # adjust import path to where your Choice model is

register = template.Library()

@register.filter
def get_choice_text(choice_id, question):
    try:
        return question.choices.get(id=choice_id).text
    except Choice.DoesNotExist:
        return '?'
from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    return dictionary.get(key)
