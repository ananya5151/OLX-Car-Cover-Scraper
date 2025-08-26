import requests
from bs4 import BeautifulSoup
import json
import csv
import time
from urllib.parse import urljoin, quote
import os
import random
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import cloudscraper
import sys

class AdvancedOLXScraper:
    def __init__(self):
        self.base_url = "https://www.olx.in"
        self.search_term = "car cover"
        self.search_url = f"https://www.olx.in/items/q-{quote(self.search_term.replace(' ', '-'))}"
        
        # Multiple user agents for rotation
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0',
        ]
        
        self.results = []
        self.session = None
        self.scraper = None
        
    def _get_headers(self):
        """Generate realistic headers"""
        return {
            'User-Agent': random.choice(self.user_agents),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'en-US,en;q=0.9,hi;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
            'sec-ch-ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"'
        }

    def init_cloudscraper(self):
        """Initialize cloudscraper for bypassing Cloudflare"""
        try:
            import cloudscraper
            print("Using cloudscraper to bypass anti-bot measures...")
            self.scraper = cloudscraper.create_scraper(
                browser={
                    'browser': 'chrome',
                    'platform': 'windows',
                    'mobile': False
                }
            )
            return True
        except ImportError:
            print("Cloudscraper not available. Install with: pip install cloudscraper")
            return False

    def init_selenium(self):
        """Initialize Selenium WebDriver as fallback"""
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            
            print("Initializing Selenium WebDriver...")
            
            chrome_options = Options()
            chrome_options.add_argument('--headless')  # Run in background
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument(f'--user-agent={random.choice(self.user_agents)}')
            
            self.driver = webdriver.Chrome(options=chrome_options)
            return True
            
        except ImportError:
            print("Selenium not available. Install with: pip install selenium")
            print("Also need to download ChromeDriver from: https://chromedriver.chromium.org/")
            return False
        except Exception as e:
            print(f"Selenium initialization failed: {e}")
            return False

    def fetch_with_requests(self, url, timeout=30):
        """Try with regular requests session"""
        print(f"Trying with requests session...")
        
        if not self.session:
            self.session = requests.Session()
            
            # Set up retry strategy
            try:
                retry_strategy = Retry(
                    total=3,
                    status_forcelist=[429, 500, 502, 503, 504],
                    allowed_methods=["HEAD", "GET", "OPTIONS"],
                    backoff_factor=2
                )
            except TypeError:
                retry_strategy = Retry(
                    total=3,
                    status_forcelist=[429, 500, 502, 503, 504],
                    backoff_factor=2
                )
            
            adapter = HTTPAdapter(max_retries=retry_strategy)
            self.session.mount("http://", adapter)
            self.session.mount("https://", adapter)
        
        try:
            response = self.session.get(url, headers=self._get_headers(), timeout=timeout)
            if response.status_code == 200:
                return response
        except Exception as e:
            print(f"Requests failed: {e}")
        
        return None

    def fetch_with_cloudscraper(self, url):
        """Try with cloudscraper"""
        if not self.scraper and not self.init_cloudscraper():
            return None
            
        print(f"Trying with cloudscraper...")
        try:
            response = self.scraper.get(url, timeout=30)
            if response.status_code == 200:
                return response
        except Exception as e:
            print(f"Cloudscraper failed: {e}")
        
        return None

    def fetch_with_selenium(self, url):
        """Try with Selenium"""
        if not hasattr(self, 'driver') and not self.init_selenium():
            return None
            
        print(f"Trying with Selenium...")
        try:
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.webdriver.common.by import By
            
            self.driver.get(url)
            
            # Wait for page to load
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Additional wait for dynamic content
            time.sleep(5)
            
            html = self.driver.page_source
            
            # Create a mock response object
            class MockResponse:
                def __init__(self, content):
                    self.content = content.encode('utf-8')
                    self.text = content
                    self.status_code = 200
            
            return MockResponse(html)
            
        except Exception as e:
            print(f"Selenium failed: {e}")
        
        return None

    def fetch_page(self, url):
        """Try multiple methods to fetch a page"""
        print(f"\n--- Attempting to fetch: {url} ---")
        
        methods = [
            self.fetch_with_requests,
            self.fetch_with_cloudscraper,
            self.fetch_with_selenium
        ]
        
        for i, method in enumerate(methods, 1):
            try:
                print(f"Method {i}/3: {method.__name__}")
                response = method(url)
                
                if response and response.status_code == 200:
                    print(f"✓ Success with {method.__name__}")
                    return response
                    
            except Exception as e:
                print(f"✗ {method.__name__} failed: {e}")
            
            # Wait between attempts
            if i < len(methods):
                wait_time = random.uniform(3, 8)
                print(f"Waiting {wait_time:.1f}s before next method...")
                time.sleep(wait_time)
        
        print("✗ All methods failed")
        return None

    def parse_listing(self, element):
        """Enhanced parsing for OLX listings"""
        try:
            listing_data = {}
            
            # Try multiple approaches to extract title
            title_selectors = [
                'span[data-aut-id="itemTitle"]',
                '.EIR5N span',
                'h3',
                '.title',
                'a[title]'
            ]
            
            title = "N/A"
            for selector in title_selectors:
                title_elem = element.select_one(selector)
                if title_elem:
                    title = title_elem.get_text(strip=True) or title_elem.get('title', 'N/A')
                    if title != "N/A":
                        break
            
            # Try multiple approaches to extract price
            price_selectors = [
                'span[data-aut-id="itemPrice"]',
                '.notranslate',
                '.price',
                '[class*="price" i]'
            ]
            
            price = "N/A"
            for selector in price_selectors:
                price_elem = element.select_one(selector)
                if price_elem:
                    price_text = price_elem.get_text(strip=True)
                    if '₹' in price_text or 'rs' in price_text.lower():
                        price = price_text
                        break
            
            # Try multiple approaches to extract location
            location_selectors = [
                'span[data-aut-id="item-location"]',
                '.location',
                '[class*="location" i]'
            ]
            
            location = "N/A"
            for selector in location_selectors:
                location_elem = element.select_one(selector)
                if location_elem:
                    location = location_elem.get_text(strip=True)
                    if location != "N/A":
                        break
            
            # Extract link
            link_elem = element.find('a', href=True)
            link = urljoin(self.base_url, link_elem['href']) if link_elem else "N/A"
            
            # Extract image
            img_elem = element.find('img')
            image_url = img_elem.get('src') or img_elem.get('data-src') if img_elem else "N/A"
            
            # Only return if we found a meaningful title
            if title != "N/A" and len(title) > 3:
                return {
                    'title': title,
                    'price': price,
                    'location': location,
                    'link': link,
                    'image_url': image_url,
                    'date_posted': "N/A"
                }
                
        except Exception as e:
            print(f"Error parsing listing: {e}")
        
        return None

    def extract_all_listings(self, soup):
        """Try multiple strategies to extract listings"""
        print("Extracting listings from page...")
        
        # Multiple selector strategies
        strategies = [
            # Strategy 1: Data attributes
            {'name': 'data-aut-id itemBox', 'selector': '[data-aut-id="itemBox"]'},
            
            # Strategy 2: Common class names
            {'name': 'EIR5N class', 'selector': '.EIR5N'},
            {'name': '_1DNjI class', 'selector': '._1DNjI'},
            
            # Strategy 3: List items
            {'name': 'li itemBox', 'selector': 'li[data-aut-id="itemBox"]'},
            
            # Strategy 4: Generic approach - find all links with titles
            {'name': 'links with car/cover', 'selector': 'a[href*="item"]'},
        ]
        
        all_listings = []
        
        for strategy in strategies:
            try:
                elements = soup.select(strategy['selector'])
                print(f"Strategy '{strategy['name']}': Found {len(elements)} elements")
                
                if elements:
                    for element in elements:
                        parsed = self.parse_listing(element)
                        if parsed:
                            # Filter for car cover related items
                            title_lower = parsed['title'].lower()
                            if any(keyword in title_lower for keyword in ['car', 'cover', 'auto', 'vehicle']):
                                all_listings.append(parsed)
                    
                    if all_listings:
                        print(f"✓ Found {len(all_listings)} relevant listings with strategy: {strategy['name']}")
                        break
                        
            except Exception as e:
                print(f"Strategy '{strategy['name']}' failed: {e}")
                continue
        
        # Fallback: Manual text search
        if not all_listings:
            print("Fallback: Searching for 'car cover' in all text...")
            all_text = soup.get_text()
            if 'car cover' in all_text.lower():
                print("Found 'car cover' mentions in page content")
                # Look for any links that might be relevant
                links = soup.find_all('a', href=True)
                for link in links:
                    text = link.get_text().lower()
                    if 'car' in text and ('cover' in text or 'protection' in text):
                        listing = {
                            'title': link.get_text(strip=True),
                            'price': 'N/A',
                            'location': 'N/A',
                            'link': urljoin(self.base_url, link['href']),
                            'image_url': 'N/A',
                            'date_posted': 'N/A'
                        }
                        all_listings.append(listing)
        
        return all_listings

    def search_car_covers(self, max_pages=3):
        """Main search function"""
        print(f"=== Starting Real OLX Scraping for '{self.search_term}' ===")
        print(f"Search URL: {self.search_url}")
        
        for page_num in range(1, max_pages + 1):
            try:
                # Construct page URL
                if page_num == 1:
                    page_url = self.search_url
                else:
                    page_url = f"{self.search_url}?page={page_num}"
                
                print(f"\n=== PAGE {page_num} ===")
                
                # Fetch the page
                response = self.fetch_page(page_url)
                
                if not response:
                    print(f"Failed to fetch page {page_num}")
                    continue
                
                # Save raw HTML for debugging
                html_filename = f'olx_page_{page_num}_debug.html'
                with open(html_filename, 'w', encoding='utf-8', errors='ignore') as f:
                    f.write(response.text)
                print(f"Saved raw HTML: {html_filename}")
                
                # Parse the page
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Extract listings
                page_listings = self.extract_all_listings(soup)
                
                if page_listings:
                    print(f"✓ Extracted {len(page_listings)} listings from page {page_num}")
                    self.results.extend(page_listings)
                    
                    # Show first few titles
                    for i, listing in enumerate(page_listings[:3]):
                        print(f"  {i+1}. {listing['title'][:60]}...")
                else:
                    print(f"No listings found on page {page_num}")
                
                # Wait between pages
                wait_time = random.uniform(5, 12)
                print(f"Waiting {wait_time:.1f}s before next page...")
                time.sleep(wait_time)
                
            except Exception as e:
                print(f"Error processing page {page_num}: {e}")
                continue
        
        print(f"\n=== SCRAPING COMPLETE ===")
        print(f"Total listings found: {len(self.results)}")
        
        # Remove duplicates
        unique_results = []
        seen_titles = set()
        for result in self.results:
            if result['title'] not in seen_titles:
                unique_results.append(result)
                seen_titles.add(result['title'])
        
        self.results = unique_results
        print(f"After removing duplicates: {len(self.results)}")

    def save_to_json(self, filename="olx_car_covers_real.json"):
        """Save results to JSON file"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        print(f"Results saved to {filename}")

    def save_to_csv(self, filename="olx_car_covers_real.csv"):
        """Save results to CSV file"""
        if not self.results:
            print("No results to save to CSV")
            return

        fieldnames = ['title', 'price', 'location', 'link', 'image_url', 'date_posted']
        
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(self.results)
        print(f"Results saved to {filename}")

    def print_summary(self):
        """Print detailed summary"""
        if not self.results:
            print("No results to summarize")
            return

        print(f"\n=== DETAILED SUMMARY ===")
        print(f"Total unique listings: {len(self.results)}")
        
        # Price analysis
        prices = [r['price'] for r in self.results if r['price'] != 'N/A']
        if prices:
            print(f"Listings with prices: {len(prices)}")
        
        # Location analysis  
        locations = [r['location'] for r in self.results if r['location'] != 'N/A']
        if locations:
            unique_locations = list(set(locations))
            print(f"Unique locations: {len(unique_locations)}")
        
        print(f"\n=== ALL LISTINGS ===")
        for i, listing in enumerate(self.results, 1):
            print(f"\n{i}. {listing['title']}")
            print(f"   Price: {listing['price']}")
            print(f"   Location: {listing['location']}")
            print(f"   Link: {listing['link']}")

    def cleanup(self):
        """Clean up resources"""
        if hasattr(self, 'driver'):
            try:
                self.driver.quit()
                print("WebDriver closed")
            except:
                pass

def install_requirements():
    """Install additional packages that might help"""
    packages = ['cloudscraper', 'selenium']
    
    for package in packages:
        try:
            __import__(package)
            print(f"✓ {package} is available")
        except ImportError:
            print(f"✗ {package} not found")
            try:
                import subprocess
                import sys
                print(f"Installing {package}...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", package])
                print(f"✓ {package} installed successfully")
            except:
                print(f"✗ Failed to install {package}")

def main():
    """Enhanced main function"""
    print("=== Advanced OLX Car Cover Scraper ===")
    print("This version uses multiple techniques to bypass anti-bot measures")
    
    # Check and install requirements
    print("\n--- Checking Requirements ---")
    install_requirements()
    
    scraper = AdvancedOLXScraper()
    
    try:
        # Perform the search
        scraper.search_car_covers(max_pages=2)
        
        if scraper.results:
            # Save results
            scraper.save_to_json()
            scraper.save_to_csv()
            scraper.print_summary()
            
            print(f"\n=== SUCCESS! ===")
            print("Real data scraped from OLX!")
            print("Files created:")
            print("1. olx_car_covers_real.json")
            print("2. olx_car_covers_real.csv") 
            print("3. olx_page_*_debug.html (for analysis)")
            
        else:
            print("No real listings found despite trying multiple methods")
            print("This could indicate very strong anti-bot measures")
            
    except KeyboardInterrupt:
        print("\nScript interrupted by user")
    except Exception as e:
        print(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        scraper.cleanup()

if __name__ == "__main__":
    main()