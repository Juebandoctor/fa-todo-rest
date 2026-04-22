"""Add Comment and Activity tables for team collaboration

Revision ID: f9a8b7c6d5e4
Revises: e8f7a3b2c1d4
Create Date: 2026-04-22 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite


revision: str = 'f9a8b7c6d5e4'
down_revision: Union[str, Sequence[str], None] = 'e8f7a3b2c1d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute('DROP TABLE IF EXISTS activity')
    op.execute('DROP TABLE IF EXISTS comment')
    
    op.create_table(
        'comment',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('todo_id', sa.Integer(), nullable=False),
        sa.Column('content', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('(CURRENT_TIMESTAMP)')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('(CURRENT_TIMESTAMP)')),
        sa.ForeignKeyConstraint(['todo_id'], ['todo.id'], name=op.f('comment_todo_id_fkey')),
        sa.PrimaryKeyConstraint('id', name=op.f('comment_pkey'))
    )
    op.create_index(op.f('ix_comment_todo_id'), 'comment', ['todo_id'], unique=False)
    
    op.create_table(
        'activity',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('todo_id', sa.Integer(), nullable=False),
        sa.Column('activity_type', sa.String(), nullable=False),
        sa.Column('details', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('(CURRENT_TIMESTAMP)')),
        sa.ForeignKeyConstraint(['todo_id'], ['todo.id'], name=op.f('activity_todo_id_fkey')),
        sa.PrimaryKeyConstraint('id', name=op.f('activity_pkey'))
    )
    op.create_index(op.f('ix_activity_todo_id'), 'activity', ['todo_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_activity_todo_id'), table_name='activity')
    op.drop_table('activity')
    op.drop_index(op.f('ix_comment_todo_id'), table_name='comment')
    op.drop_table('comment')
