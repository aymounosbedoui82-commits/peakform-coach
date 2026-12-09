import pytest

from channels.web import create_app
from config import Settings
from conftest import FITNESS


@pytest.fixture
def client(db, tmp_path):
    settings = Settings(manychat_secret="s3cret", api_key="k3y", output_dir=tmp_path,
                        public_base_url="https://bot.example.com")
    return create_app(settings, db).test_client()


def send(client, text, sid="42"):
    return client.post("/manychat/webhook", json={"subscriber_id": sid, "text": text},
                       headers={"X-PeakForm-Secret": "s3cret"})


def test_webhook_requires_secret(client):
    assert client.post("/manychat/webhook", json={"subscriber_id": "1"}).status_code == 401


def test_full_instagram_conversation(client):
    res = send(client, "start").get_json()
    content = res["content"]
    assert content["type"] == "instagram"
    assert [q["caption"] for q in content["quick_replies"]] == ["Football", "Futsal", "Padel",
                                                                 "Fitness"]
    order = ["discipline", "sexe", "taille", "poids", "age", "style", "niveau", "objectif_cycle",
             "recuperation", "ressenti", "blessure", "jours_dispo", "lieu", "activite",
             "objectif_nutrition", "repas", "vegetarien"]
    for step in order:
        res = send(client, FITNESS[step]).get_json()
    messages = res["content"]["messages"]
    assert messages[0]["type"] == "image"
    assert messages[0]["url"].startswith("https://bot.example.com/files/")
    texts = " ".join(m.get("text", "") for m in messages)
    assert "kcal" in texts and ".pdf" in texts
    assert all(len(m.get("text", "")) <= 1000 for m in messages)


def test_wrong_answer_repeats_question(client):
    send(client, "start", sid="7")
    res = send(client, "basket", sid="7").get_json()
    assert res["content"]["messages"][0]["text"].startswith("⚠️")


def test_api_key_and_validation(client):
    assert client.post("/api/programme", json={}).status_code == 401
    res = client.post("/api/programme", json={"responses": {"discipline": "padel"}},
                      headers={"X-API-Key": "k3y"})
    assert res.status_code == 422 and "sexe" in res.get_json()["missing"]


def test_health(client):
    assert client.get("/health").get_json()["status"] == "ok"
