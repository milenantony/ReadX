import argparse
import logging
from pathlib import Path
from datetime import datetime, timezone

from apscheduler.schedulers.blocking import BlockingScheduler

from .briefs import publish_briefs
from .news_ingest import add_linkedin_story, backfill_tags, run_import, seed_sources
from .enrichment import run_enrichment
from .trends import refresh_trends
from .protection import purge_expired_auth

log = logging.getLogger(__name__)

def scheduled_update() -> int:
    imports = run_import()
    failed_sources = [slug for slug, count in imports.items() if count is None]
    if failed_sources:
        log.warning("Failed RSS sources: %s", ", ".join(failed_sources))
    log.info("Trend snapshots rebuilt: %s", refresh_trends())
    log.info("Article enrichment: %s", run_enrichment())
    purge_expired_auth()
    return int(bool(failed_sources))

def main() -> int:
    parser = argparse.ArgumentParser(description="ReadX RSS collection")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--publish-briefs", type=Path, metavar="FILE", help="Publish reviewed briefs from JSON")
    mode.add_argument("--source", metavar="SLUG", help="Import one enabled source")
    mode.add_argument("--schedule", action="store_true", help="Run once at startup and then periodically")
    mode.add_argument("--backfill-tags", action="store_true", help="Reclassify existing articles")
    mode.add_argument("--add-linkedin", metavar="URL", help="Add an attributed public LinkedIn link")
    mode.add_argument("--enrich", action="store_true", help="Generate article enrichment in a background batch")
    mode.add_argument("--rebuild-trends", action="store_true", help="Refresh the latest 90 days of trend snapshots")
    mode.add_argument("--update-once", action="store_true", help="Run collection, trends, enrichment, and cleanup once")
    parser.add_argument("--limit", type=int, help="Maximum articles in a manual enrichment batch (1–50)")
    parser.add_argument("--title", help="Title of the LinkedIn story")
    parser.add_argument("--author", help="Author of the LinkedIn story")
    parser.add_argument("--interval-minutes", type=int, default=60)
    args = parser.parse_args()
    if args.interval_minutes < 1:
        parser.error("--interval-minutes must be at least 1")
    if args.limit is not None and (not args.enrich or not 1 <= args.limit <= 50):
        parser.error("--limit requires --enrich and a value between 1 and 50")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    if args.publish_briefs:
        print(f"Published {publish_briefs(args.publish_briefs)} briefs")
        return 0
    seed_sources()
    if args.update_once:
        return scheduled_update()
    if args.enrich:
        results = run_enrichment(limit=args.limit)
        print(results)
        return int(results["failed"] > 0)
    if args.rebuild_trends:
        print(f"Rebuilt {refresh_trends()} trend snapshots")
        return 0
    if args.backfill_tags:
        print(f"Tagged {backfill_tags()} existing articles")
        return 0
    if args.add_linkedin:
        if args.title is None or args.author is None:
            parser.error("--add-linkedin requires --title and --author")
        try:
            inserted = add_linkedin_story(args.add_linkedin, args.title, args.author)
        except ValueError as error:
            parser.error(str(error))
        print("Added LinkedIn story" if inserted else "LinkedIn story already exists")
        return 0
    if args.schedule:
        scheduler = BlockingScheduler(timezone=timezone.utc)
        scheduler.add_job(
            scheduled_update, "interval", minutes=args.interval_minutes,
            next_run_time=datetime.now(timezone.utc), max_instances=1, coalesce=True,
        )
        try:
            scheduler.start()
        except KeyboardInterrupt:
            scheduler.shutdown(wait=True)
        return 0
    try:
        return int(any(count is None for count in run_import(args.source).values()))
    except ValueError as error:
        parser.error(str(error))

if __name__ == "__main__":
    raise SystemExit(main())
