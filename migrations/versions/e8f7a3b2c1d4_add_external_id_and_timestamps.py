"""Add external_id and timestamps to ToDo model

Revision ID: e8f7a3b2c1d4
Revises: 0d7b3964f5b4
Create Date: 2026-04-22 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'e8f7a3b2c1d4'
down_revision: Union[str, Sequence[str], None] = '0d7b3964f5b4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute('DROP TABLE IF EXISTS todo')
    
    op.create_table(
        'todo',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('external_id', sa.String(), nullable=True),
        sa.Column('title', sa.String(), nullable=False),
        sa.Column('description', sa.String(), nullable=True),
        sa.Column('completed', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('(CURRENT_TIMESTAMP)')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('(CURRENT_TIMESTAMP)')),
        sa.PrimaryKeyConstraint('id', name=op.f('todo_pkey')),
        sa.UniqueConstraint('external_id', name=op.f('todo_external_id_key'))
    )
    op.create_index(op.f('ix_todo_external_id'), 'todo', ['external_id'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_todo_external_id'), table_name='todo')
    op.drop_table('todo')
