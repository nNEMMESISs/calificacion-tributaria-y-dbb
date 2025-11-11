from django import forms
from django.contrib.auth.hashers import make_password
from .models import Usuarios

class LoginForm(forms.Form):
    username = forms.CharField(label='Usuario', max_length=150)
    password = forms.CharField(label='Contraseña', widget=forms.PasswordInput)


class UsuarioForm(forms.ModelForm):
    class Meta:
        model = Usuarios
        fields = '__all__'
        widgets = {
            'password': forms.PasswordInput(render_value=True)
        }

    def clean_password(self):
        password = self.cleaned_data.get('password')
        if self.instance.pk and password == self.instance.password:
            return password
        return make_password(password)


class CargaFactorForm(forms.Form):
    archivo_excel = forms.FileField(
        label='Seleccionar archivo Excel',
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'id': 'archivoFactor',
            'hidden': True,
            'onchange': "document.getElementById('formCargaFactor').submit();"
        })
    )

    ejercicio = forms.CharField(required=False, widget=forms.TextInput(attrs={'readonly': 'readonly', 'class': 'form-control'}))
    mercado = forms.CharField(required=False, widget=forms.TextInput(attrs={'readonly': 'readonly', 'class': 'form-control'}))
    nemo = forms.CharField(required=False, widget=forms.TextInput(attrs={'readonly': 'readonly', 'class': 'form-control'}))
    fec_pago = forms.CharField(required=False, widget=forms.TextInput(attrs={'readonly': 'readonly', 'class': 'form-control'}))
    sec_eve = forms.CharField(required=False, widget=forms.TextInput(attrs={'readonly': 'readonly', 'class': 'form-control'}))
    descripcion = forms.CharField(required=False, widget=forms.TextInput(attrs={'readonly': 'readonly', 'class': 'form-control'}))

    for i in range(8, 38):
        field_name = f'F{i:02}'
        locals()[field_name] = forms.FloatField(
            required=False,
            initial=0.00,
            widget=forms.NumberInput(attrs={
                'step': '0.000001',
                'class': 'form-control text-end',
                'style': 'width:80px;'
            })
        )
    del i, field_name  # limpia el espacio local