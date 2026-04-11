"""Tests for search endpoints."""

import pytest


@pytest.mark.asyncio
async def test_search_keyword(client):
    # Create a note to search for
    await client.post(
        "/api/v1/notes",
        json={
            "title": "Python Programming",
            "content": "Python is great for AI and machine learning",
        },
    )

    resp = await client.get(
        "/api/v1/search",
        params={
            "q": "Python",
            "mode": "keyword",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["mode"] == "keyword"
    assert data["total"] >= 1
    assert any("Python" in r["note"]["title"] for r in data["results"])


@pytest.mark.asyncio
async def test_search_no_results(client):
    resp = await client.get(
        "/api/v1/search",
        params={
            "q": "xyznonexistent12345",
            "mode": "keyword",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 0
    assert len(data["results"]) == 0


@pytest.mark.asyncio
async def test_search_empty_query(client):
    resp = await client.get("/api/v1/search", params={"q": ""})
    # Should either 422 (validation) or return empty
    assert resp.status_code in (200, 422)
