"""Lược đồ hiện tại để đối chiếu migration bằng alembic check."""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

metadata = sa.MetaData()
versions = sa.Table(
    "model_versions", metadata,
    sa.Column("version", sa.String(80), primary_key=True),
    sa.Column("report", JSONB, nullable=False),
)
runs = sa.Table(
    "analysis_runs", metadata,
    sa.Column("id", sa.Uuid, primary_key=True),
    sa.Column("owner", sa.String(64), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column("kind", sa.String(8), nullable=False),
    sa.Column("risk", sa.String(8), nullable=False),
    sa.Column("risk_policy", sa.String(80)),
    sa.Column("label", sa.String(16)),
    sa.Column("score", sa.Float),
    sa.Column("model_version", sa.String(80), sa.ForeignKey("model_versions.version")),
    sa.Column("rule_version", sa.String(80)),
    sa.Index("ix_runs_owner_time", "owner", "created_at", "id"),
    sa.Index("ix_runs_time", "created_at"),
)
