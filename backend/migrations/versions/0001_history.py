"""Lịch sử tối thiểu và danh mục mô hình đã đánh giá."""
import json
from pathlib import Path

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0001_history"
down_revision = None


def upgrade():
    versions = op.create_table(
        "model_versions",
        sa.Column("version", sa.String(80), primary_key=True),
        sa.Column("report", JSONB, nullable=False),
    )
    data = Path(__file__).resolve().parents[2] / "app" / "releases_v1.json"
    reports = json.loads(data.read_text("utf8"))
    op.bulk_insert(versions, [{"version": key, "report": report} for key, report in reports.items()])
    op.create_table(
        "analysis_runs",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("owner", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("kind", sa.String(8), nullable=False),
        sa.Column("risk", sa.String(8), nullable=False),
        sa.Column("label", sa.String(16)),
        sa.Column("score", sa.Float),
        sa.Column("model_version", sa.String(80), sa.ForeignKey("model_versions.version")),
        sa.Column("rule_version", sa.String(80)),
        sa.CheckConstraint("risk IN ('low','medium','high')"),
        sa.CheckConstraint("""(kind = 'url' AND rule_version IS NOT NULL AND model_version IS NULL
            AND score IS NULL AND label IS NULL) OR
            (kind IN ('message','image') AND model_version IS NOT NULL AND rule_version IS NULL
            AND score IS NOT NULL AND score BETWEEN 0 AND 1
            AND label IS NOT NULL AND label IN ('legitimate','scam'))"""),
    )
    op.create_index("ix_runs_owner_time", "analysis_runs", ["owner", "created_at", "id"])
    op.create_index("ix_runs_time", "analysis_runs", ["created_at"])


def downgrade():
    op.drop_table("analysis_runs")
    op.drop_table("model_versions")
