"""
Simple test to verify basic Transfermarkt connectivity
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
        logging.FileHandler("logs/simple_test.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def simple_connection_test():
    """
    Simple connection test with minimal URL
    """
    BASE_URL = "https://www.transfermarkt.co.uk"
    
    logger.info("Starting simple connection test")
    
    with sync_playwright() as p:
        # Launch browser
        logger.info("Launching browser...")
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        # Set multiple user agents
        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        ]
        page.set_extra_http_headers({"User-Agent": random.choice(user_agents)})
        
        try:
            # Test basic homepage
            logger.info("Testing basic homepage...")
            response = page.goto(BASE_URL, wait_until="networkidle")
            logger.info(f"Homepage Status Code: {response.status}")
            
            # Wait for content to load
            time.sleep(3)
            
            # Check if we're redirected or blocked
            current_url = page.url
            logger.info(f"Current URL: {current_url}")
            
            # Get title
            title = page.title()
            logger.info(f"Page Title: {title}")
            
            # Save homepage HTML to file
            html_content = page.content()
            with open("data/raw/homepage.html", "w", encoding="utf-8") as f:
                f.write(html_content)
            logger.info("Saved homepage HTML to data/raw/homepage.html")
            
        except Exception as e:
            logger.error(f"Error during simple test: {e}")
            raise
            
        finally:
            browser.close()
            logger.info("Browser closed")

if __name__ == "__main__":
    simple_connection_test()