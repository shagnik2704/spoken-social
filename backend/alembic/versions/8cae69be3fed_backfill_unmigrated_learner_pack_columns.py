"""backfill learner-pack columns that were added to the models without a migration

tutorials.installation_sheet_url, tutorial_contents.installation_sheet_url,
user_reflections.submission_type and user_reflections.image_url exist in the
models (and on databases where they were added by hand) but no migration ever
created them, so a database built from `alembic upgrade head` alone could not
run the course seed scripts or accept practice submissions. Every statement is
IF NOT EXISTS, so databases that already have the columns are left unchanged.

Revision ID: 8cae69be3fed
Revises: f1c2d3e4a5b6
Create Date: 2026-11-28 17:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = '8cae69be3fed'
down_revision: Union[str, Sequence[str], None] = 'f1c2d3e4a5b6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE tutorials ADD COLUMN IF NOT EXISTS installation_sheet_url TEXT")
    op.execute("ALTER TABLE tutorial_contents ADD COLUMN IF NOT EXISTS installation_sheet_url TEXT")
    op.execute(
        "ALTER TABLE user_reflections "
        "ADD COLUMN IF NOT EXISTS submission_type VARCHAR(50) NOT NULL DEFAULT 'reflection'"
    )
    op.execute("ALTER TABLE user_reflections ADD COLUMN IF NOT EXISTS image_url TEXT")


def downgrade() -> None:
    op.execute("ALTER TABLE user_reflections DROP COLUMN IF EXISTS image_url")
    op.execute("ALTER TABLE user_reflections DROP COLUMN IF EXISTS submission_type")
    op.execute("ALTER TABLE tutorial_contents DROP COLUMN IF EXISTS installation_sheet_url")
    op.execute("ALTER TABLE tutorials DROP COLUMN IF EXISTS installation_sheet_url")
