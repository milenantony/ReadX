from alembic import op
import sqlalchemy as sa

revision = "0007_auth_throttle"
down_revision = "0006_bookmarks"

def upgrade():
    op.create_table(
        "auth_throttles",
        sa.Column("bucket", sa.String(80), primary_key=True),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
    )
    op.create_index("ix_auth_throttles_window_start", "auth_throttles", ["window_start"])

def downgrade():
    op.drop_table("auth_throttles")
