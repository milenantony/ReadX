from alembic import op
import sqlalchemy as sa

revision = "0009_discovery_entries"
down_revision = "0008_article_feed_assets"


def upgrade():
    op.create_table(
        "discovery_entries",
        sa.Column("kind", sa.String(8), primary_key=True),
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("payload", sa.JSON(), nullable=False),
    )


def downgrade():
    op.drop_table("discovery_entries")
