import pytest


async def _setup(client, email: str):
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": "Assistant Tester"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    camps = await client.get("/api/v1/campaigns/", headers=headers)
    assert camps.status_code == 200
    return headers, camps.json()[0]["id"]


@pytest.mark.asyncio
async def test_assistant_conversation_streaming_and_tool_confirmation(client) -> None:
    headers, cid = await _setup(client, "assist@example.com")

    # Non-streaming chat with budget change intent
    chat_res = await client.post(
        "/api/v1/assistant/chat",
        json={
            "campaign_id": cid,
            "message": "Reduce my campaign budget to 5000.",
            "stream": False,
        },
        headers=headers,
    )
    assert chat_res.status_code == 200
    body = chat_res.json()
    conv_id = body["conversation_id"]
    assert body["reply"]
    assert body["proposed_action"]["tool_name"] == "recalculate_budget"
    assert body["proposed_action"]["requires_confirmation"] is True
    assert body["proposed_action"]["arguments"]["new_budget"] == 5000.0

    # Confirming applies the budget change
    confirm_res = await client.post(
        f"/api/v1/assistant/conversations/{conv_id}/confirm",
        json={
            "tool_name": "recalculate_budget",
            "arguments": {"new_budget": 5000.0},
        },
        headers=headers,
    )
    assert confirm_res.status_code == 200
    assert confirm_res.json()["status"] == "applied"
    assert confirm_res.json()["result"]["budget"] == 5000.0

    # Streaming chat
    stream_res = await client.post(
        "/api/v1/assistant/chat",
        json={
            "conversation_id": conv_id,
            "campaign_id": cid,
            "message": "Translate this campaign into Telugu.",
            "stream": True,
        },
        headers=headers,
    )
    assert stream_res.status_code == 200
    assert "text/event-stream" in stream_res.headers["content-type"]
    assert "translate_campaign" in stream_res.text

    # Conversation history & ownership check
    other_headers, _ = await _setup(client, "other@example.com")
    forbidden = await client.get(f"/api/v1/assistant/conversations/{conv_id}/messages", headers=other_headers)
    assert forbidden.status_code == 404

