import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('estoque', '0007_merge_0006_produto_mercado_0006_remove_produto_status'),
        ('perene', '0011_adota_dados_sem_mercado'),
    ]

    operations = [
        migrations.AlterField(
            model_name='produto',
            name='mercado',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='produtos', to='perene.mercado'),
        ),
    ]
