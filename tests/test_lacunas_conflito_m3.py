"""M3 (fonte em todo campo), M10 (lacunas) e checagem de conflito de interesse."""

from __future__ import annotations

import json
import unittest
from datetime import date, timedelta

from esant.analise import CINZA, VERDE, AMARELO, analisar
from esant.conflito import checar, coincide

from .util import TesteComRepositorio


class TestM3Fontes(TesteComRepositorio):
    def test_todo_campo_preenchido_tem_fonte(self):
        for nome in ["01_medicamento", "02_procedimento", "03_produto", "04_varias_tecnologias", "05_lacunas", "06_conflito"]:
            caso_id = self.importar_exemplo(nome)
            for c in analisar(self.repo, caso_id).campos():
                if c.valor:
                    self.assertTrue(c.fontes, f"{nome}: campo {c.chave} preenchido sem fonte")
                if not c.valor and c.status == VERDE:
                    self.assertTrue(c.fontes, f"{nome}: {c.chave} verde sem fonte")

    def test_varias_tecnologias_viram_abas(self):
        caso_id = self.importar_exemplo("04_varias_tecnologias")
        a = analisar(self.repo, caso_id)
        self.assertEqual([t.rotulo for t in a.tecnologias], ["NT 4104-A", "NT 4104-B"])

    def test_regulatorio_sem_conferencia_fica_amarelo_e_com_base_local_fica_verde(self):
        caso_id = self.importar_exemplo("01_medicamento")
        c = next(c for c in analisar(self.repo, caso_id).campos() if c.chave == "tec0.registro_anvisa")
        self.assertEqual(c.status, AMARELO)
        refs = {"observacao": "teste", "tecnologias": {"Dapagliflozina": {"registro_anvisa": {
            "valor": "Sim — válido", "fonte": "Consulta ANVISA (teste)", "data_conferencia": date.today().isoformat()}}}}
        (self.repo.raiz / "referencias_verificadas.json").write_text(json.dumps(refs, ensure_ascii=False), encoding="utf-8")
        c = next(c for c in analisar(self.repo, caso_id).campos() if c.chave == "tec0.registro_anvisa")
        self.assertEqual((c.status, c.valor), (VERDE, "Sim — válido"))
        refs["tecnologias"]["Dapagliflozina"]["registro_anvisa"]["data_conferencia"] = (date.today() - timedelta(days=400)).isoformat()
        (self.repo.raiz / "referencias_verificadas.json").write_text(json.dumps(refs, ensure_ascii=False), encoding="utf-8")
        c = next(c for c in analisar(self.repo, caso_id).campos() if c.chave == "tec0.registro_anvisa")
        self.assertEqual(c.status, AMARELO)


class TestLacunas(TesteComRepositorio):
    def test_caso_com_lacunas(self):
        caso_id = self.importar_exemplo("05_lacunas")
        a = analisar(self.repo, caso_id)
        codigos = {l.codigo for l in a.lacunas}
        for esperado in ["sem_exame", "sem_tratamento_previo", "relatorio_sem_data", "relatorio_sem_crm",
                         "tec0_posologia", "urgencia_sem_fundamento"]:
            self.assertIn(esperado, codigos)
        self.assertIn("Ao Juízo da 2ª Vara Cível", a.pedido_complementacao)
        self.assertTrue(a.sugestao_devolucao)
        meios = next(c for c in a.campos() if c.chave == "diag.meios")
        self.assertEqual(meios.status, CINZA)
        self.assertEqual(meios.valor, "")  # nunca preenche a lacuna com suposição

    def test_caso_completo_sem_lacuna_critica(self):
        caso_id = self.importar_exemplo("01_medicamento")
        a = analisar(self.repo, caso_id)
        self.assertEqual([l.codigo for l in a.lacunas if l.critica], [])
        self.assertIsNone(a.sugestao_devolucao)


class TestConflito(unittest.TestCase):
    def test_lista_vazia_nao_acusa(self):
        self.assertFalse(checar(["Município de Terenos"], []).ha_conflito)

    def test_coincidencias(self):
        self.assertTrue(coincide("MUNICÍPIO DE TERENOS/MS", "Município de Terenos"))
        self.assertTrue(coincide("Prefeitura Municipal de Terenos", "Município de Terenos"))
        self.assertFalse(coincide("Estado de Mato Grosso do Sul", "Município de Terenos"))
        self.assertFalse(coincide("Município de Campo Grande", "Município de Terenos"))
        r = checar(["Município de Campo Grande e Estado de Mato Grosso do Sul"], ["Município de Campo Grande"])
        self.assertTrue(r.ha_conflito)
        self.assertTrue(r.bloqueia)

    def test_avaliacao_libera(self):
        r = checar(["Município de Terenos"], ["Município de Terenos"], {"justificativa": "sem relação", "quando": "x"})
        self.assertTrue(r.ha_conflito)
        self.assertFalse(r.bloqueia)


if __name__ == "__main__":
    unittest.main()
