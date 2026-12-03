from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from pacotes.models import Pacote


class FiltrosPaginacaoEResumoTests(APITestCase):
    fixtures = ["pacotes/fixtures/pacotes.json"]

    def setUp(self):
        self.list_url = reverse("pacote-list")
        self.resumo_url = reverse("pacote-resumo")

    def test_filtro_destino_e_preco_max(self):
        resp_destino = self.client.get(self.list_url, {"destino": "noronha"})
        self.assertEqual(resp_destino.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_destino.data["count"], 1)

        resp_preco = self.client.get(self.list_url, {"preco_max": "3200.00"})
        destinos = [p["destino"] for p in resp_preco.data["results"]]
        self.assertEqual(destinos, ["Lençóis Maranhenses", "Gramado"])

    def test_filtro_preco_max_invalido_ou_negativo_retorna_400(self):
        for valor in ("caro", "-50"):
            resp = self.client.get(self.list_url, {"preco_max": valor})
            self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("preco_max", resp.data)

    def test_filtros_ativo_disponiveis_search_ordering_e_paginacao(self):
        Pacote.objects.filter(pk=3).update(ativo=False)
        resp_ativo = self.client.get(self.list_url, {"ativo": "false"})
        self.assertEqual(resp_ativo.data["count"], 1)

        Pacote.objects.filter(pk=2).update(vagas_disponiveis=0)
        resp_disp = self.client.get(
            self.list_url, {"apenas_disponiveis": "true"}
        )
        self.assertEqual(resp_disp.data["count"], 2)

        resp_search = self.client.get(self.list_url, {"search": "Gramado"})
        self.assertEqual(resp_search.data["results"][0]["destino"], "Gramado")

        resp_ord = self.client.get(self.list_url, {"ordering": "-preco"})
        self.assertEqual(
            [p["destino"] for p in resp_ord.data["results"]],
            ["Fernando de Noronha", "Gramado", "Lençóis Maranhenses"],
        )

        resp_pag = self.client.get(self.list_url, {"page": 1, "page_size": 2})
        self.assertEqual(len(resp_pag.data["results"]), 2)
        self.assertIsNotNone(resp_pag.data["next"])

    def test_resumo_executa_em_uma_unica_query(self):
        with self.assertNumQueries(1):
            resp = self.client.get(self.resumo_url)

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["total_pacotes"], 3)
        self.assertEqual(resp.data["total_vagas"], 65)
        self.assertEqual(resp.data["vagas_disponiveis"], 52)
        self.assertEqual(resp.data["vagas_ocupadas"], 13)
        self.assertEqual(resp.data["preco_medio"], "3500.00")

    def test_resumo_com_base_vazia(self):
        Pacote.objects.all().delete()
        resp = self.client.get(self.resumo_url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["total_pacotes"], 0)
        self.assertIsNone(resp.data["preco_medio"])
