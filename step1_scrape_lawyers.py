import requests
from bs4 import BeautifulSoup
import csv
import time
import os
from dotenv import load_dotenv

load_dotenv()

def main():
    # Base URL for the first page
    base_url = "https://attorneys.superlawyers.com/business-and-corporate/massachusetts/boston/"
    
    # CSV file to save the lawyer URLs
    jsonl_file_path = "boston_lawyers_urls.jsonl"
    
    # Headers based on the curl request provided to avoid 403
    headers = {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "accept-language": "en-US,en;q=0.9",
        "cookie": "cludo_referrer_url_title=Best New York, NY Business & Corporate Attorneys | Super Lawyers; at_check=true; mbox=session#6e9794b2548d402bb3dd4d77913d4171#1773590576; AMCVS_5C64123F5245AF950A490D45%40AdobeOrg=1; AWSALBTG=MK/605gJlfzaT9B72Y6PrwzjG9Cn6rAc97S9QMM6DSAub60j/wUrwqzKRA69qbw2sOWUnSHnrBqHLENMSoWeYXTjw1u8uHSKxPnL7XTBMI4tzBY+g3m78zMOfLrWNoWoHlvLNyC8awzTf9IlOH04a+fMA9Dt/ihCxSxeH61GCYqH; AWSALBTGCORS=MK/605gJlfzaT9B72Y6PrwzjG9Cn6rAc97S9QMM6DSAub60j/wUrwqzKRA69qbw2sOWUnSHnrBqHLENMSoWeYXTjw1u8uHSKxPnL7XTBMI4tzBY+g3m78zMOfLrWNoWoHlvLNyC8awzTf9IlOH04a+fMA9Dt/ihCxSxeH61GCYqH; my_sl_session=vk4bd0jhh66hcjd451l8r7cu4ppsflr5; sl_userid=-1; user_location=eyJjaXR5IjoiTmV3IFlvcmsiLCJyZWdpb24iOiJOZXcgWW9yayIsInJlZ2lvbkNvZGUiOiJOWSIsImxhdGl0dWRlIjoiNDAuNzYxNDkzIiwibG9uZ2l0dWRlIjoiLTczLjk4MTQzMSJ9; __cf_bm=vGEPi0MW0TC8mYPt.XmnWssOX_nv.EkWq48jMqlsjF8-1773589673.816798-1.0.1.1-xxilVu_1A59or39_955js6mPaykHmKCCqgNgiOX5GRUxnqDTGTe3odXdWnfrfuLB.5Kbgd9U7wmWAdcXPpujSJWSubCszPYsBvPSPux_bz6j858r_UZUksoa2mFkyMDF; AMCV_5C64123F5245AF950A490D45%40AdobeOrg=179643557%7CMCIDTS%7C20528%7CMCMID%7C61151700566395644179050734781894772909%7CMCOPTOUT-1773597306s%7CNONE%7CvVersion%7C5.5.0; fl_last_page_view_id=9dcca8c5778ed8ed",
        "if-modified-since": "Sun, 15 Mar 2026 15:41:32 GMT",
        "priority": "u=0, i",
        "sec-ch-ua": "\"Not:A-Brand\";v=\"99\", \"Brave\";v=\"145\", \"Chromium\";v=\"145\"",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": "\"Windows\"",
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "none",
        "sec-fetch-user": "?1",
        "sec-gpc": "1",
        "upgrade-insecure-requests": "1",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36",
        "referer": "https://attorneys.superlawyers.com/"
    }

    start_page = 1
    # Adjust this maximum number of pages as needed
    max_pages = 500 
    
    # Check if the CSV file already exists so we can write the header row if it's new
    file_exists = os.path.isfile(jsonl_file_path)
    
    # Open CSV file in append mode. This saves progress immediately and adds new URLs to it.
    with open(jsonl_file_path, mode='a', newline='', encoding='utf-8') as f:
        for page in range(start_page, start_page + max_pages):
            if page == 1:
                url = base_url
            else:
                url = f"{base_url}?page={page}"
                
            print(f"Scraping page {page}: {url}...")
            
            # Make request via scrape.do API
            scrape_do_url = "http://api.scrape.do"
            params = {
                "token": os.getenv("SCRAPE_DO_TOKEN"),
                "url": url
            }
            
            try:
                # We don't need to pass all the browser headers anymore since scrape.do handles it,
                # but you can still pass them via customHeaders if necessary. For now, scrape.do's default
                # rotating residential proxies and browser headers should bypass the 403.
                response = requests.get(scrape_do_url, params=params, timeout=60)
            except Exception as e:
                print(f"Error fetching page {page}: {e}")
                break
                
            # If the response isn't successful, stop the loop
            if response.status_code != 200:
                print(f"Failed to fetch page {page}. Status code: {response.status_code}")
                # Print response text to see the error from scrape.do
                print(response.text)
                if response.status_code == 404:
                    print("Reached the final page.")
                break
                
            # Parse the HTML using BeautifulSoup
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find all <a> tags with an href attribute
            a_tags = soup.find_all('a', href=True)
            page_urls = set()
            
            for a in a_tags:
                href = a['href']
                # Check if it's a lawyer profile link based on your URL example
                if 'profiles.superlawyers.com' in href and '/lawyer/' in href:
                    page_urls.add(href)
            
            # If no lawyer URLs were found, assume we have hit the last page and stop
            if not page_urls or len(page_urls)<=10:
                print(f"No lawyer URLs found on page {page}. Stopping.")
                break
                
            # Write each unique URL to the CSV
            for lawyer_url in page_urls:
                f.write(lawyer_url + '\n')
                
            # Flush the file buffer to ensure data is written to disk immediately
            f.flush() 
            
            print(f"Saved {len(page_urls)} unique lawyer URLs from page {page}.")
            
            # Sleep to prevent getting blocked by the server
            time.sleep(2)

    print("Scraping finished.")

if __name__ == "__main__":
    main()
