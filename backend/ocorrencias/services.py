from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction

from .models import HistoricoStatusOcorrencia, Ocorrencia


def atualizar_status_ocorrencia(
    ocorrencia: Ocorrencia,
    status_novo: str,
    alterado_por: AbstractBaseUser,
) -> HistoricoStatusOcorrencia | None:
    """Persiste uma mudança de status e seu registro de histórico atomicamente."""
    with transaction.atomic():
        ocorrencia_atual = Ocorrencia.objects.select_for_update().get(
            pk=ocorrencia.pk
        )
        if status_novo == ocorrencia_atual.status:
            ocorrencia.status = ocorrencia_atual.status
            return None

        status_anterior = ocorrencia_atual.status
        ocorrencia_atual.status = status_novo
        ocorrencia_atual.save(update_fields=["status"])
        mudanca = HistoricoStatusOcorrencia.objects.create(
            ocorrencia=ocorrencia_atual,
            status_anterior=status_anterior,
            status_novo=status_novo,
            alterado_por=alterado_por,
        )
        ocorrencia.status = status_novo
        return mudanca


def historico_status_para_exibicao(
    ocorrencia: Ocorrencia,
) -> list[dict[str, str]]:
    """Serializa as mudanças confirmadas para as telas do usuário."""
    return [
        {
            "status": mudanca.get_status_novo_display(),
            "data": mudanca.alterado_em.isoformat(),
            "nota": (
                f"Status alterado de {mudanca.get_status_anterior_display()} "
                f"para {mudanca.get_status_novo_display()}."
            ),
        }
        for mudanca in ocorrencia.mudancas_status.all()
    ]
