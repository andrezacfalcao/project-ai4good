"""Teste integrado da API. O modelo externo e substituido; matematica e banco sao reais."""
import io
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient
from PIL import Image

from backend.app import create_app
from backend.pistas import pista_permitida


class ModeloTeste:
    def __init__(self):
        self.pista = "O que aconteceu com o sinal do termo que mudou de lado?"
        self.chamadas = 0

    async def status(self):
        return {"online": True, "models": ["qwen2.5:1.5b", "qwen2.5vl:3b"], "vision_ready": True, "hint_ready": True}

    async def transcribe(self, image):
        return ["2x + 4 = 10", "2x = 10 + 4", "x = 7"]

    async def hint(self, session, level, question):
        self.chamadas += 1
        return self.pista


class FluxoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.modelo = ModeloTeste()
        self.client = TestClient(create_app(Path(self.tmp.name) / "test.db", self.modelo))

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def criar(self, **extra):
        response = self.client.post("/api/sessions", json={"lines": ["2x+4=10", "2x=14", "x=7"], **extra})
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_localiza_passagem_e_nao_envia_gabarito(self):
        data = self.criar()
        self.assertEqual(data["analysis"]["line"], 2)
        self.assertEqual(data["analysis"]["status"], "break")
        self.assertNotIn("solution", data)
        self.assertNotIn("root", data["analysis"])

    def test_pista_real_no_contrato_e_historico(self):
        session = self.criar()
        response = self.client.post(f"/api/sessions/{session['id']}/hints", json={})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["hints"][-1]["source"], "ai")
        self.assertEqual(self.modelo.chamadas, 1)

    def test_bloqueia_resposta_modelo_e_declara_apoio(self):
        self.modelo.pista = "A resposta é x = 3."
        session = self.criar()
        data = self.client.post(f"/api/sessions/{session['id']}/hints", json={}).json()
        self.assertEqual(data["hints"][-1]["source"], "support")
        self.assertNotIn("x = 3", data["hints"][-1]["text"])

    def test_tentativa_corrigida_conclui(self):
        session = self.criar()
        response = self.client.post(f"/api/sessions/{session['id']}/attempts", json={"lines": ["2x+4=10", "2x=6", "x=3"]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["analysis"]["status"], "solved")
        self.assertEqual(len(response.json()["attempts"]), 2)

    def test_trocar_equacao_original_nao_conta_como_resolvido(self):
        session = self.criar()
        data = self.client.post(f"/api/sessions/{session['id']}/attempts", json={"lines": ["x=7", "x=7"]}).json()
        self.assertEqual(data["analysis"]["status"], "original_changed")

    def test_nao_contribui_sem_consentimento(self):
        self.criar()
        self.assertEqual(self.client.get("/api/atlas").json()["total"], 0)
        self.criar(consent=True)
        data = self.client.get("/api/atlas").json()
        self.assertEqual(data["total"], 1)
        self.assertNotIn("lines", data)
        self.assertNotIn("sessions", data)

    def test_limita_tres_pistas_por_tentativa(self):
        session = self.criar()
        for _ in range(3):
            self.assertEqual(self.client.post(f"/api/sessions/{session['id']}/hints", json={}).status_code, 200)
        self.assertEqual(self.client.post(f"/api/sessions/{session['id']}/hints", json={}).status_code, 409)
        self.assertEqual(self.modelo.chamadas, 3)

    def test_nao_da_pista_matematica_para_leitura_invalida(self):
        session = self.criar(lines=["2x+4=10", "???"])
        self.assertEqual(session["analysis"]["status"], "needs_review")
        self.assertEqual(self.client.post(f"/api/sessions/{session['id']}/hints", json={}).status_code, 409)
        self.assertEqual(self.modelo.chamadas, 0)

    def test_upload_nao_e_imagem_rejeitado(self):
        response = self.client.post("/api/transcribe", files={"file": ("foto.png", b"texto", "image/png")})
        self.assertEqual(response.status_code, 422)

    def test_transcricao_preserva_o_erro_do_aluno(self):
        buf = io.BytesIO()
        Image.new("RGB", (100, 100), "white").save(buf, "PNG")
        response = self.client.post("/api/transcribe", files={"file": ("foto.png", buf.getvalue(), "image/png")})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["lines"][1], "2x = 10 + 4")

    def test_equacao_inicial_invalida_tem_status_de_revisao(self):
        data = self.criar(lines=["???", "x=7"])
        self.assertEqual(data["analysis"]["status"], "needs_review")

    def test_persistencia_e_exclusao(self):
        session = self.criar()
        self.assertEqual(self.client.get(f"/api/sessions/{session['id']}").json()["id"], session["id"])
        self.assertEqual(self.client.delete(f"/api/sessions/{session['id']}").status_code, 204)
        self.assertEqual(self.client.get(f"/api/sessions/{session['id']}").status_code, 404)

    def test_exemplo_real_preserva_entradas_do_experimento_sem_gabarito(self):
        data = self.client.get("/api/example").json()
        self.assertEqual(data["source"], "scratchmath")
        self.assertEqual(data["question_id"], "a0916973ce57681ca8bddd2cae12d15d")
        root = Path(__file__).resolve().parents[1]
        rows = (root.parent / data["experiment"]).read_text().splitlines()
        recorded = next(json.loads(r) for r in rows if json.loads(r)["question_id"] == data["question_id"])
        self.assertEqual(data["lines"], recorded["seq_ancorada"])
        self.assertEqual(data["ocr_lines"], recorded["linhas_ocr"])
        for field in ("answer", "solution", "error_explanation", "gt_codigo", "error_category"):
            self.assertNotIn(field, data)
        image = self.client.get("/api/example/image")
        self.assertEqual(image.status_code, 200)
        self.assertEqual(hashlib.sha256(image.content).hexdigest(), data["image_sha256"])

    def test_fluxo_scratchmath_localiza_transicao_e_aceita_revisao(self):
        sample = self.client.get("/api/example").json()
        data = self.criar(lines=sample["lines"], source="scratchmath")
        self.assertEqual(data["analysis"]["status"], "break")
        self.assertEqual(data["analysis"]["line"], 4)
        revised = sample["lines"][:-1] + ["x = 1/2"]
        result = self.client.post(f"/api/sessions/{data['id']}/attempts", json={"lines": revised}).json()
        self.assertEqual(result["analysis"]["status"], "solved")

    def test_denominador_com_incognita_nao_perde_restricao_de_dominio(self):
        data = self.criar(lines=["x/x+x=1", "x=0"])
        self.assertEqual(data["analysis"]["status"], "needs_review")

    def test_primeira_linha_sem_solucao_unica_pode_ser_corrigida(self):
        data = self.criar(lines=["x=x", "2x=6"])
        revised = self.client.post(f"/api/sessions/{data['id']}/attempts", json={"lines": ["2x+4=10", "2x=6", "x=3"]}).json()
        self.assertEqual(revised["analysis"]["status"], "solved")

    def test_bloqueia_resposta_um_por_extenso(self):
        for text in ["Você percebe que a incógnita vale um?", "Você percebe que a incógnita vale menos um?", "A incógnita pode ser uma unidade?"]:
            self.assertFalse(pista_permitida(text), text)
        self.assertTrue(pista_permitida("Como você pode conferir uma operação fazendo o caminho de volta?"))


if __name__ == "__main__": unittest.main()
