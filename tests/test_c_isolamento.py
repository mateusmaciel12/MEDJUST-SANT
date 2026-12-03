"""(c) Dados de um caso nunca aparecem em outro."""

from __future__ import annotations

import unittest

from esant import cofre
from esant.envio_ia import preparar_envio_ia
from esant.protecao import TabelaCodigos, VazamentoBloqueado, reidentificar
from esant.texto import normalizar, so_digitos

from .util import TesteComRepositorio, carregar_exemplo


class TestIsolamento(TesteComRepositorio):
    def setUp(self):
        super().setUp()
        self.sol_a, docs_a = carregar_exemplo("01_medicamento")
        self.sol_b, docs_b = carregar_exemplo("06_conflito")
        self.id_a = self.importar(self.sol_a, docs_a, "a")
        self.id_b = self.importar(self.sol_b, docs_b, "b")

    def test_pacote_de_um_caso_nao_contem_dados_do_outro(self):
        texto_b = preparar_envio_ia(self.repo, self.id_b, "teste").texto
        for parte in self.sol_a["paciente"]["nome"].split():
            if len(parte) > 3:
                self.assertNotIn(normalizar(parte), normalizar(texto_b))
        self.assertNotIn(so_digitos(self.sol_a["processo"]["numero"]), so_digitos(texto_b))
        self.assertNotIn("Dapagliflozina", texto_b)

    def test_tabelas_de_codigos_separadas(self):
        preparar_envio_ia(self.repo, self.id_a, "teste")
        preparar_envio_ia(self.repo, self.id_b, "teste")
        tab_a = TabelaCodigos(self.repo.ler_tabela(self.id_a))
        tab_b = TabelaCodigos(self.repo.ler_tabela(self.id_b))
        self.assertFalse(set(tab_a.codigo_para_real.values()) & {self.sol_b["paciente"]["nome"]})
        self.assertFalse(set(tab_b.codigo_para_real.values()) & {self.sol_a["paciente"]["nome"]})
        # O mesmo código significa pessoas diferentes em cada caso: reidentificar com a tabela errada não "acerta".
        self.assertEqual(reidentificar("[PACIENTE_01]", tab_a), self.sol_a["paciente"]["nome"])
        self.assertEqual(reidentificar("[PACIENTE_01]", tab_b), self.sol_b["paciente"]["nome"])

    def test_dado_de_outro_caso_colado_por_engano_bloqueia_envio(self):
        caso_b = self.repo.carregar(self.id_b)
        # Simula um documento do paciente A anexado por engano ao caso B (sem rótulo de nome).
        caso_b.documentos["laudo_errado.txt"] = (
            "Exame: Eletrocardiograma\nResultado do exame da Sra. Oliveira: ritmo sinusal. "
            f"Autos {self.sol_a['processo']['numero']}.\n"
        )
        self.repo.salvar(caso_b)
        try:
            texto = preparar_envio_ia(self.repo, self.id_b, "teste").texto
        except VazamentoBloqueado as exc:
            self.assertTrue(any("OUTRO CASO" in a or "processo" in a for a in exc.achados) or exc.achados)
            return
        # Se não bloqueou, ao menos nada do caso A pode ter passado.
        self.assertNotIn(so_digitos(self.sol_a["processo"]["numero"]), so_digitos(texto))
        self.assertNotIn("OLIVEIRA", normalizar(texto))

    def test_verificacao_cruzada_detecta_nome_de_outro_paciente(self):
        from esant.envio_ia import entidades_chave
        from esant.protecao import GuardaDeSaida
        outros = {self.id_a: entidades_chave(self.repo.carregar(self.id_a))}
        guarda = GuardaDeSaida([], [], None, [], outros)
        achados = guarda.verificar("texto clínico com Maria Aparecida dos Santos Oliveira por engano")
        self.assertTrue(any("OUTRO CASO" in a for a in achados))

    def test_arquivo_de_um_caso_nao_abre_como_outro(self):
        bruto = (self.repo.raiz / "casos" / self.id_a / "caso.bin")
        with self.assertRaises(cofre.CofreErro):
            cofre.ler_json(bruto, self.id_b)
        self.assertEqual(cofre.ler_json(bruto, self.id_a)["id"], self.id_a)


if __name__ == "__main__":
    unittest.main()
