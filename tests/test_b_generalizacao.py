"""(b) Quase-identificadores generalizados: sem idade exata, município ou data exata."""

from __future__ import annotations

import re
import unittest
from datetime import date

from esant.envio_ia import preparar_envio_ia
from esant.generalizacao import Generalizador, faixa_etaria
from esant.protecao import GUARDA_DATAS

from .util import TesteComRepositorio, carregar_exemplo

REF = date(2026, 11, 10)
NASC = date(1979, 4, 21)  # 47 anos na data de referência


class TestGeneralizacao(unittest.TestCase):
    def setUp(self):
        self.g = Generalizador(REF, NASC)

    def test_idade_exata_vira_faixa(self):
        for entrada in ["Paciente de 47 anos.", "47 anos de idade", "Idade: 47", "idade 47 anos", "masc., 47a"]:
            saida = self.g.aplicar(entrada)
            self.assertNotRegex(saida, r"\b47\b", entrada)
            self.assertIn("faixa etária em anos: 40–49", saida, entrada)

    def test_idade_de_outra_pessoa_com_contexto_vira_faixa(self):
        saida = self.g.aplicar("Paciente com 33 anos à época do diagnóstico, diagnosticado aos 38 anos.")
        self.assertNotRegex(saida, r"\b3[38] anos\b")

    def test_duracoes_e_doses_preservadas(self):
        texto = ("Dor há 2 anos, tratada por 6 meses, com 3 anos de evolução. Insulina 2000 UI, 1/2 comprimido, "
                 "TFG 54 mL/min/1,73m², PA 120/80 mmHg.")
        self.assertEqual(self.g.aplicar(texto), texto)

    def test_datas_viram_intervalos(self):
        casos = {
            "em 12/09/2026": "há cerca de 2 meses",
            "05/09/2026": "há cerca de 2 meses",
            "12 de setembro de 2026": "há cerca de 2 meses",
            "2026-09-12": "há cerca de 2 meses",
            "março de 2024": "há cerca de 3 anos",
            "desde 2019": "desde há cerca de 7 anos",
            "RM (2024)": "RM (há cerca de 2 anos)",
            "em 03/11/2026": "há menos de 1 mês",
            "Campo Grande, 01/11/2026.": "Campo Grande, há menos de 1 mês.",
        }
        for entrada, esperado in casos.items():
            self.assertEqual(self.g.aplicar(entrada), esperado, entrada)

    def test_data_de_nascimento_omitida(self):
        for entrada in ["nascido em 21/04/1979", "DN 1979-04-21", "21 de abril de 1979"]:
            saida = self.g.aplicar(entrada)
            self.assertIn("[data de nascimento omitida]", saida)
            self.assertNotIn("1979", saida)

    def test_nenhuma_data_sobrevive_aos_detectores_da_guarda(self):
        texto = "Exame em 05/09/2026, outro em 2026-10-02, alta em 3 de março de 2025, retorno 10/2026, cirurgia em março/2023."
        saida = self.g.aplicar(texto)
        for r in GUARDA_DATAS:
            self.assertIsNone(r.search(saida), f"{r.pattern} achou data em: {saida}")

    def test_faixas(self):
        self.assertEqual(faixa_etaria(0), "faixa etária em anos: 0–1")
        self.assertEqual(faixa_etaria(9), "faixa etária em anos: 2–11")
        self.assertEqual(faixa_etaria(15), "faixa etária em anos: 12–17")
        self.assertEqual(faixa_etaria(21), "faixa etária em anos: 18–29")
        self.assertEqual(faixa_etaria(65), "faixa etária em anos: 60–69")
        self.assertEqual(faixa_etaria(93), "faixa etária em anos: 90 ou mais")


class TestGeneralizacaoNoPacote(TesteComRepositorio):
    def test_pacotes_sem_idade_exata_municipio_ou_data(self):
        from esant.municipios import MUNICIPIOS
        from esant.texto import normalizar
        for nome in ["01_medicamento", "02_procedimento", "03_produto", "04_varias_tecnologias", "06_conflito"]:
            sol, docs = carregar_exemplo(nome)
            caso_id = self.importar(sol, docs, nome)
            texto = preparar_envio_ia(self.repo, caso_id, "teste").texto
            nasc = date.fromisoformat(sol["paciente"]["data_nascimento"])
            ref = date.fromisoformat(sol["data_solicitacao"])
            idade = ref.year - nasc.year - ((ref.month, ref.day) < (nasc.month, nasc.day))
            self.assertNotRegex(texto, rf"\b{idade}\s*anos\b", nome)
            self.assertNotIn(str(nasc.year), texto, nome)
            for m in MUNICIPIOS:
                self.assertIsNone(re.search(r"(?<!\w)" + re.escape(normalizar(m)) + r"(?!\w)", normalizar(texto)),
                                  f"{nome}: município {m}")
            for r in GUARDA_DATAS:
                self.assertIsNone(r.search(texto), f"{nome}: data exata ({r.pattern})")


if __name__ == "__main__":
    unittest.main()
