"""Persist sensor and network predictions independently of simulation labels."""
from alembic import op
import sqlalchemy as sa

revision = "d19cf0238a61"
down_revision = "a661657ab1c0"


def upgrade():
    op.create_index("ix_telemetry_window", "telemetry", ["device_id", "sensor_id", "id"])
    op.create_table(
        "predictions",
        sa.Column("prediction_id", sa.String(36), primary_key=True),
        sa.Column("device_id", sa.String(64), sa.ForeignKey("devices.device_id"), nullable=False),
        sa.Column("telemetry_id", sa.BigInteger(), sa.ForeignKey("telemetry.id"), unique=True),
        sa.Column("source", sa.String(12), nullable=False),
        sa.Column("label", sa.String(12), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("score BETWEEN 0 AND 1"),
        sa.CheckConstraint("label IN ('normal','attack')"),
        sa.CheckConstraint("(source='sensor' AND telemetry_id IS NOT NULL) OR "
                           "(source='network' AND telemetry_id IS NULL)"),
    )
    op.create_index("ix_predictions_created_at", "predictions", ["created_at"])


def downgrade():
    op.drop_table("predictions")
    op.drop_index("ix_telemetry_window", table_name="telemetry")
