from __future__ import annotations

from datetime import datetime

import re

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

_ACCENT = re.compile(r"^#[0-9a-fA-F]{6}$")


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str


class TokenOut(BaseModel):
    token: str
    user: UserOut


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class SiteIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    start_url: str = Field(min_length=1, max_length=2000)
    max_pages: int = Field(default=25, ge=1, le=100)
    max_depth: int = Field(default=2, ge=0, le=4)


class SitePatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    bot_name: str | None = Field(default=None, min_length=1, max_length=80)
    greeting: str | None = Field(default=None, min_length=1, max_length=400)
    accent: str | None = None
    suggestions: list[str] | None = Field(default=None, max_length=4)
    max_pages: int | None = Field(default=None, ge=1, le=100)
    max_depth: int | None = Field(default=None, ge=0, le=4)

    @field_validator("accent")
    @classmethod
    def _accent_hex(cls, value: str | None) -> str | None:
        if value is None:
            return value
        cleaned = value.strip()
        if not _ACCENT.match(cleaned):
            raise ValueError("Accent should be a hex color like #9a3412.")
        return cleaned.lower()

    @field_validator("suggestions")
    @classmethod
    def _suggestion_lengths(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return value
        cleaned: list[str] = []
        for item in value:
            text = " ".join(str(item).split())
            if not text:
                continue
            if len(text) > 140:
                raise ValueError("Each suggested question should be under 140 characters.")
            cleaned.append(text)
        return cleaned


class SiteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    start_url: str
    host: str
    public_key: str
    bot_name: str
    greeting: str
    accent: str
    suggestions: list[str]
    max_pages: int
    max_depth: int
    status: str
    page_count: int
    last_crawled_at: datetime | None
    last_error: str | None
    created_at: datetime


class PageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    url: str
    title: str
    status_code: int
    word_count: int
    fetched_at: datetime | None


class CrawlOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    pages_seen: int
    pages_changed: int
    note: str | None
    started_at: datetime
    finished_at: datetime | None


class WidgetOut(BaseModel):
    bot_name: str
    greeting: str
    accent: str
    suggestions: list[str]
    site_name: str


class AskIn(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    conversation_id: int | None = None


class SourceOut(BaseModel):
    title: str
    url: str
    excerpt: str


class AskOut(BaseModel):
    conversation_id: int
    answer: str
    sources: list[SourceOut]


class ConversationOut(BaseModel):
    id: int
    started_at: datetime
    preview: str


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    body: str
    sources: list[SourceOut] | None
    created_at: datetime


class ConversationDetail(BaseModel):
    id: int
    started_at: datetime
    messages: list[MessageOut]
