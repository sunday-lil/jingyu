"""日记 / 漂流瓶相关 Pydantic。

v2.3：日记改明文。
v2.6.4：is_public=False 统一进入「时光胶囊」，入口在日记海岸内。
"""

from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


class DiaryCreateIn(BaseModel):
    """创建日记。v2.3 起明文；v2.6.0 用 is_public 区分漂流瓶 / 时光胶囊。"""
    content: str = Field(..., min_length=1, max_length=5000, description="日记明文内容（1-5000 字）")
    mood_type: Optional[str] = Field(None, max_length=20)
    is_public: bool = Field(False, description="True=放入漂流瓶（公开）；False=埋进时光胶囊（仅自己可见）")
    operation_id: Optional[str] = Field(None, max_length=80, description="客户端幂等操作号")
    draft_id: Optional[int] = Field(None, ge=1, description="从服务端草稿提交时附带，成功后删除该草稿")
    kind: Optional[Literal["note", "bottle", "capsule"]] = Field(
        None, description="B05：note=普通私密（日记本），bottle=公开漂流瓶，capsule=时光胶囊（封存至 unlock_at）"
    )
    title: Optional[str] = Field(None, max_length=100, description="可选标题；时光胶囊未开启时也可展示")
    unlock_at: Optional[datetime] = Field(None, description="时光胶囊解封时间（ISO8601）；按 UTC 存库")

    @model_validator(mode="before")
    @classmethod
    def strip_content_before_length_check(cls, data):
        if isinstance(data, dict) and isinstance(data.get("content"), str):
            data = {**data, "content": data["content"].strip()}
        return data

    @field_validator("content")
    @classmethod
    def content_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("写点什么再保存吧")
        return value


class DiaryUpdateIn(BaseModel):
    revision: int = Field(..., ge=1)
    content: Optional[str] = Field(None, min_length=1, max_length=5000)
    title: Optional[str] = Field(None, max_length=100)
    is_public: Optional[bool] = None

    @model_validator(mode="before")
    @classmethod
    def strip_content_before_length_check(cls, data):
        if isinstance(data, dict) and isinstance(data.get("content"), str):
            data = {**data, "content": data["content"].strip()}
        return data


class DiaryOpenIn(BaseModel):
    operation_id: Optional[str] = Field(None, max_length=80)


class DiaryExtractIn(BaseModel):
    revision: int = Field(..., ge=1)


class DiaryOut(BaseModel):
    """日记详情（明文，仅本人查看自己的 / 拾取公开漂流瓶时返回）。"""
    id: int
    user_id: int
    content: str
    mood_type: Optional[str] = None
    is_public: bool
    created_at: str
    encouragement_count: int = 0


class DiaryDraftIn(BaseModel):
    content: str = Field(..., min_length=1, max_length=5000)
    mode: Literal["private", "capsule", "bottle", "future"] = "private"


class DiaryDraftUpdateIn(DiaryDraftIn):
    revision: int = Field(..., ge=1, description="客户端持有的草稿版本，旧版本返回 409")


class DiaryPublicOut(BaseModel):
    """陌生人视角的漂流瓶：完整明文（v2.3 起漂流瓶公开可见）。"""
    id: int
    mood_type: Optional[str] = None
    content: str
    created_at: str
    encouragement_count: int = 0


class EncouragementIn(BaseModel):
    content: str = Field(..., min_length=1, max_length=200)

    @model_validator(mode="before")
    @classmethod
    def strip_content_before_length_check(cls, data):
        if isinstance(data, dict) and isinstance(data.get("content"), str):
            data = {**data, "content": data["content"].strip()}
        return data

    @field_validator("content")
    @classmethod
    def content_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("写一句鼓励再送出吧")
        return value


class EncouragementOut(BaseModel):
    id: int
    content: str
    created_at: str
    diary_id: int
