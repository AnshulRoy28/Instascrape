import os
from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session
from .database import SessionLocal
from .collector import collect_new_posts
from .summarizer import summarize_post
from .models import Post, Summary

scheduler = BackgroundScheduler()

def run_scraping_cycle(company_name: str = None) -> int:
    """
    Main job function called by scheduler or manually via API.
    Retrieves new posts, processes duplicates, generates summaries, and saves to database.
    """
    db: Session = SessionLocal()
    print(f"[SCHEDULER] Scraping cycle started... (Filter: {company_name or 'None'})")
    try:
        new_posts = collect_new_posts(db, company_name=company_name)
        added_count = 0
        
        for post_data in new_posts:
            # Check for duplicate
            exists = db.query(Post).filter(Post.post_url == post_data["post_url"]).first()
            if exists:
                continue
                
            # Create Post record
            post = Post(
                company_name=post_data["company_name"],
                source=post_data["source"],
                post_url=post_data["post_url"],
                caption=post_data["caption"],
                posted_at=post_data["posted_at"]
            )
            db.add(post)
            db.flush()  # Populate post.id
            
            # Generate AI Summary
            ai_data = summarize_post(post_data["caption"])
            summary = Summary(
                post_id=post.id,
                category=ai_data["category"],
                summary=ai_data["summary"]
            )
            db.add(summary)
            added_count += 1
            
        db.commit()
        print(f"[SCHEDULER] Scraping cycle completed successfully. Added {added_count} new posts.")
        return added_count
    except Exception as e:
        db.rollback()
        print(f"[SCHEDULER] Error during scraping cycle: {e}")
        raise e
    finally:
        db.close()

def start_scheduler():
    interval_hours = int(os.getenv("SCRAPE_INTERVAL_HOURS", "6"))
    # Avoid adding the job twice
    if not scheduler.get_jobs():
        scheduler.add_job(
            run_scraping_cycle,
            'interval',
            hours=interval_hours,
            id='instagram_scraper_job'
        )
    if not scheduler.running:
        scheduler.start()
        print(f"[SCHEDULER] Background scheduler started (running every {interval_hours} hours).")

def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown()
        print("[SCHEDULER] Background scheduler stopped.")
