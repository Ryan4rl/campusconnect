"""student services

Revision ID: 3fea1e92754f
Revises: 07d870ae9662
Create Date: 2026-12-01 12:11:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3fea1e92754f'
down_revision: Union[str, Sequence[str], None] = '07d870ae9662'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('service_categories',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('university_id', sa.Uuid(), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('slug', sa.String(length=100), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.ForeignKeyConstraint(['university_id'], ['universities.id'], name=op.f('fk_service_categories_university_id_universities'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_service_categories')),
    sa.UniqueConstraint('university_id', 'slug', name='uq_service_categories_university_id_slug')
    )
    op.create_index(op.f('ix_service_categories_university_id'), 'service_categories', ['university_id'], unique=False)
    op.create_table('service_listings',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('university_id', sa.Uuid(), nullable=False),
    sa.Column('provider_id', sa.Uuid(), nullable=False),
    sa.Column('category_id', sa.Uuid(), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('price_text', sa.String(length=100), nullable=True),
    sa.Column('location', sa.String(length=200), nullable=True),
    sa.Column('status', sa.Enum('ACTIVE', 'PAUSED', 'CLOSED', name='servicelistingstatus', native_enum=False, length=10), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.ForeignKeyConstraint(['category_id'], ['service_categories.id'], name=op.f('fk_service_listings_category_id_service_categories'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['provider_id'], ['users.id'], name=op.f('fk_service_listings_provider_id_users'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['university_id'], ['universities.id'], name=op.f('fk_service_listings_university_id_universities'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_service_listings'))
    )
    op.create_index(op.f('ix_service_listings_category_id'), 'service_listings', ['category_id'], unique=False)
    op.create_index(op.f('ix_service_listings_provider_id'), 'service_listings', ['provider_id'], unique=False)
    op.create_index(op.f('ix_service_listings_university_id'), 'service_listings', ['university_id'], unique=False)
    op.create_table('service_requests',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('listing_id', sa.Uuid(), nullable=False),
    sa.Column('requester_id', sa.Uuid(), nullable=False),
    sa.Column('message', sa.Text(), nullable=True),
    sa.Column('status', sa.Enum('PENDING', 'ACCEPTED', 'REJECTED', name='servicerequeststatus', native_enum=False, length=10), nullable=False),
    sa.Column('reviewed_by', sa.Uuid(), nullable=True),
    sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.ForeignKeyConstraint(['listing_id'], ['service_listings.id'], name=op.f('fk_service_requests_listing_id_service_listings'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['requester_id'], ['users.id'], name=op.f('fk_service_requests_requester_id_users'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['reviewed_by'], ['users.id'], name=op.f('fk_service_requests_reviewed_by_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_service_requests'))
    )
    op.create_index(op.f('ix_service_requests_listing_id'), 'service_requests', ['listing_id'], unique=False)
    op.create_index(op.f('ix_service_requests_requester_id'), 'service_requests', ['requester_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_service_requests_requester_id'), table_name='service_requests')
    op.drop_index(op.f('ix_service_requests_listing_id'), table_name='service_requests')
    op.drop_table('service_requests')
    op.drop_index(op.f('ix_service_listings_university_id'), table_name='service_listings')
    op.drop_index(op.f('ix_service_listings_provider_id'), table_name='service_listings')
    op.drop_index(op.f('ix_service_listings_category_id'), table_name='service_listings')
    op.drop_table('service_listings')
    op.drop_index(op.f('ix_service_categories_university_id'), table_name='service_categories')
    op.drop_table('service_categories')
