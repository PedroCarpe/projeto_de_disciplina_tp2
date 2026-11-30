from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q

from ocorrencias.models import Ocorrencia
from usuarios.models import Notificacao

User = get_user_model()


def notificar_alteracao_status(
    ocorrencia,
    status_anterior,
) -> int:
    """
    Gera notificações para o autor e os seguidores de uma
    ocorrência quando seu status é alterado.

    Respeita as preferências de notificações dos usuários.

    Retorna a quantidade de notificações criadas.
    """

    if ocorrencia.status == status_anterior:
        return 0

    destinatarios = (
        User.objects.filter(
            Q(pk=ocorrencia.usuario_id)
            | Q(
                favoritos_ocorrencias__ocorrencia=ocorrencia,
            ),
            is_active=True,
        )
        .filter(
            Q(
                preferencia_notificacao__notificar_status=True,
            )
            | Q(
                preferencia_notificacao__isnull=True,
            )
        )
        .distinct()
        .values_list("pk", flat=True)
    )

    mensagem = (
        f"A ocorrência #{ocorrencia.pk} "
        f"({ocorrencia.get_tipo_display()}) "
        f"teve seu status alterado para "
        f'"{ocorrencia.get_status_display()}".'
    )

    notificacoes = [
        Notificacao(
            usuario_id=usuario_id,
            ocorrencia=ocorrencia,
            tipo=Notificacao.Tipo.STATUS,
            mensagem=mensagem,
        )
        for usuario_id in destinatarios
    ]

    notificacoes_criadas = Notificacao.objects.bulk_create(
        notificacoes,
    )

    return len(notificacoes_criadas)


@transaction.atomic
def notificar_nova_ocorrencia(ocorrencia) -> int:
    Ocorrencia.objects.select_for_update().get(pk=ocorrencia.pk)

    criterio_tipo = Q(
        preferencia_notificacao__notificar_tipos=True,
        preferencia_notificacao__tipos__codigo=ocorrencia.tipo,
    )

    criterio_interesse = criterio_tipo

    if ocorrencia.regiao_id is not None:
        criterio_regiao = Q(preferencia_notificacao__notificar_regioes=True) & (
            Q(preferencia_notificacao__todas_regioes=True)
            | Q(preferencia_notificacao__regioes__pk=ocorrencia.regiao_id)
        )
        criterio_interesse |= criterio_regiao

    ja_notificados = Notificacao.objects.filter(
        ocorrencia=ocorrencia,
        tipo=Notificacao.Tipo.NOVA_OCORRENCIA,
    ).values_list("usuario_id", flat=True)

    destinatarios = (
        User.objects.filter(criterio_interesse, is_active=True)
        .exclude(pk=ocorrencia.usuario_id)
        .exclude(pk__in=ja_notificados)
        .distinct()
        .values_list("pk", flat=True)
    )

    mensagem = (
        f"Uma nova ocorrência #{ocorrencia.pk} "
        f"({ocorrencia.get_tipo_display()}) foi registrada"
    )

    if ocorrencia.regiao_id is not None:
        mensagem += f" em {ocorrencia.regiao.nome}"

    mensagem += "."

    notificacoes = Notificacao.objects.bulk_create(
        [
            Notificacao(
                usuario_id=usuario_id,
                ocorrencia=ocorrencia,
                tipo=Notificacao.Tipo.NOVA_OCORRENCIA,
                mensagem=mensagem,
            )
            for usuario_id in destinatarios
        ]
    )

    return len(notificacoes)
