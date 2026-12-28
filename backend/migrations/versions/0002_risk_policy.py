"""Ghi phiên bản ngưỡng. Không suy đoán phiên bản của bản ghi trước migration."""
import sqlalchemy as sa
from alembic import op

revision = "0002_risk_policy"
down_revision = "0001_history"


def upgrade():
    op.add_column("analysis_runs", sa.Column("risk_policy", sa.String(80)))


def downgrade():
    op.drop_column("analysis_runs", "risk_policy")
