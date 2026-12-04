"""
Test script to verify connection to Transfermarkt Manchester United page
"""

import time
import random
from playwright.sync_api import sync_playwright
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("logs/test_connection.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def test_connection():
    """
    Test connection to Transfermarkt Manchester United page
    """
    BASE_URL = "https://www.transfermarkt.co.uk"
    TEAM_PAGE = "/manchester-united/verein/215/saison/gesamt/plus/1?rechts=0&y=1892&x=1&y=1893&x=1"
    
    logger.info("Starting connection test")
    
    with sync_playwright() as p:
        # Launch browser
        logger.info("Launching browser...")
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        # Set user agent
        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        ]
        page.set_extra_http_headers({"User-Agent": random.choice(user_agents)})
        
        try:
            # Navigate to the team page
            logger.info("Navigating to Manchester United team page...")
            url = BASE_URL + TEAM_PAGE
            logger.info(f"Target URL: {url}")
            
            response = page.goto(url, wait_until="networkidle")
            logger.info(f"HTTP Status Code: {response.status}")
            
            # Wait for content to load
            logger.info("Waiting for page to load...")
            time.sleep(5)
            
            # Get page title
            title = page.title()
            logger.info(f"Page Title: {title}")
            
            # Get HTML content
            html_content = page.content()
            logger.info(f"HTML Content Length: {len(html_content)} characters")
            
            # Save raw HTML to file
            with open("data/raw/test_page.html", "w", encoding="utf-8") as f:
                f.write(html_content)
            logger.info("Saved raw HTML to data/raw/test_page.html")
            
        except Exception as e:
            logger.error(f"Error during connection test: {e}")
            raise
            
        finally:
            browser.close()
            logger.info("Browser closed")

if __name__ == "__main__":
    test_connection()