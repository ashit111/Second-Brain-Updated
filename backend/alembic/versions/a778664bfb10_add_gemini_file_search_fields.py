"""add_gemini_file_search_fields

Revision ID: a778664bfb10
Revises: 1486bdce566d
Create Date: 2025-11-12 20:43:46.283043

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a778664bfb10'
down_revision = '1486bdce566d'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add Gemini File Search fields to organizations table
    op.add_column('organizations', sa.Column('gemini_store_id', sa.String(length=500), nullable=True))

    # Add Gemini File Search fields to sops table
    op.add_column('sops', sa.Column('gemini_store_id', sa.String(length=500), nullable=True))
    op.add_column('sops', sa.Column('gemini_file_ids', sa.JSON(), nullable=True))


def downgrade() -> None:
    # Remove Gemini File Search fields from sops table
    op.drop_column('sops', 'gemini_file_ids')
    op.drop_column('sops', 'gemini_store_id')

    # Remove Gemini File Search fields from organizations table
    op.drop_column('organizations', 'gemini_store_id')
