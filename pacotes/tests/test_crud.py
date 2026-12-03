from datetime import timedelta
from decimal import Decimal

from django.contrib.admin.sites import AdminSite
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from pacotes.admin import PacoteAdmin
from pacotes.models import Pacote


def _saida_em(dias: int):
    return timezone.localdate() + timedelta(days=dias)


class ModelEAdminTests(TestCase):
    def test_representacao_textual_e_ordenacao(self):
        gramado = Pacote.objects.create(
            destino="Gramado",
            preco=Decimal("3200.00"),
            data_saida=_saida_em(90),
            duracao_dias=4,
            vagas_total=30,
            vagas_disponiveis=30,
        )
        noronha = Pacote.objects.create(
            destino="Fernando de Noronha",
            preco=Decimal("4800.00"),
            data_saida=_saida_em(20),
            duracao_dias=7,
            vagas_total=15,
            vagas_disponiveis=2,
        )
        self.assertEqual(
            str(noronha),
            f"Fernando de Noronha - saída em {noronha.data_saida:%d/%m/%Y}",
        )
        self.assertEqual(list(Pacote.objects.all()), [noronha, gramado])

    def test_colunas_formatadas_no_admin(self):
        admin_inst = PacoteAdmin(Pacote, AdminSite())
        pacote = Pacote(
            destino="Lençóis Maranhenses",
            preco=Decimal("2500.50"),
            data_saida=_saida_em(30),
            duracao_dias=5,
            vagas_total=20,
            vagas_disponiveis=14,
        )
        self.assertEqual(admin_inst.preco_formatado(pacote), "R$ 2.500,50")
        self.assertEqual(admin_inst.ocupacao(pacote), "14 / 20")


class PacoteCRUDTests(APITestCase):
    fixtures = ["pacotes/fixtures/pacotes.json"]

    def test_listagem_inicial_paginada(self):
        resp = self.client.get(reverse("pacote-list"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["count"], 3)
        self.assertEqual(len(resp.data["results"]), 3)

    def test_criacao_consulta_edicao_e_remocao(self):
        novo = {
            "destino": "Bonito",
            "descricao": "Flutuação e trilhas no Mato Grosso do Sul.",
            "preco": "2890.00",
            "data_saida": _saida_em(60).isoformat(),
            "duracao_dias": 5,
            "vagas_total": 18,
            "vagas_disponiveis": 18,
            "ativo": True,
        }
        criado = self.client.post(reverse("pacote-list"), novo, format="json")
        self.assertEqual(criado.status_code, status.HTTP_201_CREATED)
        pacote_id = criado.data["id"]

        detalhe_url = reverse("pacote-detail", kwargs={"pk": pacote_id})
        get_resp = self.client.get(detalhe_url)
        self.assertEqual(get_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(get_resp.data["destino"], "Bonito")

        put_resp = self.client.put(
            detalhe_url,
            {**novo, "preco": "3050.00", "vagas_disponiveis": 15},
            format="json",
        )
        self.assertEqual(put_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(put_resp.data["vagas_disponiveis"], 15)

        patch_resp = self.client.patch(
            detalhe_url, {"preco": "2990.00"}, format="json"
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_resp.data["preco"], "2990.00")

        del_resp = self.client.delete(detalhe_url)
        self.assertEqual(del_resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Pacote.objects.filter(pk=pacote_id).exists())

    def test_erros_404_e_405(self):
        resp_404 = self.client.get(reverse("pacote-detail", kwargs={"pk": 9999}))
        self.assertEqual(resp_404.status_code, status.HTTP_404_NOT_FOUND)

        resp_405 = self.client.delete(reverse("pacote-list"))
        self.assertEqual(resp_405.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
