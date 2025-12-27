import requests
from bs4 import BeautifulSoup
import json
from datetime import datetime
import time

class JobScraper:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        self.jobs = []
    
    def scrape_indeed(self, keyword='software engineer', location='Canada', pages=3):
        """Scrape Indeed.ca for job postings"""
        print(f"🔍 Scraping Indeed for '{keyword}' in {location}...")
        
        base_url = "https://ca.indeed.com/jobs"
        
        for page in range(pages):
            try:
                params = {
                    'q': keyword,
                    'l': location,
                    'start': page * 10
                }
                
                response = requests.get(base_url, params=params, headers=self.headers, timeout=10)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                job_cards = soup.find_all('div', class_='job_seen_beacon')
                
                for card in job_cards:
                    try:
                        title = card.find('h2', class_='jobTitle')
                        company = card.find('span', class_='companyName')
                        location_elem = card.find('div', class_='companyLocation')
                        salary = card.find('span', class_='salary-snippet')
                        job_link = card.find('a', class_='jcs-ExactMatch')
                        
                        if title and company and job_link:
                            job_obj = {
                                'job_id': job_link.get('data-jk', ''),
                                'title': title.get_text(strip=True),
                                'company': company.get_text(strip=True),
                                'location': location_elem.get_text(strip=True) if location_elem else 'Canada',
                                'salary': salary.get_text(strip=True) if salary else 'Not specified',
                                'salary_min': None,
                                'salary_max': None,
                                'url': f"https://ca.indeed.com/viewjob?jk={job_link.get('data-jk')}",
                                'posted_date': datetime.now().isoformat(),
                                'source': 'indeed.ca'
                            }
                            
                            # Parse salary if available
                            if job_obj['salary'] != 'Not specified':
                                try:
                                    salary_text = job_obj['salary'].replace('$', '').replace(',', '')
                                    if '-' in salary_text:
                                        parts = salary_text.split('-')
                                        job_obj['salary_min'] = int(float(parts[0].strip()))
                                        job_obj['salary_max'] = int(float(parts[1].strip()))
                                except:
                                    pass
                            
                            self.jobs.append(job_obj)
                    except Exception as e:
                        print(f"⚠️ Error parsing job card: {e}")
                        continue
                
                print(f"✅ Page {page + 1}: Found {len(job_cards)} jobs")
                time.sleep(2)  # Be respectful to servers
                
            except Exception as e:
                print(f"❌ Error scraping page {page + 1}: {e}")
                continue
        
        return self.jobs
    
    def scrape_linkedin_jobs(self, keyword='software engineer', location='Canada'):
        """Alternative: Use LinkedIn Jobs API (requires setup)"""
        print(f"📌 LinkedIn scraping requires authentication. Using Indeed for now.")
        return []
    
    def get_jobs(self):
        """Return scraped jobs"""
        return self.jobs
    
    def save_to_json(self, filename='jobs.json'):
        """Save jobs to JSON file"""
        with open(filename, 'w') as f:
            json.dump(self.jobs, f, indent=2)
        print(f"✅ Saved {len(self.jobs)} jobs to {filename}")

# Example usage
if __name__ == '__main__':
    scraper = JobScraper()
    jobs = scraper.scrape_indeed(keyword='software engineer', location='Toronto, ON', pages=2)
    print(f"\n📊 Total jobs scraped: {len(jobs)}")
    scraper.save_to_json()
 
