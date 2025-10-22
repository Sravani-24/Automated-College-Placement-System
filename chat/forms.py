from django import forms
from .models import Message


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ['content', 'message_type', 'file_attachment']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Type your message...'
            }),
            'message_type': forms.Select(attrs={'class': 'form-control'}),
            'file_attachment': forms.FileInput(attrs={'class': 'form-control'})
        }






