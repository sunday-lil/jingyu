"""Diary（漂流瓶日记）模型。"""

from __future__ import annotations

from datetime import datetime
from sqlalchemy import Integer, String, Text, DateTime, Boolean, ForeignKey, func, Index, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Diary(Base):
    """漂流瓶日记表。

    v2.3 调整：
    - ``content``：明文日记内容（v2.3 起替代 content_encrypted，移除密码保护）。
    - ``content_encrypted``：遗留字段（v2.3 前的 Fernet 密文），保留只为兼容老库，新数据不再写入。
    - ``mood_type``：关联心情枚举字符串（也可为空）。
    - ``is_public``：是否放入漂流瓶（公开可见，允许所有人查看和评论）。
    - ``is_public=False``：埋进「时光胶囊」，仅自己可见。
    """

    __tablename__ = "diaries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    content_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    mood_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False, default="note")
    title: Mapped[str | None] = mapped_column(String(100), nullable=True)
    unlock_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    opened_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    operation_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    # 遗留列：v2.6.0 前用于「同步树洞」，现在不再读取；保留映射只为兼容老库 NOT NULL
    send_to_ai_hole: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp(), nullable=False, index=True
    )
    # B04：回收站；非空时内容只对本人回收站可见，公开池与所有统计立即排除。
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)

    # 关系
    user: Mapped["User"] = relationship("User", back_populates="diaries")  # type: ignore[name-defined]
    encouragements: Mapped[list["Encouragement"]] = relationship(  # type: ignore[name-defined]
        "Encouragement", back_populates="diary", cascade="all, delete-orphan", lazy="select"
    )

    __table_args__ = (
        Index("ix_diaries_public_created", "is_public", "created_at"),
        Index("uq_diary_user_op", "user_id", "operation_id", unique=True, sqlite_where=text("operation_id IS NOT NULL")),
    )

    def __repr__(self) -> str:
        return f"<Diary id={self.id} user_id={self.user_id} created_at={self.created_at}>"


class DiaryPick(Base):
    """用户已经拾取过的公开漂流瓶（按用户+瓶子去重）。"""

    __tablename__ = "diary_picks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    diary_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("diaries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("user_id", "diary_id", name="uq_diary_pick_user_diary"),
    )


class DiaryDraft(Base):
    """B03 服务端草稿：按用户保存，不产生写日记奖励或成就进度。"""

    __tablename__ = "diary_drafts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    mode: Mapped[str] = mapped_column(String(20), nullable=False, default="private")
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp())
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp())

    __table_args__ = (
        Index("ix_diary_drafts_user_updated", "user_id", "updated_at"),
    )
