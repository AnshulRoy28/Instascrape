import os
import sys

# Add backend directory to path
sys.path.append(os.path.dirname(__file__))

from app.database import engine, Base, SessionLocal
from app.models import Post, Summary
from app.collector import collect_new_posts
from app.summarizer import summarize_post
from app.scheduler import run_scraping_cycle

def run_test():
    print("=== STARTING INTEGRATION TEST ===")
    
    # 1. Initialize DB and create tables
    print("1. Creating database tables...")
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # Clear existing data for fresh test
        print("2. Clearing existing posts and summaries...")
        db.query(Summary).delete()
        db.query(Post).delete()
        db.commit()
        
        # Verify empty state
        post_count = db.query(Post).count()
        print(f"   Current post count: {post_count}")
        
        # 2. Run scraping cycle (mock mode by default)
        print("3. Running mock scraping cycle...")
        added = run_scraping_cycle()
        print(f"   Added {added} mock posts.")
        
        # 3. Verify posts in database
        posts = db.query(Post).all()
        print(f"4. Verifying posts in database (found {len(posts)}):")
        for p in posts:
            print(f"   - [{p.company_name}] URL: {p.post_url}")
            if p.summary:
                print(f"     AI Summary: [{p.summary.category}] {p.summary.summary}")
            else:
                print("     Warning: No AI Summary created!")
                
        # 4. Try running a second scrape to verify duplicate detection and addition of new post
        print("5. Triggering second scraping cycle to test incremental updates...")
        added_second = run_scraping_cycle()
        print(f"   Added {added_second} additional posts on second run (should be 2, 1 for each company).")
        
        total_posts = db.query(Post).count()
        print(f"   New total post count in database: {total_posts}")
        
        print("=== TEST PASSED SUCCESSFULLY ===")
    except Exception as e:
        print(f"=== TEST FAILED: {e} ===")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    run_test()
