"""Add academic risk predictions and dashboard sessions."""

from alembic import op
import sqlalchemy as sa

revision = "57c024832e11"
down_revision = ("cc33dd44ee55", "c9d0e1f2a3b5")
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table("academic_risk_predictions"):
        op.create_table(
            "academic_risk_predictions",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
            sa.Column("term_id", sa.String(80), nullable=False),
            sa.Column("model_version", sa.String(36), nullable=False),
            sa.Column("snapshot_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("exam_date", sa.Date(), nullable=False),
            sa.Column("support_threshold", sa.Float(), nullable=False),
            sa.Column("probability", sa.Float(), nullable=True),
            sa.Column("contributions", sa.Text(), nullable=False),
            sa.UniqueConstraint("student_id", "term_id", "snapshot_at", "model_version"),
        )
        op.create_index("ix_academic_risk_predictions_expires_at", "academic_risk_predictions", ["expires_at"])

    if not inspector.has_table("dashboard_sessions"):
        op.create_table(
            "dashboard_sessions",
            sa.Column("token_digest", sa.String(64), primary_key=True),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("role", sa.String(16), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_dashboard_sessions_expires_at", "dashboard_sessions", ["expires_at"])


def downgrade() -> None:
    op.drop_table("dashboard_sessions")
    op.drop_table("academic_risk_predictions")
