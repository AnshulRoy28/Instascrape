import os
import yaml
from datetime import datetime
from sqlalchemy.orm import Session
from .models import Post

# Config file path
CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.yaml")

# Load configuration
def load_config():
    if not os.path.exists(CONFIG_PATH):
        return {
            "companies": [
                {"name": "Senses", "instagram": "senses.india"},
                {"name": "Go Zero", "instagram": "gozero_official"}
            ]
        }
    with open(CONFIG_PATH, "r") as f:
        return yaml.safe_load(f)

def scrape_instagram_profile(instagram_handle: str, company_name: str):
    """
    Attempt to scrape a public Instagram profile using Playwright.
    """
    from playwright.sync_api import sync_playwright
    import json
    
    posts = []
    url = f"https://www.instagram.com/{instagram_handle}/"
    
    with sync_playwright() as p:
        # Launch browser in headless mode
        browser = p.chromium.launch(headless=True)
        
        # Standard user-agent and setup
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800}
        )
        
        # Load cookies if they exist (resolve absolute path relative to backend root)
        cookies_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "cookies.json")
        if os.path.exists(cookies_file):
            try:
                with open(cookies_file, "r") as f:
                    cookies = json.load(f)
                    
                    # Clean up sameSite attribute for Playwright compatibility
                    cleaned_cookies = []
                    for cookie in cookies:
                        c = cookie.copy()
                        if "sameSite" in c:
                            val = str(c["sameSite"]).capitalize()
                            if val in ["Strict", "Lax", "None"]:
                                c["sameSite"] = val
                            else:
                                del c["sameSite"]
                        cleaned_cookies.append(c)
                        
                    context.add_cookies(cleaned_cookies)
                print(f"[SCRAPER] Loaded and sanitized session cookies for {company_name}")
            except Exception as e:
                print(f"[SCRAPER] Error loading cookies.json: {e}")
                
        page = context.new_page()
        
        try:
            print(f"[SCRAPER] Navigating to {url}...")
            # Wait up to 15 seconds
            page.goto(url, wait_until="networkidle", timeout=15000)
            
            # Instagram will often show a login dialog. Let's wait a bit.
            page.wait_for_timeout(4000)
            
            # Scroll down slightly to trigger loading of items in the grid
            page.evaluate("window.scrollTo(0, 400)")
            page.wait_for_timeout(2000)
            
            # Attempt to extract links to standard posts and video reels
            post_elements = page.query_selector_all('a[href*="/p/"], a[href*="/reel/"]')
            
            # Limit to top 5 posts
            post_links = []
            for elem in post_elements:
                href = elem.get_attribute("href")
                if href:
                    full_url = href if href.startswith("http") else f"https://www.instagram.com{href}"
                    # Normalize URL (strip query parameters)
                    if "?" in full_url:
                        full_url = full_url.split("?")[0]
                    # Ensure ends with trailing slash
                    if not full_url.endswith("/"):
                        full_url += "/"
                    if full_url not in post_links:
                        post_links.append(full_url)
                if len(post_links) >= 5:
                    break
            
            print(f"[SCRAPER] Found {len(post_links)} post links on profile.")
            
            for post_url in post_links:
                # For public profile scraping, the caption is often stored in the img alt tag
                caption = ""
                anchor = page.query_selector(f'a[href*="{post_url.replace("https://www.instagram.com", "")}"]')
                if anchor:
                    img = anchor.query_selector('img')
                    if img:
                        alt = img.get_attribute("alt")
                        if alt:
                            caption = alt
                            
                posted_at = datetime.now()
                
                posts.append({
                    "company_name": company_name,
                    "source": "Instagram",
                    "post_url": post_url,
                    "caption": caption or f"Instagram post from {company_name}",
                    "posted_at": posted_at
                })
                
        except Exception as e:
            print(f"[SCRAPER] Error scraping {company_name} ({instagram_handle}): {e}")
        finally:
            browser.close()
            
    return posts

def collect_new_posts(db: Session, company_name: str = None) -> list:
    """
    Main collector function that coordinates the collection of new posts.
    Optionally filters by specific company name or slug.
    """
    config = load_config()
    collected_posts = []
    
    companies = config.get("companies", [])
    if company_name:
        normalized_target = company_name.lower().replace("-", " ").strip()
        companies = [
            c for c in companies 
            if c["name"].lower().strip() == normalized_target 
            or c["instagram"].lower().strip() == normalized_target
            or c["name"].lower().replace(" ", "-") == company_name.lower().strip()
        ]
        print(f"[SCRAPER] Target filter '{company_name}' matched {len(companies)} configured startups.")
        
    for comp in companies:
        name = comp["name"]
        handle = comp["instagram"]
        
        print(f"[SCRAPER] Collecting live posts for {name} ({handle}).")
        posts = scrape_instagram_profile(handle, name)
        collected_posts.extend(posts)
        
    return collected_posts
