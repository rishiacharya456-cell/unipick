from django import forms
from .models import SupportTicket, TicketMessage



class TicketCreateForm(forms.ModelForm):
    class Meta:
        model = SupportTicket
        fields = ('subject', 'description', 'category', 'priority')
        widgets = {
            'description': forms.Textarea(attrs={'rows':4}),
        }

class TicketMessageForm(forms.ModelForm):
    class Meta:
        model = TicketMessage
        fields = ('message', 'attachment')
        widgets = {
            'message': forms.Textarea(attrs={'rows':3, 'placeholder':'Write your reply...'}),
        }
