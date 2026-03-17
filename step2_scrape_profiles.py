import json
import requests
from bs4 import BeautifulSoup
import concurrent.futures
import csv
import os
import time
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("SCRAPE_DO_TOKEN")
SCRAPE_DO_URL = "http://api.scrape.do"
INPUT_FILE = "data_boston.json"
OUTPUT_FILE = "lawyers_profiles_boston.jsonl"
MAX_WORKERS = 5 # Depending on scrape.do concurrency limits

def parse_profile(html, url):
    soup = BeautifulSoup(html, 'html.parser')
    data = {"url": url}
    
    # 1. Name
    name_tag = soup.find('h1', id='lawyer-name') or soup.find('h1')
    data['name'] = name_tag.text.strip() if name_tag else ""
    
    # 2. Description
    desc_tag = soup.find('h2', id='lawyer-firm') or soup.find('h2')
    if desc_tag:
        data['description'] = desc_tag.text.strip()
    else:
        # Fallback to meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        data['description'] = meta_desc['content'].strip() if meta_desc else ""
        
    # 3. Phone Number
    # Try the ahref tel: approach first
    phone = ""
    phone_tag = soup.find('a', href=lambda x: x and x.startswith('tel:'))
    if phone_tag:
        phone = phone_tag.text.strip()
    else:
        for a in soup.find_all('a'):
            if a.get('href') and ('tel:' in a['href']):
                phone = a.text.strip()
                break
    data['phone'] = phone.replace('\n', '').strip() if phone else ""
    
    # 4. Social Links (Website, LinkedIn, Twitter, etc.)
    social_links = {}
    social_ul = soup.find('ul', class_='social_links')
    if social_ul:
        for li in social_ul.find_all('li', class_='sm-container'):
            a_tag = li.find('a')
            if a_tag and a_tag.get('href'):
                name_span = li.find('span', class_='sm-name')
                if name_span:
                    platform = name_span.text.strip()
                    social_links[platform] = a_tag['href']
    data['social_links'] = social_links
    
    # 5. Website URL
    website = social_links.get('Website', '')
    if not website:
        for a in soup.find_all('a', href=True):
            if a.text and 'Website' in a.text:
                website = a['href']
                break
        if not website:
            # Check worksFor in JSON-LD
            for script in soup.find_all('script', type='application/ld+json'):
                try:
                    ld = json.loads(script.string)
                    if isinstance(ld, dict) and '@graph' in ld:
                        for item in ld['@graph']:
                            if item.get('@type') == 'LegalService' and 'url' in item:
                                website = item['url']
                                break
                except Exception:
                    pass
    data['website'] = website

    # 6. Practice Areas
    pa_list = []
    pa_div = soup.find(id='lawyer-practice-areas') or soup.find(class_='practice-areas')
    if pa_div:
        for li in pa_div.find_all('li'):
            text = li.text.strip().replace('\n', ' ')
            text = ' '.join(text.split())
            if text:
                pa_list.append(text)
    if not pa_list:
        pa_heading = soup.find(lambda t: t.name in ['h2', 'h3'] and 'Practice Areas' in t.text)
        if pa_heading:
            nx = pa_heading.find_next_sibling()
            count = 0
            while nx and count < 5:
                if nx.name == 'ul':
                    pa_list = [' '.join(li.text.split()) for li in nx.find_all('li') if li.text.strip()]
                    break
                nx = nx.find_next_sibling()
                count += 1
    data['practice_areas'] = list(dict.fromkeys(pa_list)) 
    
    # 7. Licensing Information
    lic_p = soup.find(id='licensed_since')
    if lic_p:
        data['license'] = ' '.join(lic_p.text.split())
    else:
        lic_div = soup.find(lambda t: t.name in ['div', 'p'] and 'Licensed in' in t.text)
        data['license'] = ' '.join(lic_div.text.split()) if lic_div else ""
        
    # 8. Education
    edu_list = []
    edu_heading = soup.find(lambda t: t.name in ['h2', 'h3'] and 'Education' in t.text)
    if edu_heading:
        nx = edu_heading.find_next_sibling()
        count = 0
        while nx and count < 3:
            if nx.name == 'ul':
                edu_list = [' '.join(li.text.split()) for li in nx.find_all('li') if li.text.strip()]
                break
            nx = nx.find_next_sibling()
            count += 1
    if not edu_list:
        edu_div = soup.find(id='education')
        if edu_div:
            edu_list = [' '.join(line.split()) for line in edu_div.text.split('\n') if line.strip() and 'Education' not in line]
    data['education'] = edu_list
    
    # 9. Languages
    lang_list = []
    lang_heading = soup.find(lambda t: t.name in ['h2', 'h3'] and 'Languages' in t.text)
    if lang_heading:
        nx = lang_heading.find_next_sibling()
        count = 0
        while nx and count < 3:
            if nx.name == 'ul':
                lang_list = [' '.join(li.text.split()) for li in nx.find_all('li') if li.text.strip()]
                break
            nx = nx.find_next_sibling()
            count += 1
    if not lang_list:
        lang_div = soup.find(id='languages')
        if lang_div:
            lang_list = [' '.join(line.split()) for line in lang_div.text.split('\n') if line.strip() and "Languages" not in line]
    data['languages'] = lang_list
    
    # 10. Address
    addr = ""
    for script in soup.find_all('script', type='application/ld+json'):
        try:
            ld = json.loads(script.string)
            if isinstance(ld, dict) and '@graph' in ld:
                for item in ld['@graph']:
                    if item.get('@type') == 'LegalService' and 'address' in item:
                        a = item['address']
                        addr = f"{a.get('streetAddress', '')}, {a.get('addressLocality', '')}, {a.get('addressRegion', '')} {a.get('postalCode', '')}".strip()
                        break
        except Exception:
            pass
    if not addr:
        loc_div = soup.find('div', class_='location') or soup.find(id='location')
        if loc_div:
            addr = ' '.join(loc_div.text.split())
    data['address'] = addr
    
    # 11. About Section
    about = ""
    about_div = soup.find(id='lawyer-about') or soup.find(id='about')
    if about_div:
        about = about_div.text.strip()
    else:
        about_h2 = soup.find('h2', string=lambda x: x and ('About' in x or 'Biography' in x))
        if about_h2:
             sib = about_h2.find_next_sibling()
             about_text = []
             while sib and sib.name not in ['h2', 'h3', 'section']:
                 about_text.append(sib.text.strip())
                 sib = sib.find_next_sibling()
             about = '\n'.join(about_text).strip()
    data['about'] = about

    # 12. Achievements
    ach = []
    ach_heading = soup.find(lambda t: t.name in ['h2', 'h3'] and ('Achievements' in t.text or 'Honors' in t.text))
    if ach_heading:
        nx = ach_heading.find_next_sibling()
        count = 0
        while nx and count < 3:
            if nx.name == 'ul':
                ach = [' '.join(li.text.split()) for li in nx.find_all('li') if li.text.strip()]
                break
            nx = nx.find_next_sibling()
            count += 1
    if not ach:
        ach_div = soup.find(id='honors') or soup.find(id='achievements')
        if ach_div:
            ach = [' '.join(line.split()) for line in ach_div.text.split('\n') if line.strip() and 'Honors' not in line and 'Achievements' not in line]
    data['achievements'] = list(dict.fromkeys(ach))
    
    return data

