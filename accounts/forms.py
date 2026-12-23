
from django import forms
from .models import ResumeProject


class ResumeProjectForm(forms.ModelForm):

    class Meta:
        model = ResumeProject

        fields = [
            'project_title',
            'technologies',
            'description',
        ]

        widgets = {
            'project_title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter project title'
            }),

            'technologies': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Python, Django, HTML, CSS'
            }),

            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Explain your project...',
                'rows': 5
            }),
        }
