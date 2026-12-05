from alembic import op
import sqlalchemy as sa

revision = "0004_article_feed_text"
down_revision = "0003_discovery"

def upgrade():
    op.add_column("articles", sa.Column("feed_text", sa.Text(), nullable=True))

def downgrade():
    op.drop_column("articles", "feed_text")
