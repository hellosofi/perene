import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('funcionarios', '0003_tarefa_responsavel_perfil'),
        ('perene', '0011_adota_dados_sem_mercado'),
    ]

    operations = [
        migrations.AlterField(
            model_name='tarefa',
            name='mercado',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='tarefas', to='perene.mercado'),
        ),
    ]
