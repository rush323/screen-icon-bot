"""Auth unit tests."""

import os

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from server.auth import verify_token, get_api_token


@pytest.mark.asyncio
async def test_verify_token_valid():
    token = get_api_token()
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
    result = await verify_token(creds)
    assert result == token


@pytest.mark.asyncio
async def test_verify_token_invalid():
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="wrong")
    with pytest.raises(HTTPException) as exc:
        await verify_token(creds)
    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_verify_token_missing():
    with pytest.raises(HTTPException):
        await verify_token(None)
