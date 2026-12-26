import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from pymongo import ASCENDING, DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_user, parse_object_id, rate_limit
from app.core.database import get_db
from app.core.errors import AppError
from app.providers.factory import get_text_provider
from app.services.assistant_service import (
    build_campaign_context,
    detect_tool_intent,
    execute_confirmed_tool,
    stream_assistant_reply,
)

router = APIRouter(prefix="/assistant", tags=["assistant"], dependencies=[Depends(rate_limit)])


class AssistantChatRequest(BaseModel):
    conversation_id: Optional[str] = None
    campaign_id: Optional[str] = None
    message: str = Field(..., min_length=1, max_length=4000)
    stream: bool = False


class ConfirmToolRequest(BaseModel):
    tool_name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)


@router.get("/conversations")
async def list_conversations(
    campaign_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> List[dict]:
    query: dict = {"user_id": current_user["_id"]}
    if campaign_id:
        query["campaign_id"] = parse_object_id(campaign_id, "campaign_id")
    docs = (
        await db["assistant_conversations"]
        .find(query)
        .sort("updated_at", DESCENDING)
        .limit(30)
        .to_list(length=30)
    )
    return [
        {
            "id": str(d["_id"]),
            "campaign_id": str(d["campaign_id"]) if d.get("campaign_id") else None,
            "title": d.get("title", "Marketing Assistant"),
            "updated_at": d["updated_at"].isoformat() if d.get("updated_at") else None,
        }
        for d in docs
    ]


@router.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> List[dict]:
    conv_oid = parse_object_id(conversation_id, "conversation_id")
    conv = await db["assistant_conversations"].find_one({"_id": conv_oid, "user_id": current_user["_id"]})
    if not conv:
        raise AppError("NOT_FOUND", "Conversation not found", status_code=404)
    msgs = (
        await db["assistant_messages"]
        .find({"conversation_id": conv_oid})
        .sort("created_at", ASCENDING)
        .limit(200)
        .to_list(length=200)
    )
    return [
        {
            "id": str(m["_id"]),
            "role": m["role"],
            "content": m["content"],
            "proposed_action": m.get("proposed_action"),
            "created_at": m["created_at"].isoformat() if m.get("created_at") else None,
        }
        for m in msgs
    ]


@router.post("/chat")
async def chat_with_assistant(
    payload: AssistantChatRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    campaign = None
    campaign_oid = None
    if payload.campaign_id:
        campaign_oid = parse_object_id(payload.campaign_id, "campaign_id")
        campaign = await db["campaigns"].find_one({"_id": campaign_oid, "user_id": current_user["_id"]})
        if not campaign:
            raise AppError("NOT_FOUND", "Campaign not found", status_code=404)

    if payload.conversation_id:
        conv_oid = parse_object_id(payload.conversation_id, "conversation_id")
        conv = await db["assistant_conversations"].find_one({"_id": conv_oid, "user_id": current_user["_id"]})
        if not conv:
            raise AppError("NOT_FOUND", "Conversation not found", status_code=404)
        if not campaign and conv.get("campaign_id"):
            campaign_oid = conv["campaign_id"]
            campaign = await db["campaigns"].find_one({"_id": campaign_oid, "user_id": current_user["_id"]})
    else:
        conv_res = await db["assistant_conversations"].insert_one(
            {
                "user_id": current_user["_id"],
                "campaign_id": campaign_oid,
                "title": payload.message.strip()[:60],
                "created_at": now,
                "updated_at": now,
            }
        )
        conv_oid = conv_res.inserted_id

    await db["assistant_messages"].insert_one(
        {
            "conversation_id": conv_oid,
            "user_id": current_user["_id"],
            "role": "user",
            "content": payload.message.strip(),
            "created_at": now,
        }
    )

    history = (
        await db["assistant_messages"]
        .find({"conversation_id": conv_oid})
        .sort("created_at", ASCENDING)
        .limit(20)
        .to_list(length=20)
    )
    context_block = await build_campaign_context(
        db,
        user_id=current_user["_id"],
        campaign=campaign,
        query_text=payload.message,
    )
    proposed = detect_tool_intent(payload.message, campaign)
    proposed_dict = proposed.model_dump() if proposed else None
    provider = get_text_provider()

    if payload.stream:
        async def sse_gen():
            chunks: List[str] = []
            async for delta in stream_assistant_reply(
                provider,
                context_block=context_block,
                history=history,
                user_message=payload.message,
            ):
                chunks.append(delta)
                yield f"data: {json.dumps({'delta': delta})}\n\n"

            full_text = "".join(chunks).strip()
            done_at = datetime.now(timezone.utc)
            await db["assistant_messages"].insert_one(
                {
                    "conversation_id": conv_oid,
                    "user_id": current_user["_id"],
                    "role": "assistant",
                    "content": full_text,
                    "proposed_action": proposed_dict,
                    "created_at": done_at,
                }
            )
            await db["assistant_conversations"].update_one({"_id": conv_oid}, {"$set": {"updated_at": done_at}})
            yield f"data: {json.dumps({'done': True, 'conversation_id': str(conv_oid), 'proposed_action': proposed_dict, 'provider': provider.provider_name, 'is_mock': provider.provider_name == 'mock'})}\n\n"

        return StreamingResponse(sse_gen(), media_type="text/event-stream")

    chunks: List[str] = []
    async for delta in stream_assistant_reply(
        provider,
        context_block=context_block,
        history=history,
        user_message=payload.message,
    ):
        chunks.append(delta)
    full_text = "".join(chunks).strip()
    done_at = datetime.now(timezone.utc)
    await db["assistant_messages"].insert_one(
        {
            "conversation_id": conv_oid,
            "user_id": current_user["_id"],
            "role": "assistant",
            "content": full_text,
            "proposed_action": proposed_dict,
            "created_at": done_at,
        }
    )
    await db["assistant_conversations"].update_one({"_id": conv_oid}, {"$set": {"updated_at": done_at}})

    return {
        "conversation_id": str(conv_oid),
        "reply": full_text,
        "proposed_action": proposed_dict,
        "provider": provider.provider_name,
        "is_mock": provider.provider_name == "mock",
    }


@router.post("/conversations/{conversation_id}/confirm")
async def confirm_assistant_tool(
    conversation_id: str,
    payload: ConfirmToolRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> dict:
    conv_oid = parse_object_id(conversation_id, "conversation_id")
    conv = await db["assistant_conversations"].find_one({"_id": conv_oid, "user_id": current_user["_id"]})
    if not conv:
        raise AppError("NOT_FOUND", "Conversation not found", status_code=404)
    if not conv.get("campaign_id"):
        raise AppError("NO_CAMPAIGN", "This conversation is not linked to a campaign.", status_code=400)
    campaign = await db["campaigns"].find_one({"_id": conv["campaign_id"], "user_id": current_user["_id"]})
    if not campaign:
        raise AppError("NOT_FOUND", "Campaign not found", status_code=404)

    provider = get_text_provider()
    return await execute_confirmed_tool(
        db,
        provider,
        user_id=current_user["_id"],
        campaign=campaign,
        tool_name=payload.tool_name,
        arguments=payload.arguments,
    )

