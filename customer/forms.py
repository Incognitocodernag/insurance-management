from django import forms
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.models import User
from . import models


class CustomerUserForm(forms.ModelForm):
    class Meta:
        model=User
        fields=['first_name','last_name','username','password']
        widgets = {
        'password': forms.PasswordInput()
        }

    def clean_password(self):
        password = self.cleaned_data['password']
        candidate_user = User(
            username=self.cleaned_data.get('username', ''),
            first_name=self.cleaned_data.get('first_name', ''),
            last_name=self.cleaned_data.get('last_name', ''),
        )
        validate_password(password, candidate_user)
        return password


class CustomerUpdateUserForm(forms.ModelForm):
    new_password = forms.CharField(
        label='New password',
        required=False,
        widget=forms.PasswordInput(),
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username']

    def clean_new_password(self):
        password = self.cleaned_data['new_password']
        if password:
            validate_password(password, self.instance)
        return password

class CustomerForm(forms.ModelForm):
    class Meta:
        model=models.Customer
        fields=['address','mobile','profile_pic']

