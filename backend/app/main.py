import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import desc

from .database import engine, Base, get_db
from .models import Post, Summary
from .scheduler import start_scheduler, stop_scheduler, run_scraping_cycle
from .collector import load_config, CONFIG_PATH
from pydantic import BaseModel
import yaml

# Lifespan context manager for startup/shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create tables if they do not exist
    # (For SQLite, this is convenient. For Postgres, the db_init.sql handles it, but this is a safe fallback)
    Base.metadata.create_all(bind=engine)
    
    # Start background scheduler
    start_scheduler()
    
    yield
    
    # Shutdown: Stop background scheduler
    stop_scheduler()

app = FastAPI(
    title="Startup Activity Tracker API",
    description="Backend API for tracking, aggregating, and summarizing startup Instagram activities.",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for dev simplicity; can lock down in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {
        "status": "healthy",
        "service": "Startup Tracker API"
    }

@app.get("/companies")
def get_companies():
    """
    Returns the list of tracked companies.
    """
    try:
        config = load_config()
        return config.get("companies", [])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class CompanyCreate(BaseModel):
    name: str
    instagram: str

@app.post("/companies")
def add_company(company: CompanyCreate):
    """
    Persistently adds a new company to config.yaml.
    """
    try:
        config = load_config()
        companies = config.get("companies", [])
        
        # Check if already exists (case-insensitive check)
        exists = any(
            c["name"].lower().strip() == company.name.lower().strip() 
            or c["instagram"].lower().strip() == company.instagram.lower().strip()
            for c in companies
        )
        
        if not exists:
            companies.append({
                "name": company.name.strip(),
                "instagram": company.instagram.strip()
            })
            config["companies"] = companies
            
            # Write back to config.yaml
            with open(CONFIG_PATH, "w") as f:
                yaml.safe_dump(config, f)
                
            return {
                "status": "success",
                "message": f"Successfully added {company.name} to tracking list.",
                "companies": companies
            }
        else:
            return {
                "status": "exists",
                "message": f"Company or Instagram page already exists in configuration.",
                "companies": companies
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/posts")
def get_posts(
    company: str = Query(None, description="Filter posts by company name"),
    db: Session = Depends(get_db)
):
    """
    Retrieves latest posts and their corresponding AI summaries.
    Can be filtered by company name (case-insensitive).
    """
    try:
        query = db.query(Post)
        
        if company:
            # Normalize user slug query (e.g. epigamia-yogert -> epigamia yogert) to match the database name
            normalized_company = company.lower().replace("-", " ").strip()
            query = query.filter(Post.company_name.ilike(f"%{normalized_company}%"))

        # Order by post date desc
        posts = query.order_by(desc(Post.posted_at)).all()
        
        response_data = []
        for post in posts:
            summary_info = None
            if post.summary:
                summary_info = {
                    "category": post.summary.category,
                    "summary": post.summary.summary,
                    "created_at": post.summary.created_at
                }
            
            response_data.append({
                "id": post.id,
                "company_name": post.company_name,
                "source": post.source,
                "post_url": post.post_url,
                "caption": post.caption,
                "posted_at": post.posted_at,
                "collected_at": post.collected_at,
                "summary": summary_info
            })
            
        return response_data
    except Exception as e:
        print(f"[API ERROR] GET /posts failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/scrape")
def trigger_scrape(company: str = Query(None, description="Filter scrape target by company name or slug")):
    """
    Manually triggers the scraping and summarization pipeline for all or a specific company.
    """
    try:
        new_count = run_scraping_cycle(company_name=company)
        return {
            "status": "success",
            "message": f"Scraping completed. Added {new_count} new posts.",
            "new_posts_count": new_count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scraping trigger failed: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
