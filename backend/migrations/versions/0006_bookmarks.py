from alembic import op
import sqlalchemy as sa

revision = "0006_bookmarks"
down_revision = "0005_intelligence"

def upgrade():
    op.create_table(
        "bookmarks",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("article_id", sa.Integer(), sa.ForeignKey("articles.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("saved_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_bookmarks_user_saved_at", "bookmarks", ["user_id", "saved_at"])
    op.create_index("ix_bookmarks_article_id", "bookmarks", ["article_id"])

def downgrade():
    op.drop_table("bookmarks")
