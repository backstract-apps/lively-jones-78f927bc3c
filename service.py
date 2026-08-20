from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def get_generation_requests(
    request: Request,
    db: Session,
):

    query = db.query(models.GenerationRequests)

    generation_requests_all = query.all()
    generation_requests_all = (
        [new_data.to_dict() for new_data in generation_requests_all]
        if generation_requests_all
        else generation_requests_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"generation_requests_all": generation_requests_all},
    }
    return res


async def get_generated_images(
    request: Request,
    db: Session,
):

    query = db.query(models.GeneratedImages)

    generated_images_all = query.all()
    generated_images_all = (
        [new_data.to_dict() for new_data in generated_images_all]
        if generated_images_all
        else generated_images_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"generated_images_all": generated_images_all},
    }
    return res


async def get_generation_requests_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.GenerationRequests)
    query = query.filter(and_(models.GenerationRequests.id == id))

    generation_requests_one = query.first()

    generation_requests_one = (
        (
            generation_requests_one.to_dict()
            if hasattr(generation_requests_one, "to_dict")
            else vars(generation_requests_one)
        )
        if generation_requests_one
        else generation_requests_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"generation_requests_one": generation_requests_one},
    }
    return res


async def post_generation_requests(
    request: Request,
    db: Session,
    raw_data: schemas.PostGenerationRequests,
):
    user_id: Union[int, float] = raw_data.user_id
    mode: str = raw_data.mode
    prompt: str = raw_data.prompt
    style: str = raw_data.style
    source_image_url: str = raw_data.source_image_url
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "mode": mode,
        "style": style,
        "prompt": prompt,
        "user_id": user_id,
        "created_at_dt": created_at_dt,
        "source_image_url": source_image_url,
    }
    new_generation_requests = models.GenerationRequests(**record_to_be_added)
    db.add(new_generation_requests)
    db.commit()
    db.refresh(new_generation_requests)
    generation_requests_inserted_record = new_generation_requests.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "generation_requests_inserted_record": generation_requests_inserted_record
        },
    }
    return res


async def get_generated_images_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.GeneratedImages)
    query = query.filter(and_(models.GeneratedImages.id == id))

    generated_images_one = query.first()

    generated_images_one = (
        (
            generated_images_one.to_dict()
            if hasattr(generated_images_one, "to_dict")
            else vars(generated_images_one)
        )
        if generated_images_one
        else generated_images_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"generated_images_one": generated_images_one},
    }
    return res


async def post_generated_images(
    request: Request,
    db: Session,
    raw_data: schemas.PostGeneratedImages,
):
    request_id: Union[int, float] = raw_data.request_id
    user_id: Union[int, float] = raw_data.user_id
    slot_index: Union[int, float] = raw_data.slot_index
    image_url: str = raw_data.image_url
    format: str = raw_data.format
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "format": format,
        "user_id": user_id,
        "image_url": image_url,
        "request_id": request_id,
        "slot_index": slot_index,
        "created_at_dt": created_at_dt,
    }
    new_generated_images = models.GeneratedImages(**record_to_be_added)
    db.add(new_generated_images)
    db.commit()
    db.refresh(new_generated_images)
    generated_images_inserted_record = new_generated_images.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"generated_images_inserted_record": generated_images_inserted_record},
    }
    return res


async def put_generation_requests_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutGenerationRequestsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    mode: str = raw_data.mode
    prompt: str = raw_data.prompt
    style: str = raw_data.style
    source_image_url: str = raw_data.source_image_url
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.GenerationRequests)
    query = query.filter(and_(models.GenerationRequests.id == id))
    generation_requests_edited_record = query.first()

    if generation_requests_edited_record:
        for key, value in {
            "id": id,
            "mode": mode,
            "style": style,
            "prompt": prompt,
            "user_id": user_id,
            "created_at_dt": created_at_dt,
            "source_image_url": source_image_url,
        }.items():
            setattr(generation_requests_edited_record, key, value)

        db.commit()

        db.refresh(generation_requests_edited_record)

        generation_requests_edited_record = (
            generation_requests_edited_record.to_dict()
            if hasattr(generation_requests_edited_record, "to_dict")
            else vars(generation_requests_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "generation_requests_edited_record": generation_requests_edited_record
        },
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def delete_generation_requests_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.GenerationRequests)
    query = query.filter(and_(models.GenerationRequests.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        generation_requests_deleted = record_to_delete.to_dict()
    else:
        generation_requests_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"generation_requests_deleted": generation_requests_deleted},
    }
    return res


async def put_generated_images_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutGeneratedImagesId,
):
    id: str = raw_data.id
    request_id: Union[int, float] = raw_data.request_id
    user_id: Union[int, float] = raw_data.user_id
    slot_index: Union[int, float] = raw_data.slot_index
    image_url: str = raw_data.image_url
    format: str = raw_data.format
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.GeneratedImages)
    query = query.filter(and_(models.GeneratedImages.id == id))
    generated_images_edited_record = query.first()

    if generated_images_edited_record:
        for key, value in {
            "id": id,
            "format": format,
            "user_id": user_id,
            "image_url": image_url,
            "request_id": request_id,
            "slot_index": slot_index,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(generated_images_edited_record, key, value)

        db.commit()

        db.refresh(generated_images_edited_record)

        generated_images_edited_record = (
            generated_images_edited_record.to_dict()
            if hasattr(generated_images_edited_record, "to_dict")
            else vars(generated_images_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"generated_images_edited_record": generated_images_edited_record},
    }
    return res


async def delete_generated_images_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.GeneratedImages)
    query = query.filter(and_(models.GeneratedImages.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        generated_images_deleted = record_to_delete.to_dict()
    else:
        generated_images_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"generated_images_deleted": generated_images_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICIzNzg2MDkxNDI0ODgxQG1haWxtZS5pdHNzdmsuZGV2IiwgInVzZXJfaWQiOiAiNjUwZGE2NmU5NGU5NDVhYzhkNzhjZTFmNTRiZTQzZjMiLCAib3JnX2lkIjogIk5BIiwgInN0YXRlIjogInNpZ251cCIsICJyb2xlX25hbWUiOiAiTkEiLCAicm9sZV9pZCI6ICJOQSIsICJwbGFuX2lkIjogIjExNCIsICJhY2NvdW50X3ZlcmlmaWVkIjogIjEiLCAiYWNjb3VudF9zdGF0dXMiOiAiMCIsICJ1c2VyX25hbWUiOiAiSmVzc2ljYU1hcnkgQ2Fzc2luIiwgInNpZ251cF9xdWVzdGlvbiI6IDMsICJ0b2tlbl9saW1pdCI6IG51bGwsICJ0b2tlbl90eXBlIjogImFjY2VzcyIsICJleHAiOiAxNzg3ODEwNDE5LCAiZXhwaXJ5X3RpbWUiOiAxNzg3ODEwNDE5fe-vbVlCw9_rbMF7xpj6lzpA6_YbehSswirYA82x1EbSo_h58PsQvTY-Ph3zBDZVLLEjwR5uI2ept31OzO6KDAw",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_27c6a3c57b04451da2304cc1a7998dad",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """loO9kUB9oy1lS5cytQwLPU9WjWa00v8SmV2eKGOz4pM="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """loO9kUB9oy1lS5cytQwLPU9WjWa00v8SmV2eKGOz4pM="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """loO9kUB9oy1lS5cytQwLPU9WjWa00v8SmV2eKGOz4pM=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res
