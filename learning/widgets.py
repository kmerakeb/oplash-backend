# quiz_app/learning/widgets.py

from django.forms import TextInput

class TifinaghKeyboardWidget(TextInput):
    class Media:
        css = {
            'all': ('keyboard/keyboard.css',)
        }
        js = ('keyboard/keyboard.js',)

    def render(self, name, value, attrs=None, renderer=None):
        attrs = attrs or {}
        # Ensure 'tifinagh-keyboard' is added to the class attribute
        current_class = attrs.get('class', '')
        if 'tifinagh-keyboard' not in current_class:
            attrs['class'] = (current_class + ' tifinagh-keyboard').strip()
        return super().render(name, value, attrs, renderer)
