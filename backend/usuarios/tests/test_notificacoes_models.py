from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from ocorrencias.models import Ocorrencia
from usuarios.models import Notificacao

User = get_user_model()


class NotificacaoModelTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = User.objects.create_user(username="usuario")
        cls.outro_usuario = User.objects.create_user(username="outro")
        cls.autor = User.objects.create_user(username="autor")

        cls.ocorrencia = Ocorrencia.objects.create(
            usuario=cls.autor,
            tipo=Ocorrencia.Tipo.BURACO,
        )

    def criar_notificacao(self, **alteracoes):
        dados = {
            "usuario": self.usuario,
            "ocorrencia": self.ocorrencia,
            "tipo": Notificacao.Tipo.NOVA_OCORRENCIA,
            "mensagem": "Nova ocorrência registrada.",
        }
        dados.update(alteracoes)
        return Notificacao.objects.create(**dados)

    def test_criar_notificacao(self):
        notificacao = self.criar_notificacao()

        self.assertEqual(notificacao.usuario, self.usuario)
        self.assertEqual(notificacao.ocorrencia, self.ocorrencia)
        self.assertFalse(notificacao.lida)
        self.assertIsNone(notificacao.lida_em)
        self.assertIsNotNone(notificacao.criada_em)

    def test_marcar_como_lida(self):
        notificacao = self.criar_notificacao()
        notificacao.marcar_como_lida()
        notificacao.refresh_from_db()

        self.assertTrue(notificacao.lida)
        self.assertIsNotNone(notificacao.lida_em)

        data_leitura = notificacao.lida_em
        notificacao.marcar_como_lida()

        self.assertEqual(notificacao.lida_em, data_leitura)

    def test_multiplas_notificacoes_status(self):
        self.criar_notificacao(tipo=Notificacao.Tipo.STATUS)
        self.criar_notificacao(tipo=Notificacao.Tipo.STATUS)

        self.assertEqual(Notificacao.objects.count(), 2)

    def test_impedir_nova_ocorrencia_duplicada(self):
        self.criar_notificacao()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.criar_notificacao()

    def test_independencia_entre_usuarios(self):
        primeira = self.criar_notificacao()
        segunda = self.criar_notificacao(usuario=self.outro_usuario)

        primeira.marcar_como_lida()
        segunda.refresh_from_db()

        self.assertTrue(primeira.lida)
        self.assertFalse(segunda.lida)

    def test_relacionamentos(self):
        notificacao = self.criar_notificacao()

        self.assertIn(notificacao, self.usuario.notificacoes.all())
        self.assertIn(notificacao, self.ocorrencia.notificacoes.all())

    def test_excluir_usuario(self):
        self.criar_notificacao()
        self.usuario.delete()

        self.assertFalse(Notificacao.objects.exists())
        self.assertTrue(Ocorrencia.objects.filter(pk=self.ocorrencia.pk).exists())

    def test_excluir_ocorrencia(self):
        self.criar_notificacao()
        self.ocorrencia.delete()

        self.assertFalse(Notificacao.objects.exists())
        self.assertTrue(User.objects.filter(pk=self.usuario.pk).exists())
