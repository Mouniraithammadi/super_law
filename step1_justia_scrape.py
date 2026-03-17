import requests
import json
import time
from bs4 import BeautifulSoup
import os
from dotenv import load_dotenv

load_dotenv()

def extract_lawyer_data(card):
    name_elem = card.select_one('strong.name a')
    if not name_elem:
        name_elem = card.select_one('strong.name')
        
    name = name_elem.get_text(strip=True) if name_elem else "N/A"
    
    phone_elem = card.select_one('strong.phone a')
    if not phone_elem:
        phone_elem = card.find('a', href=lambda x: x and x.startswith('tel:'))
    phone = phone_elem.get_text(strip=True) if phone_elem else "N/A"
    
    profile_elem = card.select_one('strong.name a')
    profile_url = profile_elem['href'] if profile_elem else "N/A"
    
    website_elem = card.find('a', attrs={'aria-label': lambda L: L and 'Website' in L})
    website = website_elem['href'] if website_elem else "N/A"
    
    return {
        "name": name,
        "phone": phone,
        "profile_url": profile_url,
        "website": website
    }

def scrape_page(url, token):
    print(f"Scraping: {url}")
    scrape_do_url = "http://api.scrape.do"
    params = {
        "token": token,
        "url": url,
        "customHeaders": "true"
    }

    # using the same headers as the curl request provided by user
    headers = {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "accept-language": "en-US,en;q=0.9",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
        "referer": "https://www.google.com/"
    }

    try:
        response = requests.get(scrape_do_url, headers=headers, params=params, timeout=60)
        if response.status_code != 200:
            print(f"Failed status code {response.status_code}")
            return None, None
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return None, None
        
    soup = BeautifulSoup(response.text, 'html.parser')
    cards = soup.select('.jld-card')
    
    data = []
    for card in cards:
        info = extract_lawyer_data(card)
        if info["name"] != "N/A":
            data.append(info)
            
    next_btn = soup.select_one('#pagination > span.next > a')
    next_url = next_btn['href'] if next_btn and 'href' in next_btn.attrs else None
    if next_url:
        if not next_url.startswith('http'):
            next_url = "https://www.justia.com" + next_url
            
    return data, next_url

def main():
    token = os.getenv("SCRAPE_DO_TOKEN")
    base_url = "https://www.justia.com/lawyers/business-law/new-york"
    jsonl_file_path = "justia_lawyers.jsonl"
    
    if os.path.exists(jsonl_file_path):
        os.remove(jsonl_file_path) # Restart fresh for testing
    
    url = base_url
    page_count = 1
    total_lawyers = 0
    max_pages = 500
    
    with open(jsonl_file_path, mode='a', encoding='utf-8') as f:
        while url and page_count <= max_pages:
            print(f"Processing page {page_count}...")
            data, next_url = scrape_page(url, token)
            
            if data is None:
                print("Failed to scrape page or reached the end. Stopping.")
                break
                
            for lawyer in data:
                f.write(json.dumps(lawyer) + '\n')
            f.flush()
            
            total_lawyers += len(data)
            print(f"Saved {len(data)} lawyers from page {page_count}. Total so far: {total_lawyers}")
            
            if next_url:
                url = next_url
                page_count += 1
                time.sleep(1)
            else:
                url = None
                print("No next button found. Finished.")

if __name__ == "__main__":
    main()
