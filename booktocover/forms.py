from django import forms
from .models import BookProject

class BookProjectForm(forms.ModelForm):
    class Meta:
        model = BookProject
        fields = ['title','pdf_file']
        widgets = {
            'title':forms.TextInput(attrs={'class':'form-control','placeholder':'Enter Book Title'}),
     
            'pdf_file': forms.FileInput(attrs={'class':'form-control'}),
        }