"""(d) A conferência bloqueia quando nome, nascimento ou processo divergem."""

from __future__ import annotations

import unittest

from esant.analise import AMARELO, VERDE, VERMELHO, analisar

from .util import TesteComRepositorio


class TestConferencia(TesteComRepositorio):
    def campo(self, caso_id, chave):
        a = analisar(self.repo, caso_id)
        return a, next(c for c in a.campos() if c.chave == chave)

    def test_caso_correto_nao_bloqueia(self):
        caso_id = self.importar_exemplo("01_medicamento")
        a = analisar(self.repo, caso_id)
        self.assertTrue(a.pode_levar, a.bloqueios)
        for chave in ("pac.nome", "pac.nascimento", "proc.numero"):
            self.assertEqual(next(c for c in a.campos() if c.chave == chave).status, VERDE, chave)

    def test_nome_divergente_bloqueia(self):
        caso_id = self.importar_exemplo("01_medicamento", paciente__nome="Mariana Aparecida dos Santos Pereira")
        a, c = self.campo(caso_id, "pac.nome")
        self.assertEqual(c.status, VERMELHO)
        self.assertFalse(a.pode_levar)

    def test_nascimento_divergente_bloqueia(self):
        caso_id = self.importar_exemplo("01_medicamento", paciente__data_nascimento="1961-03-15")
        a, c = self.campo(caso_id, "pac.nascimento")
        self.assertEqual(c.status, VERMELHO)
        self.assertFalse(a.pode_levar)

    def test_processo_divergente_bloqueia(self):
        caso_id = self.importar_exemplo("01_medicamento", processo__numero="0812345-67.2026.8.12.0002")
        a, c = self.campo(caso_id, "proc.numero")
        self.assertEqual(c.status, VERMELHO)
        self.assertFalse(a.pode_levar)

    def test_processo_sem_mascara_nao_e_divergencia(self):
        caso_id = self.importar_exemplo("01_medicamento", processo__numero="08123456720268120001")
        _, c = self.campo(caso_id, "proc.numero")
        self.assertEqual(c.status, VERDE)

    def test_nome_abreviado_nao_e_divergencia(self):
        caso_id = self.importar_exemplo("01_medicamento", paciente__nome="MARIA APARECIDA DOS SANTOS OLIVEIRA")
        _, c = self.campo(caso_id, "pac.nome")
        self.assertNotEqual(c.status, VERMELHO)

    def test_correcao_do_medico_resolve_e_fica_registrada(self):
        caso_id = self.importar_exemplo("01_medicamento", paciente__data_nascimento="1961-03-15")
        caso = self.repo.carregar(caso_id)
        caso.estado.setdefault("correcoes", {})["pac.nascimento"] = {"valor": "14/03/1961", "nota": "conferido no RG", "quando": "agora"}
        self.repo.salvar(caso)
        a, c = self.campo(caso_id, "pac.nascimento")
        self.assertEqual(c.status, VERDE)
        self.assertTrue(c.corrigido)
        self.assertTrue(a.pode_levar)

    def test_campo_so_na_solicitacao_fica_amarelo(self):
        caso_id = self.importar_exemplo("03_produto")
        _, c = self.campo(caso_id, "pac.nascimento")
        self.assertEqual(c.status, AMARELO)


if __name__ == "__main__":
    unittest.main()
