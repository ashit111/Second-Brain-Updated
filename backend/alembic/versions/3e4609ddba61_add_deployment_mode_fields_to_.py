"""Add deployment mode fields to Organization

Revision ID: 3e4609ddba61
Revises: edd810a92571
Create Date: 2025-11-15 12:13:45.087553

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '3e4609ddba61'
down_revision = 'edd810a92571'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add new deployment mode columns to organizations table
    # Use server_default for existing rows
    op.add_column('organizations', sa.Column('deployment_mode', sa.String(length=50), server_default='online', nullable=False))
    op.add_column('organizations', sa.Column('rag_provider', sa.String(length=50), server_default='gemini', nullable=False))
    op.add_column('organizations', sa.Column('vector_store_type', sa.String(length=50), server_default='pinecone', nullable=False))
    op.add_column('organizations', sa.Column('llm_provider', sa.String(length=50), server_default='claude', nullable=False))


def downgrade() -> None:
    # Remove deployment mode columns
    op.drop_column('organizations', 'llm_provider')
    op.drop_column('organizations', 'vector_store_type')
    op.drop_column('organizations', 'rag_provider')
    op.drop_column('organizations', 'deployment_mode')
