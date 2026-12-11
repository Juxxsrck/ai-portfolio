from fastapi.testclient import TestClient

import triage.app as app_module
from common.llm import LLMError
from triage.schema import Triage

FAKE = Triage(
    category="billing", urgency="critical", sentiment="negative", language="es",
    summary="Cobro doble", needs_human=True, suggested_reply="Lo revisamos.",
)
client = TestClient(app_module.app)


def test_triage_one(monkeypatch):
    monkeypatch.setattr(app_module, "triage", lambda t: FAKE)
    r = client.post("/api/triage", json={"text": "Me cobraron dos veces"})
    assert r.status_code == 200
    assert r.json()["urgency"] == "critical"


def test_triage_llm_error_is_502(monkeypatch):
    def boom(t):
        raise LLMError("down")
    monkeypatch.setattr(app_module, "triage", boom)
    assert client.post("/api/triage", json={"text": "hola hola"}).status_code == 502


def test_validation_rejects_empty():
    assert client.post("/api/triage", json={"text": ""}).status_code == 422


def test_batch_csv(monkeypatch):
    monkeypatch.setattr(app_module, "triage", lambda t: FAKE)
    csv_bytes = "id,text\n1,Me cobraron dos veces\n2,Hola\n".encode()
    r = client.post("/api/triage/batch", files={"file": ("t.csv", csv_bytes, "text/csv")})
    assert r.status_code == 200
    lines = r.text.strip().splitlines()
    assert len(lines) == 3 and "urgency" in lines[0] and "critical" in lines[1]


def test_batch_requires_text_column():
    r = client.post("/api/triage/batch", files={"file": ("t.csv", b"id,body\n1,x\n", "text/csv")})
    assert r.status_code == 400
