"""
Transfermarkt Scraper for Manchester United Historical Player Dataset
"""

import time
import random
import json
import logging
from typing import List, Dict, Optional
from playwright.sync_api import sync_playwright, Page
from urllib.parse import urljoin

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("logs/scraping.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Constants
BASE_URL = "https://www.transfermarkt.co.uk"
TEAM_PAGE = "/manchester-united/verein/215/saison/gesamt/plus/1?rechts=0&y=1892&x=1&y=1893&x=1"
PLAYER_INDEX_FILE = "data/checkpoints/player_index.json"

# User agents for rotation
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
]

def scrape_player_index() -> List[Dict[str, str]]:
    """
    Scrapes the Manchester United historical player index from Transfermarkt.
    Returns a list of player dictionaries with name and ID.
    """
    players = []
    
    with sync_playwright() as p:
        # Launch browser
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        # Set user agent
        page.set_extra_http_headers({"User-Agent": random.choice(USER_AGENTS)})
        
        try:
            # Navigate to the team page
            logger.info("Navigating to Manchester United team page")
            page.goto(BASE_URL + TEAM_PAGE, wait_until="networkidle")
            
            # Wait for content to load
            time.sleep(random.uniform(3, 7))
            
            # Find all player links in the squad table
            player_links = page.query_selector_all("a[data-tooltip-title]")
            
            for link in player_links:
                try:
                    player_name = link.get_attribute("data-tooltip-title")
                    player_id = link.get_attribute("href").split("/")[-2]
                    
                    if player_name and player_id:
                        players.append({
                            "name": player_name,
                            "id": player_id
                        })
                        
                        # Log progress every 10 players
                        if len(players) % 10 == 0:
                            logger.info(f"Scraped {len(players)} players so far")
                            
                except Exception as e:
                    logger.error(f"Error parsing player link: {e}")
                    continue
            
            logger.info(f"Successfully scraped {len(players)} players")
            
        except Exception as e:
            logger.error(f"Error during scraping: {e}")
            
        finally:
            browser.close()
    
    return players

def save_player_index(players: List[Dict[str, str]]) -> None:
    """
    Saves the player index to a JSON file with checkpointing.
    """
    try:
        # Create checkpoints directory if it doesn't exist
        import os
        os.makedirs(os.path.dirname(PLAYER_INDEX_FILE), exist_ok=True)
        
        with open(PLAYER_INDEX_FILE, "w") as f:
            json.dump(players, f, indent=2)
        
        logger.info(f"Player index saved to {PLAYER_INDEX_FILE}")
        
    except Exception as e:
        logger.error(f"Error saving player index: {e}")

def main() -> None:
    """
    Main function to run the scraper.
    """
    logger.info("Starting Manchester United player index scraping")
    
    # Scrape player data
    players = scrape_player_index()
    
    # Save to checkpoint file
    save_player_index(players)
    
    logger.info("Scraping completed successfully")

if __name__ == "__main__":
    main()