"""workflow fixes constraints

Revision ID: fb1ba728a924
Revises: a6226552aaf9
Create Date: 2026-12-01 17:53:36.938139

Batch mode is used so the constraint changes also apply on SQLite.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fb1ba728a924'
down_revision: Union[str, Sequence[str], None] = 'a6226552aaf9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('audit_logs') as batch_op:
        batch_op.alter_column('actor_id', existing_type=sa.Uuid(), nullable=True)
        batch_op.drop_constraint(op.f('fk_audit_logs_actor_id_users'), type_='foreignkey')
        batch_op.drop_constraint(op.f('fk_audit_logs_university_id_universities'), type_='foreignkey')
        batch_op.create_foreign_key(op.f('fk_audit_logs_actor_id_users'), 'users', ['actor_id'], ['id'], ondelete='SET NULL')
        batch_op.create_foreign_key(op.f('fk_audit_logs_university_id_universities'), 'universities', ['university_id'], ['id'], ondelete='SET NULL')
    with op.batch_alter_table('service_requests') as batch_op:
        batch_op.create_unique_constraint('uq_service_requests_listing_id_requester_id_status', ['listing_id', 'requester_id', 'status'])


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('service_requests') as batch_op:
        batch_op.drop_constraint('uq_service_requests_listing_id_requester_id_status', type_='unique')
    with op.batch_alter_table('audit_logs') as batch_op:
        batch_op.drop_constraint(op.f('fk_audit_logs_university_id_universities'), type_='foreignkey')
        batch_op.drop_constraint(op.f('fk_audit_logs_actor_id_users'), type_='foreignkey')
        batch_op.create_foreign_key(op.f('fk_audit_logs_university_id_universities'), 'universities', ['university_id'], ['id'], ondelete='CASCADE')
        batch_op.create_foreign_key(op.f('fk_audit_logs_actor_id_users'), 'users', ['actor_id'], ['id'], ondelete='CASCADE')
        batch_op.alter_column('actor_id', existing_type=sa.Uuid(), nullable=False)
