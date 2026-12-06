from datetime import date

from django.conf import settings
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Count, Prefetch
from django.db.models.functions import TruncDate
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from ocorrencias.models import HistoricoStatusOcorrencia, Ocorrencia
from ocorrencias.services import historico_status_para_exibicao
from regioes.models import Regiao
from usuarios.models import FavoritoOcorrencia


def ocorrencias_do_mapa(usuario=None) -> list[dict]:
    """Lista as ocorrências com localização no formato do home_mapa.js."""
    # shortcut: envia todas as ocorrências; limitar à área visível se o volume crescer.
    consulta = (
        Ocorrencia.objects.filter(localizacao__isnull=False)
        .select_related("regiao")
        .prefetch_related(
            Prefetch(
                "mudancas_status",
                queryset=HistoricoStatusOcorrencia.objects.order_by(
                    "alterado_em", "pk"
                ),
            )
        )
    )
    favoritos_por_ocorrencia = {}
    if usuario is not None and usuario.is_authenticated:
        favoritos_por_ocorrencia = dict(
            FavoritoOcorrencia.objects.filter(usuario=usuario).values_list(
                "ocorrencia_id",
                "pk",
            )
        )

    return [
        {
            "id": ocorrencia.pk,
            "latitude": ocorrencia.localizacao.y,
            "longitude": ocorrencia.localizacao.x,
            "tipo": ocorrencia.get_tipo_display(),
            "categoria": ocorrencia.tipo,
            "data": ocorrencia.criada_em.isoformat(),
            "status": ocorrencia.get_status_display(),
            "bairro": ocorrencia.regiao.nome if ocorrencia.regiao else "",
            "descricao": ocorrencia.descricao,
            "historico": historico_status_para_exibicao(ocorrencia),
            "favorito_id": favoritos_por_ocorrencia.get(ocorrencia.pk),
        }
        for ocorrencia in consulta
    ]


def configuracao_mapa(usuario=None) -> dict:
    """Devolve a configuração pública do mapa com as ocorrências registradas."""
    padrao = settings.MAPA_PADRAO
    return {
        "centro": {
            "lat": float(padrao["lat"]),
            "lng": float(padrao["lng"]),
        },
        "zoom": int(padrao["zoom"]),
        "minZoom": 4,
        "maxZoom": 19,
        "ocorrencias": ocorrencias_do_mapa(usuario),
        "autenticado": bool(usuario and usuario.is_authenticated),
        "favoritos_url": reverse("favoritos"),
        "favorito_remover_url": reverse("favorito_remover", args=[0]),
        "login_url": reverse("login"),
    }


def home_view(request: HttpRequest) -> HttpResponse:
    """Renderiza a home, personalizada para usuários autenticados."""
    saudacao = ""
    if request.user.is_authenticated:
        nome = request.user.first_name.strip() or request.user.get_username()
        saudacao = f"Olá, {nome}"
    return render(request, "usuarios/inicio.html", {"saudacao": saudacao})


def mapa_view(request: HttpRequest) -> HttpResponse:
    """Renderiza o mapa interativo em página própria, pública para visitantes."""
    return render(
        request,
        "usuarios/mapa.html",
        {
            "mapa_config": configuracao_mapa(request.user),
            "tipos": Ocorrencia.Tipo.choices,
            "status": Ocorrencia.Status.choices,
        },
    )


def login_view(request: HttpRequest) -> HttpResponse:
    """Autentica o usuário e renderiza a tela em caso de falha."""
    next_url = (request.POST.get("next") or request.GET.get("next") or "").strip()
    if request.method != "POST":
        return render(request, "usuarios/login.html", {"next_url": next_url})

    email = (request.POST.get("email") or "").strip()
    senha = request.POST.get("senha") or ""
    usuario = authenticate(request, username=email, password=senha)

    if usuario is not None:
        login(request, usuario)
        if next_url and url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(next_url)
        return redirect("inicio")

    return render(
        request,
        "usuarios/login.html",
        {"erro": "E-mail ou senha inválidos.", "next_url": next_url},
    )


