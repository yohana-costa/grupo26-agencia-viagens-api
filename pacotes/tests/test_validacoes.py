from datetime import timedelta
from decimal import Decimal

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from pacotes.models import Pacote


def _payload_base(**overrides) -> dict:
    dados = {
        "destino": "Chapada Diamantina",
        "descricao": "Trilhas e cachoeiras.",
        "preco": "2100.00",
        "data_saida": (timezone.localdate() + timedelta(days=40)).isoformat(),
        "duracao_dias": 5,
        "vagas_total": 12,
        "vagas_disponiveis": 12,
        "ativo": True,
    }
    dados.update(overrides)
    return dados


class ValidacaoPacoteTests(APITestCase):
    def setUp(self):
        self.url = reverse("pacote-list")

    def test_preco_deve_ser_maior_que_zero(self):
        for preco in ("0.00", "-200.00"):
            resp = self.client.post(
                self.url, _payload_base(preco=preco), format="json"
            )
            self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("preco", resp.data)

    def test_data_saida_deve_estar_no_futuro(self):
        hoje = timezone.localdate()
        for delta in (0, -5):
            data_inv = (hoje + timedelta(days=delta)).isoformat()
            resp = self.client.post(
                self.url, _payload_base(data_saida=data_inv), format="json"
            )
            self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("data_saida", resp.data)

    def test_vagas_disponiveis_nao_pode_ultrapassar_total_no_post(self):
        resp = self.client.post(
            self.url,
            _payload_base(vagas_total=10, vagas_disponiveis=14),
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("vagas_disponiveis", resp.data)

    def test_vagas_disponiveis_nao_pode_ultrapassar_total_no_patch(self):
        pacote = Pacote.objects.create(
            destino="Jericoacoara",
            preco=Decimal("2200.00"),
            data_saida=timezone.localdate() + timedelta(days=50),
            duracao_dias=4,
            vagas_total=10,
            vagas_disponiveis=8,
        )
        url = reverse("pacote-detail", kwargs={"pk": pacote.pk})
        resp = self.client.patch(url, {"vagas_disponiveis": 11}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("vagas_disponiveis", resp.data)

    def test_rejeita_destino_em_branco_e_duracao_zero(self):
        resp_destino = self.client.post(
            self.url, _payload_base(destino="   "), format="json"
        )
        self.assertEqual(resp_destino.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("destino", resp_destino.data)

        resp_duracao = self.client.post(
            self.url, _payload_base(duracao_dias=0), format="json"
        )
        self.assertEqual(resp_duracao.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("duracao_dias", resp_duracao.data)
