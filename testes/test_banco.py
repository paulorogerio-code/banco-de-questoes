import json
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from banco import criar_banco, escolher_questoes, gerar_prova, importar


def banco_com_exemplo():
    banco = criar_banco(Path(":memory:"))
    caminho = Path(__file__).resolve().parents[1] / "exemplos" / "questoes-exemplo.json"
    importar(banco, json.loads(caminho.read_text(encoding="utf-8")))
    return banco


class TestBanco(unittest.TestCase):
    def test_importar_nao_duplica(self):
        banco = banco_com_exemplo()
        caminho = Path(__file__).resolve().parents[1] / "exemplos" / "questoes-exemplo.json"
        de_novo = importar(banco, json.loads(caminho.read_text(encoding="utf-8")))
        self.assertEqual(de_novo, 0)

    def test_prova_equilibrada_por_assunto(self):
        banco = banco_com_exemplo()
        escolhidas = escolher_questoes(banco, "Desenvolvimento de Sistemas", 5)
        assuntos = Counter(questao["assunto"] for questao in escolhidas)
        self.assertEqual(len(assuntos), 5)

    def test_gabarito_fora_da_prova(self):
        banco = banco_com_exemplo()
        prova, gabarito = gerar_prova(
            banco, "Revisão", "Desenvolvimento de Sistemas", 5
        )
        self.assertNotIn("Gabarito", prova)
        self.assertIn("Arquivo do professor", gabarito)


if __name__ == "__main__":
    unittest.main()