def validar_cadastro(
    nome: str, email: str, senha: str, confirmacao: str
) -> dict[str, str]:
    """Valida os dados do cadastro e devolve mensagens por campo."""
    erros: dict[str, str] = {}

    if not nome:
        erros["nome"] = "Informe seu nome completo."

    if not email:
        erros["email"] = "Informe seu e-mail."
    else:
        try:
            validate_email(email)
        except ValidationError:
            erros["email"] = "Informe um e-mail válido."
        else:
            if User.objects.filter(email__iexact=email).exists():
                erros["email"] = "Este e-mail já está cadastrado."

    if not senha:
        erros["senha"] = "Crie uma senha."
    elif len(senha) < 8:
        erros["senha"] = "A senha deve ter pelo menos 8 caracteres."

    if not confirmacao:
        erros["confirmacao_senha"] = "Confirme sua senha."
    elif senha and confirmacao != senha:
        erros["confirmacao_senha"] = "As senhas não coincidem."

    return erros


def criar_usuario(nome: str, email: str, senha: str) -> None:
    """Cria um usuário com o e-mail como username e a senha com hash."""
    partes = nome.split(maxsplit=1)
    User.objects.create_user(
        username=email,
        email=email,
        password=senha,
        first_name=partes[0],
        last_name=partes[1] if len(partes) > 1 else "",
    )


def cadastro_view(request: HttpRequest) -> HttpResponse:
    """Renderiza o cadastro e cria o usuário quando os dados são válidos."""
    if request.method != "POST":
        return render(request, "usuarios/cadastro.html")

    nome = (request.POST.get("nome") or "").strip()
    email = (request.POST.get("email") or "").strip()
    senha = request.POST.get("senha") or ""
    confirmacao = request.POST.get("confirmacao_senha") or ""

    erros = validar_cadastro(nome, email, senha, confirmacao)
    sucesso = ""

    if not erros:
        criar_usuario(nome, email, senha)
        sucesso = "Conta criada com sucesso. Acesse com seu e-mail e senha."
        nome = ""
        email = ""

    contexto = {
        "erros": erros,
        "valores": {"nome": nome, "email": email},
        "sucesso": sucesso,
    }
    return render(request, "usuarios/cadastro.html", contexto)


def estatisticas_view(request: HttpRequest) -> HttpResponse:
    """Renderiza as estatísticas filtradas por período, tipo e região."""
    filtros = request.GET
    erro = ""
    try:
        inicio = (
            date.fromisoformat(filtros["data_inicio"])
            if filtros.get("data_inicio")
            else None
        )
        fim = (
            date.fromisoformat(filtros["data_fim"]) if filtros.get("data_fim") else None
        )
    except ValueError:
        inicio = fim = None
        erro = "Informe datas válidas."
    if inicio and fim and inicio > fim:
        erro = "A data inicial deve ser anterior à final."
        inicio = fim = None

    consulta = Ocorrencia.objects.all()
    if inicio:
        consulta = consulta.filter(criada_em__date__gte=inicio)
    if fim:
        consulta = consulta.filter(criada_em__date__lte=fim)
    if tipo := filtros.get("tipo"):
        consulta = consulta.filter(tipo=tipo)
    if regiao := filtros.get("regiao"):
        consulta = consulta.filter(regiao__codigo=regiao)

    nomes = dict(Ocorrencia.Tipo.choices)
    por_tipo = consulta.values("tipo").annotate(quantidade=Count("id")).order_by("tipo")
    por_dia = (
        consulta.annotate(dia=TruncDate("criada_em"))
        .values("dia")
        .annotate(quantidade=Count("id"))
        .order_by("dia")
    )
    dados = {
        "total": consulta.count(),
        "por_tipo": [
            {"tipo": nomes.get(i["tipo"], i["tipo"]), "quantidade": i["quantidade"]}
            for i in por_tipo
        ],
        "por_data": [
            {"data": i["dia"].isoformat(), "quantidade": i["quantidade"]}
            for i in por_dia
        ],
    }
    return render(
        request,
        "usuarios/estatisticas.html",
        {
            "erro": erro,
            "filtros": filtros,
            "dados": dados,
            "tipos": Ocorrencia.Tipo.choices,
            "regioes": Regiao.objects.all(),
        },
    )
