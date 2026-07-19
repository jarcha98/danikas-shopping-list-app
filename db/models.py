from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, Integer, String, DateTime, ForeignKey, Numeric, Text, LargeBinary
from sqlalchemy.orm import relationship

from db.session import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    password_changed_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    session_version = Column(Integer, nullable=False, default=0)

    role = Column(String, nullable=False, default="user")
    email = Column(String, nullable=True, unique=True, index=True)
    email_verified = Column(Boolean, nullable=False, default=False)
    email_verification_token = Column(String, nullable=True)
    email_verification_expires_at = Column(DateTime(timezone=True), nullable=True)
    password_reset_token = Column(String, nullable=True)
    password_reset_expires_at = Column(DateTime(timezone=True), nullable=True)
    email_alerts_enabled = Column(Boolean, nullable=False, default=False)
    last_deal_summary_sent_at = Column(DateTime(timezone=True), nullable=True)
    
    notes = relationship("Note", back_populates="owner", cascade="all, delete-orphan")
    list_items = relationship(
        "ShoppingListItem",
        back_populates="owner",
        cascade="all, delete-orphan",
    )
    passkeys = relationship(
        "UserPasskey",
        back_populates="user",
        cascade="all, delete-orphan",
    )


class UserPasskey(Base):
    __tablename__ = "user_passkeys"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    credential_id = Column(LargeBinary, unique=True, nullable=False)
    public_key = Column(LargeBinary, nullable=False)
    sign_count = Column(Integer, nullable=False, default=0)
    nickname = Column(String, nullable=False, default="")
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    user = relationship("User", back_populates="passkeys")


class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    content = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    owner = relationship("User", back_populates="notes")


class ShoppingListItem(Base):
    __tablename__ = "shopping_list_items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    notes = Column(Text, nullable=False, default="")
    target_price = Column(Numeric(10, 2), nullable=True)
    retail_price = Column(Numeric(10, 2), nullable=True)
    image_url = Column(String, nullable=False, default="")
    category = Column(String(40), nullable=False, default="")
    checked = Column(Boolean, nullable=False, default=False)
    target_alert_sent_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    owner = relationship("User", back_populates="list_items")
    sources = relationship(
        "ItemSource",
        back_populates="list_item",
        cascade="all, delete-orphan",
        order_by="ItemSource.id",
    )


class ItemSource(Base):
    __tablename__ = "item_sources"

    id = Column(Integer, primary_key=True, index=True)
    list_item_id = Column(Integer, ForeignKey("shopping_list_items.id"), nullable=False)
    retailer = Column(String, nullable=False)
    url = Column(String, nullable=False, default="")
    price_seen = Column(Numeric(10, 2), nullable=True)
    last_price = Column(Numeric(10, 2), nullable=True)
    last_checked = Column(DateTime, nullable=True)
    created_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    list_item = relationship("ShoppingListItem", back_populates="sources")
