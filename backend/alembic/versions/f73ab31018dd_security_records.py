"""Separate simulation labels from detected integrity mismatches."""
from alembic import op
import sqlalchemy as sa

revision = "f73ab31018dd"
down_revision = "d19cf0238a61"


def upgrade():
    op.create_table(
        "simulation_events",
        sa.Column("event_id", sa.String(100), primary_key=True),
        sa.Column("device_id", sa.String(64), sa.ForeignKey("devices.device_id"), nullable=False),
        sa.Column("attack_type", sa.String(48)),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "security_alerts",
        sa.Column("alert_id", sa.String(36), primary_key=True),
        sa.Column("device_id", sa.String(64), sa.ForeignKey("devices.device_id"), nullable=False),
        sa.Column("alert_type", sa.String(80), nullable=False),
        sa.Column("severity", sa.String(12), nullable=False),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('New', 'Resolved')"),
        sa.CheckConstraint("severity IN ('Low', 'Medium', 'High')"),
    )
    for table in ("simulation_events", "security_alerts"):
        op.create_index(f"ix_{table}_timestamp", table, ["timestamp"])


def downgrade():
    op.drop_table("security_alerts")
    op.drop_table("simulation_events")
