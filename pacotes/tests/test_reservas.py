from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from pacotes.models import Pacote


class ReservarPacoteTests(APITestCase):
    fixtures = ["pacotes/fixtures/pacotes.json"]

    def setUp(self):
        # ID 2 = Fernando de Noronha (2 vagas disponíveis na fixture)
        self.noronha_url = reverse("pacote-reservar", kwargs={"pk": 2})

    def test_reservar_sem_corpo_desconta_uma_vaga(self):
        resp = self.client.post(self.noronha_url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["vagas_disponiveis"], 1)

    def test_reservar_esgota_vagas_e_proxima_tentativa_retorna_409(self):
        ok = self.client.post(
            self.noronha_url, {"quantidade": 2}, format="json"
        )
        self.assertEqual(ok.status_code, status.HTTP_200_OK)
        self.assertEqual(ok.data["vagas_disponiveis"], 0)

        conflito = self.client.post(
            self.noronha_url, {"quantidade": 1}, format="json"
        )
        self.assertEqual(conflito.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(conflito.data["vagas_disponiveis"], 0)
        self.assertEqual(conflito.data["quantidade_solicitada"], 1)

    def test_reservar_acima_do_disponivel_retorna_409(self):
        resp = self.client.post(
            self.noronha_url, {"quantidade": 5}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(resp.data["vagas_disponiveis"], 2)

    def test_reservar_em_pacote_inativo_retorna_409(self):
        Pacote.objects.filter(pk=1).update(ativo=False)
        url = reverse("pacote-reservar", kwargs={"pk": 1})
        resp = self.client.post(url, {"quantidade": 1}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("erro", resp.data)

    def test_reservar_quantidade_zero_retorna_400_e_id_inexistente_404(self):
        resp_400 = self.client.post(
            self.noronha_url, {"quantidade": 0}, format="json"
        )
        self.assertEqual(resp_400.status_code, status.HTTP_400_BAD_REQUEST)

        resp_404 = self.client.post(
            reverse("pacote-reservar", kwargs={"pk": 9999}),
            {"quantidade": 1},
            format="json",
        )
        self.assertEqual(resp_404.status_code, status.HTTP_404_NOT_FOUND)
