"""Add town/city (postal) to the purchase flow.

pending_sale.postal      — town/city captured at checkout for delivery orders
sold_product.customer_postal — snapshot of the town at sale time (follows the
                               existing customer_* naming pattern)

Revision ID: 0002
Revises: 0001
Create Date: 2026-10-20
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("pending_sale", sa.Column("postal", sa.String(), nullable=True))
    op.add_column("sold_product", sa.Column("customer_postal", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("sold_product", "customer_postal")
    op.drop_column("pending_sale", "postal")
