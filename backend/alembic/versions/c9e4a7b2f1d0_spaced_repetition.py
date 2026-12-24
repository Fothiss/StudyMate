"""spaced repetition

Revision ID: c9e4a7b2f1d0
Revises: 8c634b21d920
Create Date: 2026-12-17 15:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c9e4a7b2f1d0'
down_revision: Union[str, Sequence[str], None] = '8c634b21d920'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Корневая личность вопроса: ссылка на саму себя.
    op.add_column(
        'questions',
        sa.Column('root_question_id', sa.String(length=36), nullable=True),
    )
    op.create_foreign_key(
        None,
        'questions',
        'questions',
        ['root_question_id'],
        ['id'],
        ondelete='SET NULL',
    )
    op.create_index(
        op.f('ix_questions_root_question_id'),
        'questions',
        ['root_question_id'],
        unique=False,
    )

    # Происхождение теста; существующие строки считаются обычными.
    op.add_column('tests', sa.Column('origin', sa.String(length=16), nullable=True))
    op.execute("UPDATE tests SET origin = 'generated' WHERE origin IS NULL")
    op.alter_column('tests', 'origin', existing_type=sa.String(length=16), nullable=False)

    # Оценка открытого ответа: 0–100 → 0–5 с округлением вниз.
    op.execute(
        "UPDATE answers SET llm_score = floor(llm_score / 20) "
        "WHERE llm_score IS NOT NULL"
    )
    op.alter_column(
        'answers',
        'llm_score',
        existing_type=sa.Numeric(precision=6, scale=2),
        type_=sa.SmallInteger(),
        existing_nullable=True,
    )

    op.create_table(
        'review_cards',
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('question_id', sa.String(length=36), nullable=False),
        sa.Column('due_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('ease_factor', sa.Float(), nullable=False),
        sa.Column('interval_days', sa.Integer(), nullable=False),
        sa.Column('repetitions', sa.Integer(), nullable=False),
        sa.Column('lapses', sa.Integer(), nullable=False),
        sa.Column('last_reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['question_id'], ['questions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'question_id', name='uq_review_cards_user_question'),
    )
    op.create_index(
        op.f('ix_review_cards_question_id'), 'review_cards', ['question_id'], unique=False
    )
    op.create_index(
        op.f('ix_review_cards_user_id'), 'review_cards', ['user_id'], unique=False
    )

    op.create_table(
        'review_events',
        sa.Column('card_id', sa.String(length=36), nullable=False),
        sa.Column('answer_id', sa.String(length=36), nullable=False),
        sa.Column('quality', sa.Integer(), nullable=False),
        sa.Column('occurred_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint('quality >= 0 AND quality <= 5', name='ck_review_events_quality'),
        sa.ForeignKeyConstraint(['answer_id'], ['answers.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['card_id'], ['review_cards.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('answer_id'),
    )
    op.create_index(
        op.f('ix_review_events_card_id'), 'review_events', ['card_id'], unique=False
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_review_events_card_id'), table_name='review_events')
    op.drop_table('review_events')
    op.drop_index(op.f('ix_review_cards_user_id'), table_name='review_cards')
    op.drop_index(op.f('ix_review_cards_question_id'), table_name='review_cards')
    op.drop_table('review_cards')

    op.execute(
        "UPDATE answers SET llm_score = llm_score * 20 "
        "WHERE llm_score IS NOT NULL"
    )
    op.alter_column(
        'answers',
        'llm_score',
        existing_type=sa.SmallInteger(),
        type_=sa.Numeric(precision=6, scale=2),
        existing_nullable=True,
    )

    op.drop_column('tests', 'origin')

    op.drop_index(op.f('ix_questions_root_question_id'), table_name='questions')
    op.drop_column('questions', 'root_question_id')
