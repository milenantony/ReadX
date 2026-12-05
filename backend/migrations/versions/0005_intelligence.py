from alembic import op
import sqlalchemy as sa

revision = "0005_intelligence"
down_revision = "0004_article_feed_text"

def upgrade():
    op.create_table(
        "article_enrichments",
        sa.Column("article_id", sa.Integer(), sa.ForeignKey("articles.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("summary", sa.Text()),
        sa.Column("explanation", sa.Text()),
        sa.Column("classification", sa.JSON()),
        sa.Column("provider", sa.String(20)),
        sa.Column("model", sa.String(80)),
        sa.Column("generated_at", sa.DateTime(timezone=True)),
        sa.Column("failures", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "trend_snapshots",
        sa.Column("tag_id", sa.Integer(), sa.ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("day", sa.Date(), primary_key=True),
        sa.Column("articles", sa.Integer(), nullable=False),
        sa.Column("sources", sa.Integer(), nullable=False),
    )
    op.create_index("ix_trend_snapshots_day", "trend_snapshots", ["day"])

def downgrade():
    op.drop_table("trend_snapshots")
    op.drop_table("article_enrichments")
