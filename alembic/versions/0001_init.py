"""init schema

Revision ID: 0001
Revises:
Create Date: 2024-01-01
"""
from alembic import op
import sqlalchemy as sa

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'pipelines',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(150), nullable=False, unique=True),
        sa.Column('description', sa.Text()),
        sa.Column('source_format', sa.String(10), nullable=False),
        sa.Column('schema_definition', sa.JSON(), nullable=False),
        sa.Column('transformation_rules', sa.JSON()),
        sa.Column('active', sa.Boolean(), default=True),
        sa.Column('created_by', sa.String(150)),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        'pipeline_jobs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('pipeline_id', sa.Integer(), sa.ForeignKey('pipelines.id'), nullable=False),
        sa.Column('status', sa.String(20), default='PENDING'),
        sa.Column('source_filename', sa.String(255)),
        sa.Column('total_rows', sa.Integer()),
        sa.Column('processed_rows', sa.Integer()),
        sa.Column('failed_rows', sa.Integer()),
        sa.Column('error_message', sa.Text()),
        sa.Column('duration_seconds', sa.Float()),
        sa.Column('started_at', sa.DateTime()),
        sa.Column('finished_at', sa.DateTime()),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index('ix_pipeline_jobs_pipeline_id', 'pipeline_jobs', ['pipeline_id'])
    op.create_index('ix_pipeline_jobs_status', 'pipeline_jobs', ['status'])

    op.create_table(
        'processed_records',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('job_id', sa.Integer(), sa.ForeignKey('pipeline_jobs.id'), nullable=False),
        sa.Column('row_number', sa.Integer(), nullable=False),
        sa.Column('data', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index('ix_processed_records_job_id', 'processed_records', ['job_id'])

    op.create_table(
        'validation_errors',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('job_id', sa.Integer(), sa.ForeignKey('pipeline_jobs.id'), nullable=False),
        sa.Column('row_number', sa.Integer()),
        sa.Column('column_name', sa.String(100)),
        sa.Column('error_type', sa.String(100)),
        sa.Column('message', sa.Text()),
        sa.Column('raw_value', sa.Text()),
    )
    op.create_index('ix_validation_errors_job_id', 'validation_errors', ['job_id'])


def downgrade():
    op.drop_table('validation_errors')
    op.drop_table('processed_records')
    op.drop_table('pipeline_jobs')
    op.drop_table('pipelines')