def scrape_url(url):
    retries = 3
    for attempt in range(retries):
        try:
            # We use scrape.do wrapper or just parameters
            params = {'token': TOKEN, 'url': url}
            # Super Lawyers might block without proper user-agent headers if scrape.do isn't fully residential, 
            # but usually scrape.do handles it natively when simply requested.
            # If need super_headers=true: e.g. params['super_headers'] = 'true' (Optional, wait and see)
            response = requests.get(SCRAPE_DO_URL, params=params, timeout=60)
            if response.status_code == 200:
                html = response.text
                return parse_profile(html, url)
            else:
                print(f"[Attempt {attempt+1}] Failed to fetch {url}. Status: {response.status_code}")
                time.sleep(2)
        except Exception as e:
            print(f"[Attempt {attempt+1}] Error fetching {url}: {e}")
            time.sleep(2)
    return None

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Input file {INPUT_FILE} not found.")
        return
        
    with open(INPUT_FILE, 'r') as f:
        urls = json.load(f)
        
    print(f"Loaded {len(urls)} URLs to scrape.")
    
    scraped_urls = set()
    if os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line)
                    if 'url' in data:
                        scraped_urls.add(data['url'])
                except:
                    pass
    
    urls_to_scrape = [u for u in urls if u not in scraped_urls]
    print(f"Skipping {len(scraped_urls)} already scraped URLs. {len(urls_to_scrape)} remaining.")
    
    if not urls_to_scrape:
        print("All URLs have been scraped.")
        return
        
    with open(OUTPUT_FILE, 'a', encoding='utf-8') as outfile:
        # Use a reasonable number of threads to not exhaust API queue lengths
        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            future_to_url = {executor.submit(scrape_url, url): url for url in urls_to_scrape}
            
            for index, future in enumerate(concurrent.futures.as_completed(future_to_url)):
                url = future_to_url[future]
                try:
                    data = future.result()
                    if data:
                        outfile.write(json.dumps(data) + '\n')
                        outfile.flush()
                        print(f"[{index+1}/{len(urls_to_scrape)}] Successfully scraped: {data.get('name', 'Unknown')}")
                    else:
                        print(f"[{index+1}/{len(urls_to_scrape)}] Failed to scrape: {url}")
                except Exception as exc:
                    print(f"[{index+1}/{len(urls_to_scrape)}] {url} generated an exception: {exc}")

if __name__ == '__main__':
    main()
