"""(e) Vermelho no semáforo desabilita "Levar ao e-NatJus" (na tela e no servidor)."""

from __future__ import annotations

import http.client
import json
import re
import unittest
import urllib.parse

from esant.analise import VERMELHO, analisar
from esant.web import App, iniciar

from .util import EXEMPLOS, TesteComRepositorio


class TestSemaforoBloqueia(TesteComRepositorio):
    def setUp(self):
        super().setUp()
        self.app = App(self.repo, demo=True)
        self.servidor = iniciar(self.app, porta=0, em_thread=True)

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()
        super().tearDown()

    def req(self, metodo, caminho, dados=None, host=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.app.porta, timeout=10)
        corpo = urllib.parse.urlencode(dados) if dados is not None else None
        cab = {"Host": host or f"127.0.0.1:{self.app.porta}"}
        if corpo is not None:
            cab["Content-Type"] = "application/x-www-form-urlencoded"
        conn.request(metodo, caminho, body=corpo, headers=cab)
        r = conn.getresponse()
        return r.status, r.read().decode("utf-8")

    def botao_levar(self, pagina):
        return re.search(r'<button[^>]*id="levar"[^>]*>', pagina).group(0)

    def test_dose_divergente_desabilita_botao_e_servidor_recusa(self):
        caso_id = self.importar_exemplo("04_varias_tecnologias")
        a = analisar(self.repo, caso_id)
        self.assertTrue(any(c.status == VERMELHO for c in a.campos()))
        self.assertFalse(a.pode_levar)
        status, pagina = self.req("GET", f"/caso/{caso_id}")
        self.assertEqual(status, 200)
        self.assertIn("disabled", self.botao_levar(pagina))
        status, pagina = self.req("POST", f"/caso/{caso_id}/levar", {"token": self.app.token})
        self.assertEqual(status, 409)
        self.assertIn("bloqueado", pagina)

    def test_conflito_de_interesse_bloqueia_ate_avaliacao(self):
        (self.repo.raiz / "clientes_medjust.json").write_text(
            (EXEMPLOS / "clientes_demo.json").read_text(encoding="utf-8"), encoding="utf-8")
        caso_id = self.importar_exemplo("06_conflito")
        self.assertFalse(analisar(self.repo, caso_id).pode_levar)
        status, _ = self.req("POST", f"/caso/{caso_id}/levar", {"token": self.app.token})
        self.assertEqual(status, 409)
        status, _ = self.req("POST", f"/caso/{caso_id}/conflito", {"token": self.app.token, "justificativa": "Teste: avaliado."})
        self.assertEqual(status, 303)
        self.assertTrue(analisar(self.repo, caso_id).pode_levar)

    def test_sem_vermelho_botao_habilitado_mas_nada_e_enviado(self):
        caso_id = self.importar_exemplo("01_medicamento")
        status, pagina = self.req("GET", f"/caso/{caso_id}")
        self.assertNotIn("disabled", self.botao_levar(pagina))
        status, pagina = self.req("POST", f"/caso/{caso_id}/levar", {"token": self.app.token})
        self.assertEqual(status, 200)
        self.assertIn("Fase 2", pagina)
        self.assertIn("Nada foi enviado", pagina)

    def test_post_sem_token_e_host_estranho_sao_recusados(self):
        caso_id = self.importar_exemplo("01_medicamento")
        status, _ = self.req("POST", f"/caso/{caso_id}/levar", {"token": "errado"})
        self.assertEqual(status, 403)
        status, _ = self.req("GET", "/", host="site-malicioso.exemplo:80")
        self.assertEqual(status, 403)

    def test_correcao_pela_tela_remove_vermelho(self):
        caso_id = self.importar_exemplo("04_varias_tecnologias")
        status, _ = self.req("POST", f"/caso/{caso_id}/corrigir",
                             {"token": self.app.token, "chave": "tec0.posologia", "valor": "18 UI uma vez ao dia, à noite",
                              "nota": "receita mais recente"})
        self.assertEqual(status, 303)
        self.assertTrue(analisar(self.repo, caso_id).pode_levar)
        eventos = [r["evento"] for r in self.repo.auditoria(caso_id)]
        self.assertIn("correção do médico", eventos)

    def test_telas_abrem(self):
        for nome in ["01_medicamento", "05_lacunas"]:
            caso_id = self.importar_exemplo(nome)
            for caminho in ["/", f"/caso/{caso_id}", f"/caso/{caso_id}/ia", f"/caso/{caso_id}/auditoria"]:
                status, pagina = self.req("GET", caminho)
                self.assertEqual(status, 200, caminho)
                self.assertIn("Emissão sempre realizada pelo médico", pagina)


if __name__ == "__main__":
    unittest.main()
