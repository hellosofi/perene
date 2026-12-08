from django.db import migrations


def adotar(apps, schema_editor):
    """O que está sem mercado vai para um mercado próprio. Nada é apagado."""
    modelos = [
        apps.get_model('estoque', 'Produto'),
        apps.get_model('funcionarios', 'Tarefa'),
        apps.get_model('perene', 'Notificacao'),
    ]
    orfaos = [modelo.objects.filter(mercado=None) for modelo in modelos]
    if any(lista.exists() for lista in orfaos):
        mercado = apps.get_model('perene', 'Mercado').objects.create(nome='Dados antigos sem mercado')
        for lista in orfaos:
            lista.update(mercado=mercado)


class Migration(migrations.Migration):
    # separada das que tornam o campo obrigatório: o PostgreSQL não aceita
    # mudar os dados e a tabela na mesma transação

    dependencies = [
        ('perene', '0010_mercado_demo'),
        ('estoque', '0007_merge_0006_produto_mercado_0006_remove_produto_status'),
        ('funcionarios', '0003_tarefa_responsavel_perfil'),
    ]

    operations = [migrations.RunPython(adotar, migrations.RunPython.noop)]
