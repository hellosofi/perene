from django import forms
from django.utils import timezone

from .models import Tarefa


class TarefaForm(forms.ModelForm):
    class Meta:
        model = Tarefa
        fields = ['titulo', 'area', 'responsavel', 'data', 'horario']
        labels = {
            'titulo': 'O que precisa ser feito',
            'area': 'Área (opcional)',
            'responsavel': 'Responsável',
            'data': 'Dia',
            'horario': 'Até que horas (opcional)',
        }
        widgets = {
            'titulo': forms.TextInput(attrs={'placeholder': 'Ex.: Conferir validade do balcão de frios'}),
            'area': forms.TextInput(attrs={'placeholder': 'Ex.: Frios e laticínios'}),
            'data': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'horario': forms.TimeInput(attrs={'type': 'time'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['responsavel'].empty_label = 'Sem responsável'
        self.fields['responsavel'].label_from_instance = lambda perfil: perfil.nome

    def clean_data(self):
        data = self.cleaned_data['data']
        if data < timezone.localdate():
            raise forms.ValidationError('Escolha hoje ou um dia depois.')
        return data

