from unittest.mock import patch


async def test_optional_project_links(client, admin_headers):
    url = "/api/admin/projects"
    response = await client.post(url, headers=admin_headers, json={
        "title": "Private", "description": "No source link", "demo": "https://example.org"
    })
    assert response.status_code == 201
    project = response.json()
    assert project["github"] == ""
    response = await client.put(f"{url}/{project['id']}", headers=admin_headers,
                                json={"demo": None, "github": None})
    assert response.status_code == 200
    public = (await client.get("/api/projects")).json()[0]
    assert public["demo"] is None and public["github"] == ""


async def test_contact_requires_mail_acceptance(client, monkeypatch):
    payload = {"name": "Test", "email": "test@example.org", "message": "Test message"}
    monkeypatch.delenv("SMTP_HOST", raising=False)
    with patch("app.routers.contact.smtplib.SMTP") as smtp:
        assert (await client.post("/api/contact", json=payload)).status_code == 503
        smtp.assert_not_called()
        for key in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS"):
            monkeypatch.setenv(key, "example")
        send = smtp.return_value.__enter__.return_value.send_message
        send.side_effect = OSError()
        assert (await client.post("/api/contact", json=payload)).status_code == 500
        send.side_effect = None
        assert (await client.post("/api/contact", json=payload)).status_code == 200
        assert send.call_count == 2


def test_nginx_cv_fallback_matches_api_fallback():
    """Nginx serves the same CV if the API itself is unavailable."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    if not (root / "public").is_dir() and not (root / "package.json").is_file():
        import pytest
        pytest.skip("Frontend no disponible en la imagen aislada del backend")
    public = root / "public" / "assets" / "files"
    canonical = root / "backend" / "cv"
    for lang, suffix in (("es", "ES"), ("en", "EN")):
        assert (public / f"CVJR{suffix}.pdf").read_bytes() == (
            canonical / "fallback" / f"{lang}.pdf"
        ).read_bytes()
        assert (public / f"CV{suffix}-Jonathan Rojas Troncoso.md").read_bytes() == (
            canonical / f"{lang}.md"
        ).read_bytes()


async def test_public_content_is_not_cached_and_updates_without_rebuild(client, admin_headers):
    for endpoint, payload in (
        ("projects", {"title": "Demo", "description": "Original"}),
        ("work-history", {"title": "Soporte", "company": "Demo", "period": "2026", "description": "Original"}),
        ("teaching", {"title": "Docencia", "company": "Demo", "period": "2026", "description": "Original"}),
    ):
        for lang in ("es", "en"):
            url = "/api/" + endpoint
            admin = "/api/admin/" + endpoint
            created = await client.post(admin, headers=admin_headers, json={**payload, "lang": lang})
            assert created.status_code == 201
            item_id = created.json()["id"]
            original = await client.get(url, params={"lang": lang})
            assert original.headers["cache-control"] == "no-store"
            assert [row["description"] for row in original.json()] == ["Original"]
            updated = await client.put(f"{admin}/{item_id}", headers=admin_headers, json={"description": "Updated"})
            assert updated.status_code == 200
            fresh = await client.get(url, params={"lang": lang})
            assert fresh.headers["cache-control"] == "no-store"
            assert [row["description"] for row in fresh.json()] == ["Updated"]
            disabled = await client.put(f"{admin}/{item_id}", headers=admin_headers, json={"active": False})
            assert disabled.status_code == 200
            assert (await client.get(url, params={"lang": lang})).json() == []
