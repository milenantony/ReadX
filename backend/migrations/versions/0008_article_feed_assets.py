from alembic import op
import sqlalchemy as sa

revision = "0008_article_feed_assets"
down_revision = "0007_auth_throttle"


def upgrade():
    op.add_column("articles", sa.Column("feed_assets", sa.JSON(none_as_null=True), nullable=True))


def downgrade():
    op.drop_column("articles", "feed_assets")
