from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from pacotes.models import Cliente, Destino, Pacote, Reserva


def _saida_em(dias: int):
    return timezone.localdate() + timedelta(days=dias)


class ModelTests(TestCase):
    def test_representacao_textual_e_ordenacao(self):
        destino_gramado = Destino.objects.create(
            cidade="Gramado",
            pais="Brasil",
            descricao="Serra Gaúcha.",
        )
        destino_noronha = Destino.objects.create(
            cidade="Fernando de Noronha",
            pais="Brasil",
            descricao="Arquipélago em Pernambuco.",
        )
        gramado = Pacote.objects.create(
            destino=destino_gramado,
            preco=Decimal("3200.00"),
            data_saida=_saida_em(90),
            duracao_dias=4,
            vagas_total=30,
            vagas_disponiveis=30,
        )
        noronha = Pacote.objects.create(
            destino=destino_noronha,
            preco=Decimal("4800.00"),
            data_saida=_saida_em(20),
            duracao_dias=7,
            vagas_total=15,
            vagas_disponiveis=2,
        )
        self.assertEqual(
            str(noronha),
            f"{destino_noronha} - {noronha.data_saida}",
        )
        self.assertEqual(list(Pacote.objects.all()), [noronha, gramado])


class PacoteCRUDTests(APITestCase):
    fixtures = ["pacotes/fixtures/pacotes.json"]

    def test_listagem_inicial_paginada(self):
        resp = self.client.get(reverse("pacote-list"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["count"], 3)
        self.assertEqual(len(resp.data["results"]), 3)

    def test_criacao_consulta_edicao_e_remocao(self):
        bonito = Destino.objects.create(
            cidade="Bonito",
            pais="Brasil",
            descricao="Flutuação e trilhas no Mato Grosso do Sul.",
        )
        novo = {
            "destino": bonito.id,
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
        self.assertEqual(get_resp.data["destino"], bonito.id)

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


class EntidadesEProtecaoTests(APITestCase):
    fixtures = ["pacotes/fixtures/pacotes.json"]

    def test_crud_destinos_clientes_e_reservas(self):
        resp_dest = self.client.post(
            reverse("destino-list"),
            {
                "cidade": "Maceió",
                "pais": "Brasil",
                "descricao": "Praias de águas claras em Alagoas.",
                "atracoes": "Pajuçara, Ponta Verde",
            },
            format="json",
        )
        self.assertEqual(resp_dest.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp_dest.data["cidade"], "Maceió")

        resp_cli = self.client.post(
            reverse("cliente-list"),
            {
                "nome": "Maria Silva",
                "cpf": "12345678901",
                "passaporte": "AB123456",
                "telefone": "98999990000",
            },
            format="json",
        )
        self.assertEqual(resp_cli.status_code, status.HTTP_201_CREATED)
        cliente_id = resp_cli.data["id"]

        resp_res = self.client.post(
            reverse("reserva-list"),
            {
                "pacote": 1,
                "cliente": cliente_id,
                "quantidade_pessoas": 2,
                "valor_total": "5000.00",
                "status": "confirmada",
            },
            format="json",
        )
        self.assertEqual(resp_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp_res.data["status"], "confirmada")

    def test_apagar_registros_em_uso_retorna_409(self):
        cliente = Cliente.objects.create(
            nome="João Souza",
            cpf="11122233344",
            telefone="98988887777",
        )
        Reserva.objects.create(
            pacote_id=1,
            cliente=cliente,
            quantidade_pessoas=1,
            valor_total=Decimal("2500.00"),
        )

        # Destino 1 tem Pacote 1 vinculado
        del_destino = self.client.delete(
            reverse("destino-detail", kwargs={"pk": 1})
        )
        self.assertEqual(del_destino.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("erro", del_destino.data)

        # Pacote 1 tem Reserva vinculada
        del_pacote = self.client.delete(
            reverse("pacote-detail", kwargs={"pk": 1})
        )
        self.assertEqual(del_pacote.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("erro", del_pacote.data)

        # Cliente tem Reserva vinculada
        del_cliente = self.client.delete(
            reverse("cliente-detail", kwargs={"pk": cliente.pk})
        )
        self.assertEqual(del_cliente.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("erro", del_cliente.data)
