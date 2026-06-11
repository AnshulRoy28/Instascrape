import os
import json
import requests
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env'), override=True)

# Set API Keys
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    try:
        genai.configure(api_key=GEMINI_API_KEY)
    except Exception as e:
        print(f"[SUMMARIZER] Error configuring Gemini SDK: {e}")

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/owl-alpha")

CATEGORIES = [
    "Product Launch",
    "Marketing Campaign",
    "Collaboration",
    "Event",
    "Hiring",
    "General Update"
]

def generate_local_fallback(caption: str) -> dict:
    """
    Local keyword-based fallback if no LLM APIs are configured.
    Ensures backend functions properly without API key.
    """
    caption_lower = caption.lower()
    
    # Categorization rules
    if any(k in caption_lower for k in ["launch", "introduce", "introducing", "presents", "presents:", "new style", "new product", "now shipping"]):
        category = "Product Launch"
    elif any(k in caption_lower for k in ["hiring", "join our team", "careers", "we are hiring", "apply via"]):
        category = "Hiring"
    elif any(k in caption_lower for k in ["event", "pop-up", "showcase", "friday to sunday", "booth", "exhibition"]):
        category = "Event"
    elif any(k in caption_lower for k in ["collab", "partnership", "partnered", "collaborated", "together with"]):
        category = "Collaboration"
    elif any(k in caption_lower for k in ["campaign", "feel the sound", "commercial", "starring", "behind the scenes"]):
        category = "Marketing Campaign"
    else:
        category = "General Update"
        
    # Simple summary generator (first sentence or first 120 chars)
    clean_caption = " ".join([w for w in caption.split() if not w.startswith("#")])
    
    sentences = clean_caption.split(". ")
    if sentences:
        first_sentence = sentences[0].strip()
        if not first_sentence.endswith("."):
            first_sentence += "."
        summary = first_sentence
    else:
        summary = clean_caption[:120].strip() + "..."
        
    if len(summary) > 130:
        summary = summary[:120].strip() + "..."
        
    return {
        "category": category,
        "summary": summary
    }

def summarize_with_openrouter(caption: str) -> dict:
    """
    Summarizes and categorizes a caption using OpenRouter API.
    """
    prompt = f"""
Analyze the following Instagram post caption from a startup and generate a JSON object containing:
1. "summary": A concise one-sentence summary of the update (maximum 120 characters). Focus on the core business news.
2. "category": Classification of the post. It MUST be exactly one of the following:
   - Product Launch
   - Marketing Campaign
   - Collaboration
   - Event
   - Hiring
   - General Update

Output MUST be valid JSON matching this schema:
{{
  "category": "string",
  "summary": "string"
}}

Do not include any extra text, markdown formatting blocks (like ```json), or explanations.

Caption:
"{caption}"
"""
    try:
        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:3000",
            "X-Title": "Startup Activity Tracker",
        }
        
        payload = {
            "model": OPENROUTER_MODEL,
            "messages": [
                {"role": "user", "content": prompt}
            ]
        }
        
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=30
        )
        
        if response.status_code != 200:
            raise Exception(f"OpenRouter returned status {response.status_code}: {response.text}")
            
        response_data = response.json()
        content = response_data["choices"][0]["message"]["content"].strip()
        
        # Clean up possible markdown code blocks around the JSON response
        if content.startswith("```"):
            lines = content.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            content = "\n".join(lines).strip()
            
        result = json.loads(content)
        
        # Validate category
        if result.get("category") not in CATEGORIES:
            result["category"] = "General Update"
            
        # Ensure summary size constraint
        if len(result.get("summary", "")) > 150:
            result["summary"] = result["summary"][:140] + "..."
            
        return result
        
    except Exception as e:
        print(f"[SUMMARIZER] OpenRouter error: {e}. Falling back to local summarizer.")
        return generate_local_fallback(caption)

def summarize_with_gemini(caption: str) -> dict:
    """
    Summarizes and categorizes a caption using Google Gemini API.
    """
    try:
        model = genai.GenerativeModel("gemini-2.5-flash")
        
        prompt = f"""
Analyze the following Instagram post caption from a startup and generate a JSON object containing:
1. "summary": A concise one-sentence summary of the update (maximum 120 characters). Focus on the core business news.
2. "category": Classification of the post. It MUST be exactly one of the following:
   - Product Launch
   - Marketing Campaign
   - Collaboration
   - Event
   - Hiring
   - General Update

Output MUST be valid JSON matching this schema:
{{
  "category": "string",
  "summary": "string"
}}

Do not include any extra text, markdown formatting blocks (like ```json), or explanations.

Caption:
"{caption}"
"""
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"}
        )
        
        result = json.loads(response.text.strip())
        
        if result.get("category") not in CATEGORIES:
            result["category"] = "General Update"
            
        if len(result.get("summary", "")) > 150:
            result["summary"] = result["summary"][:140] + "..."
            
        return result
        
    except Exception as e:
        print(f"[SUMMARIZER] Gemini error: {e}. Falling back to local summarizer.")
        return generate_local_fallback(caption)

def summarize_post(caption: str) -> dict:
    """
    Queries OpenRouter or Gemini API to summarize and categorize an Instagram caption.
    Falls back to a keyword-based local summary if API keys are not set.
    """
    if not caption or caption.strip() == "":
        return {
            "category": "General Update",
            "summary": "No caption provided."
        }
        
    if OPENROUTER_API_KEY:
        print(f"[SUMMARIZER] Using OpenRouter API ({OPENROUTER_MODEL}).")
        return summarize_with_openrouter(caption)
        
    if GEMINI_API_KEY:
        print("[SUMMARIZER] Using Gemini API (gemini-2.5-flash).")
        return summarize_with_gemini(caption)
        
    print("[SUMMARIZER] No API key configured. Using local rule-based fallback.")
    return generate_local_fallback(caption)
