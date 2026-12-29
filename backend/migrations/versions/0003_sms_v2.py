"""Bổ sung hai phiên bản v2, giữ danh mục và lịch sử v1."""
import json
from pathlib import Path

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0003_sms_v2"
down_revision = "0002_risk_policy"

versions = sa.table("model_versions", sa.column("version", sa.String(80)), sa.column("report", JSONB))


def reports():
    snapshot = Path(__file__).resolve().parents[2] / "app" / "releases_v2.json"
    return json.loads(snapshot.read_text("utf8"))


def upgrade():
    op.bulk_insert(versions, [{"version": key, "report": value} for key, value in reports().items()])


def downgrade():
    # Khóa ngoại chặn downgrade nếu có lịch sử tham chiếu v2.
    op.execute(versions.delete().where(versions.c.version.in_(list(reports()))))
