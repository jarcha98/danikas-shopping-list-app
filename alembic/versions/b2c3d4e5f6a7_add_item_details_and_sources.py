"""add item notes, target_price, and item_sources

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-07-06 10:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b2c3d4e5f6a7"
down_revision: Union[str, Sequence[str], None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "shopping_list_items",
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
    )
    op.add_column(
        "shopping_list_items",
        sa.Column("target_price", sa.Numeric(10, 2), nullable=True),
    )

    op.create_table(
        "item_sources",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("list_item_id", sa.Integer(), nullable=False),
        sa.Column("retailer", sa.String(), nullable=False),
        sa.Column("url", sa.String(), nullable=False, server_default=""),
        sa.Column("price_seen", sa.Numeric(10, 2), nullable=True),
        sa.Column("last_price", sa.Numeric(10, 2), nullable=True),
        sa.Column("last_checked", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["list_item_id"], ["shopping_list_items.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_item_sources_id"), "item_sources", ["id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_item_sources_id"), table_name="item_sources")
    op.drop_table("item_sources")
    op.drop_column("shopping_list_items", "target_price")
    op.drop_column("shopping_list_items", "notes")
