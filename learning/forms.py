# learning/forms.py
from django import forms
from tifinagh_keyboard.widgets import TifinaghKeyboardWidget 

class UserInputForm(forms.Form):
    def __init__(self, *args, script='latin', **kwargs):
        super().__init__(*args, **kwargs)

        if script == 'tifinagh':
            self.fields['user_input'] = forms.CharField(
                label='Your Answer (Tifinagh)',
                max_length=255,
                widget=TifinaghKeyboardWidget(attrs={
                    'class': 'form-control form-control-lg',
                    'placeholder': 'ⵜⵉⵏⴰⵡⴰ ⴰⵙⴻⵍⵍⵉ...',
                    'autocomplete': 'off',
                })
            )
        elif script == 'kabyle':
            self.fields['user_input'] = forms.CharField(
                label='Your Answer (Kabyle)',
                max_length=255,
                widget=forms.TextInput(attrs={
                    'class': 'form-control form-control-lg',
                    'placeholder': 'Sekcem awal n Taqbaylit...',
                    'autocomplete': 'off',
                })
            )
        else:  # default: Latin / general
            self.fields['user_input'] = forms.CharField(
                label='Your Answer',
                max_length=255,
                widget=forms.TextInput(attrs={
                    'class': 'form-control form-control-lg',
                    'placeholder': 'Type your answer...',
                    'autocomplete': 'off',
                })
            )




# # learning/forms.py
# from django import forms
# from tifinagh_keyboard.widgets import TifinaghKeyboardWidget

# class UserInputForm(forms.Form):
#     user_input = forms.CharField(
#         label='Your Answer',
#         max_length=255,
#         widget=TifinaghKeyboardWidget(attrs={
#             'class': 'form-control form-control-lg',
#             'placeholder': 'Type your answer...',
#             'autocomplete': 'off',
#         })
#     )

# # forms.py
# from django import forms
# from .widgets import TifinaghKeyboardWidget

# class keyboardForm(forms.Form):
#     message = forms.CharField(widget=TifinaghKeyboardWidget())
