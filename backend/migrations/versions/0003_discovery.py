from alembic import op
import sqlalchemy as sa

revision = "0003_discovery"
down_revision = "0002_news"

def upgrade():
    op.alter_column("news_sources", "feed_url", existing_type=sa.String(2048), nullable=True)
    op.create_table(
        "tags",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("kind", sa.String(12), nullable=False),
        sa.Column("slug", sa.String(40), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        sa.UniqueConstraint("kind", "slug", name="uq_tags_kind_slug"),
        sa.CheckConstraint("kind in ('topic', 'technology')", name="ck_tags_kind"),
    )
    op.create_table(
        "article_tags",
        sa.Column("article_id", sa.Integer(), sa.ForeignKey("articles.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("tag_id", sa.Integer(), sa.ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
    )
    op.create_index("ix_article_tags_tag_id", "article_tags", ["tag_id"])
    op.create_table(
        "user_tags",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("tag_id", sa.Integer(), sa.ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
    )

def downgrade():
    op.drop_table("user_tags")
    op.drop_table("article_tags")
    op.drop_table("tags")
    op.execute("update news_sources set enabled = false, feed_url = '' where feed_url is null")
    op.alter_column("news_sources", "feed_url", existing_type=sa.String(2048), nullable=False)
