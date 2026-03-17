import json
import re
import requests
from bs4 import BeautifulSoup
import urllib3

# Suppress insecure request warnings if verify=False is used
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

EMAIL_REGEX = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'

def extract_emails_from_url(url):
    """Fetches a website, extracts all text, and uses regex to find email addresses."""
    if not url:
        return []
    
    # Ensure the URL has a scheme
    if not url.startswith('http'):
        url = 'https://' + url
        
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36'
        }
        # Fetch the webpage
        response = requests.get(url, headers=headers, timeout=15, verify=False)
        
        if response.status_code != 200:
            return []
            
        # Parse the HTML 
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Get all text from the HTML with a space separator
        text = soup.get_text(separator=' ')
        
        # Find all emails in the text using regex
        emails = set(re.findall(EMAIL_REGEX, text))
        
        # Optionally, check mailto links which might not appear in visible text
        for a in soup.find_all('a', href=True):
            if a['href'].startswith('mailto:'):
                email = a['href'].replace('mailto:', '').split('?')[0].strip()
                if re.match(EMAIL_REGEX, email):
                    emails.add(email)
                    
        return list(emails)
    except Exception as e:
        print(f"Failed to fetch {url}: {e}")
        return []

def main():
    input_file = "lawyers_profiles_boston.jsonl"
    output_file = "lawyers_emails_boston.jsonl"
    
    print(f"Reading {input_file} and extracting emails from websites...")
    
    with open(input_file, 'r', encoding='utf-8') as infile, \
         open(output_file, 'w', encoding='utf-8') as outfile:
         
        for line in infile:
            if not line.strip():
                continue
                
            data = json.loads(line)
            website = data.get('website')
            
            emails = []
            if website and website != "":
                print(f"Fetching {website} for {data.get('name')}...")
                emails = extract_emails_from_url(website)
                if emails:
                    print(f" -> Found emails: {emails}")
                    # Save the extracted emails to the data dictionary
                    data['emails'] = emails
                    
                    # Write updated data to the new JSONL file
                    outfile.write(json.dumps(data) + '\n')
                else:
                    print(" -> No emails found or failed to fetch.")
            
            
            
    print(f"Finished processing. Results saved to {output_file}")

if __name__ == "__main__":
    main()
    # print(extract_emails_from_url("https://www.sadis.com"))
