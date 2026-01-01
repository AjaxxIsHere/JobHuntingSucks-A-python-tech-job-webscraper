#!/usr/bin/env python3
import re
import time
import random
import requests
import subprocess
import sys
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth
from database import JobDatabase

# Predefined tech keywords for skill extraction
TECH_KEYWORDS = [
    # Languages
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", ".NET", "Go", "Rust", 
    "Swift", "Kotlin", "PHP", "Ruby", "Scala", "Perl", "R", "Matlab", "Dart", "Elixir",
    "Haskell", "Lua", "Julia", "Shell", "Bash", "PowerShell", "Objective-C", "VBA",
    
    # Frontend
    "React", "Angular", "Vue", "Next.js", "Nuxt.js", "Svelte", "Ember", "Backbone",
    "HTML", "CSS", "SASS", "LESS", "Tailwind", "Bootstrap", "Material UI", "Chakra UI",
    "Redux", "MobX", "Webpack", "Vite", "Babel", "jQuery", "Ajax", "JSP", "Thymeleaf",
    
    # Backend & Frameworks
    "Node.js", "Django", "Flask", "FastAPI", "Spring", "Spring Boot", "Hibernate",
    "Express", "NestJS", "Laravel", "Symfony", "CodeIgniter", "Ruby on Rails", 
    "ASP.NET", "Entity Framework", "GraphQL", "Rest API", "gRPC", "WebSockets",
    
    # Database
    "SQL", "PostgreSQL", "MySQL", "MariaDB", "Oracle", "SQL Server", "SQLite",
    "MongoDB", "Redis", "Cassandra", "Elasticsearch", "DynamoDB", "Firestore",
    "CouchDB", "Neo4j", "Snowflake", "BigQuery", "Redshift", "Supabase", "Firebase",
    
    # Cloud & DevOps
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform", "Ansible", "Jenkins",
    "GitLab CI", "GitHub Actions", "CircleCI", "Travis CI", "Puppet", "Chef", "Nagios",
    "Prometheus", "Grafana", "ELK Stack", "Splunk", "Datadog", "New Relic", "Heroku",
    "DigitalOcean", "Linode", "Vercel", "Netlify", "OpenShift", "CloudFormation",
    
    # Data Science & AI
    "Machine Learning", "AI", "Deep Learning", "Data Science", "Pandas", "NumPy", 
    "SciPy", "Scikit-learn", "TensorFlow", "PyTorch", "Keras", "OpenCV", "NLP",
    "Spark", "Hadoop", "Kafka", "Airflow", "Tableau", "Power BI", "Looker", "Matplotlib",
    "Seaborn", "Plotly", "Jupyter", "Databricks", "MLflow", "Hugging Face", "LLM",
    
    # Mobile
    "React Native", "Flutter", "Ionic", "Xamarin", "Cordova", "Android", "iOS", "SwiftUI",
    
    # Tools & Methodologies
    "Git", "SVN", "Mercurial", "Jira", "Confluence", "Trello", "Asana", "Slack",
    "Agile", "Scrum", "Kanban", "Waterfall", "DevOps", "CI/CD", "TDD", "BDD",
    "Linux", "Unix", "Windows Server", "MacOS", "Security", "Networking", "TCP/IP",
    "HTTP", "HTTPS", "SSL", "TLS", "OAuth", "JWT", "SAML", "LDAP", "Active Directory"
]

class JobScraper:
    def __init__(self):
        self.db = JobDatabase()
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    def extract_skills(self, description):
        """Scan description for keywords."""
        found_skills = set()
        if not description:
            return []
        
        # Normalize description for case-insensitive matching
        desc_lower = description.lower()
        
        for skill in TECH_KEYWORDS:
            # Simple word boundary check to avoid partial matches (e.g., "Go" in "Google")
            # Escaping skill for regex safety
            pattern = r'\b' + re.escape(skill.lower()) + r'\b'
            if re.search(pattern, desc_lower):
                found_skills.add(skill)
                
        return list(found_skills)

    def random_sleep(self, min_seconds=2, max_seconds=5):
        time.sleep(random.uniform(min_seconds, max_seconds))

    def scrape_indeed(self, search_terms=["Software Engineer"], location="United Arab Emirates", max_pages=5):
        for term in search_terms:
            print(f"Starting Indeed scrape for '{term}' in '{location}'...")
            
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False) # Headless=False for better stealth/debugging
                context = browser.new_context(
                    user_agent=self.user_agent,
                    viewport={'width': 1280, 'height': 720}
                )
                page = context.new_page()
                Stealth().apply_stealth_sync(page)

                # Construct URL
                q = term.replace(" ", "+")
                l = location.replace(" ", "+")
                base_url = f"https://ae.indeed.com/jobs?q={q}&l={l}"
                
                for page_num in range(1, max_pages + 1):
                    # Indeed pagination: &start=10 for page 2 (assuming 10 results per page)
                    # Actually start=0 is page 1, start=10 is page 2.
                    start = (page_num - 1) * 10
                    url = base_url if page_num == 1 else f"{base_url}&start={start}"
                    print(f"  -> Scraping page {page_num}: {url}")
                    
                    try:
                        page.goto(url, timeout=60000)
                        self.random_sleep(3, 6)

                        # Handle potential popups (e.g., Google login)
                        try:
                            page.keyboard.press("Escape")
                        except:
                            pass

                        # Get job cards
                        # Indeed selectors change often. Using a broad strategy.
                        # Look for common job card classes
                        job_cards = page.locator(".job_seen_beacon").all()
                        print(f"     Found {len(job_cards)} job cards.")
                        
                        if not job_cards:
                            print("     No jobs found on this page. Stopping pagination for this term.")
                            break

                        for i, card in enumerate(job_cards):
                            try:
                                # Extract basic info from card
                                title_locator = card.locator("h2.jobTitle span").first
                                if not title_locator.is_visible():
                                    title_locator = card.locator("h2.jobTitle").first
                                
                                title = title_locator.inner_text()
                                company = card.locator("[data-testid='company-name']").inner_text()
                                loc = card.locator("[data-testid='text-location']").inner_text()
                                
                                # Click to load details
                                # Indeed loads details in a side pane or new page. 
                                # We need to click the title or the card.
                                title_locator.click()
                                self.random_sleep(2, 4)

                                # Extract description from the side pane
                                # The side pane usually has ID 'jobDescriptionText'
                                # Sometimes it opens a new tab, but usually it's a side pane on desktop
                                desc_locator = page.locator("#jobDescriptionText")
                                
                                # Wait for description to load
                                try:
                                    desc_locator.wait_for(state="visible", timeout=5000)
                                    description = desc_locator.inner_text()
                                except:
                                    # print("Could not load description, skipping.")
                                    # Fallback to card text if description fails
                                    description = card.inner_text()
                                    # continue

                                # Get URL
                                # The URL might be in the card href or the current URL if it changed
                                # Indeed card hrefs are often messy redirects.
                                # We can try to get the 'data-jk' attribute to construct a clean URL
                                # or just grab the current URL if it updated.
                                # Let's try to find the link in the card.
                                link_locator = card.locator("h2.jobTitle a")
                                if link_locator.count() > 0:
                                    job_url = link_locator.get_attribute("href")
                                    if job_url and not job_url.startswith("http"):
                                        job_url = "https://ae.indeed.com" + job_url
                                else:
                                    # Fallback
                                    job_url = page.url

                                skills = self.extract_skills(description)

                                job_data = {
                                    "title": title,
                                    "company": company,
                                    "location": loc,
                                    "url": job_url,
                                    "description": description,
                                    "skills": skills,
                                    "source": "Indeed",
                                    "job_type": "Unknown"
                                }

                                if self.db.save_job(job_data):
                                    print(f"     Saved: {title} at {company}")
                                else:
                                    print(f"     Duplicate: {title}")

                            except Exception as e:
                                print(f"     Error processing card {i}: {e}")
                                continue
                                
                    except Exception as e:
                        print(f"  -> Indeed page {page_num} failed: {e}")
                        break
                
                browser.close()

    def scrape_bayt(self, search_terms=["Software Engineer"], location="UAE", max_pages=5):
        for term in search_terms:
            print(f"Starting Bayt scrape for '{term}' in '{location}'...")
            
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False)
                context = browser.new_context(
                    user_agent=self.user_agent,
                    viewport={'width': 1280, 'height': 720}
                )
                page = context.new_page()
                Stealth().apply_stealth_sync(page)

                # Construct URL
                # Bayt URL structure: https://www.bayt.com/en/uae/jobs/software-engineer-jobs/
                # Simplified search URL
                q = term.replace(" ", "-")
                base_url = f"https://www.bayt.com/en/uae/jobs/{q}-jobs/"
                
                for page_num in range(1, max_pages + 1):
                    url = base_url if page_num == 1 else f"{base_url}?page={page_num}"
                    print(f"  -> Scraping page {page_num}: {url}")
                    
                    try:
                        page.goto(url, timeout=60000)
                        self.random_sleep(3, 6)

                        # Get job cards
                        # Bayt usually lists jobs in 'li.has-pointer-d' or similar
                        job_cards = page.locator("li.has-pointer-d").all()
                        print(f"     Found {len(job_cards)} job cards.")
                        
                        if not job_cards:
                            print("     No jobs found on this page. Stopping pagination for this term.")
                            break

                        for i, card in enumerate(job_cards):
                            try:
                                # Basic info
                                title = card.locator("h2").inner_text().strip()
                                company = card.locator(".t-nowrap").first.inner_text().strip()
                                loc = card.locator(".t-mute").first.inner_text().strip()
                                
                                # Get URL
                                link_locator = card.locator("h2 a").first
                                job_url = link_locator.get_attribute("href")
                                if job_url and not job_url.startswith("http"):
                                    job_url = "https://www.bayt.com" + job_url

                                # For Bayt, we usually need to visit the page to get the full description
                                # We can open a new page/tab to keep the list intact
                                detail_page = context.new_page()
                                try:
                                    detail_page.goto(job_url, timeout=30000)
                                    self.random_sleep(1, 3)
                                    
                                    # Description selector
                                    # Usually in a div with class 'card-content' or similar
                                    # It varies, but often there's a specific section
                                    description = detail_page.locator(".card-content").first.inner_text()
                                    
                                except Exception as e:
                                    # print(f"Could not load details for {job_url}: {e}")
                                    detail_page.close()
                                    continue
                                
                                detail_page.close()

                                skills = self.extract_skills(description)

                                job_data = {
                                    "title": title,
                                    "company": company,
                                    "location": loc,
                                    "url": job_url,
                                    "description": description,
                                    "skills": skills,
                                    "source": "Bayt",
                                    "job_type": "Unknown" # Bayt sometimes has it, but skipping for simplicity
                                }

                                if self.db.save_job(job_data):
                                    print(f"     Saved: {title} at {company}")
                                else:
                                    print(f"     Duplicate: {title}")

                            except Exception as e:
                                print(f"     Error processing card {i}: {e}")
                                continue
                                
                    except Exception as e:
                        print(f"  -> Bayt page {page_num} failed: {e}")
                        break
                
                browser.close()

    def scrape_naukrigulf(self, search_terms=["Software Engineer"], location="UAE", max_pages=5):
        for term in search_terms:
            print(f"Starting Naukrigulf scrape for '{term}' in '{location}'...")
            
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False)
                context = browser.new_context(
                    user_agent=self.user_agent,
                    viewport={'width': 1280, 'height': 720}
                )
                page = context.new_page()
                Stealth().apply_stealth_sync(page)

                # Construct URL
                # https://www.naukrigulf.com/software-engineer-jobs-in-uae
                q = term.replace(" ", "-").lower()
                l = location.replace(" ", "-").lower()
                if "united-arab-emirates" in l or "uae" in l:
                    l = "uae" # Naukrigulf uses 'uae' in url
                
                base_url = f"https://www.naukrigulf.com/{q}-jobs-in-{l}"
                
                for page_num in range(1, max_pages + 1):
                    url = base_url if page_num == 1 else f"{base_url}-{page_num}"
                    print(f"  -> Scraping page {page_num}: {url}")
                    
                    try:
                        page.goto(url, timeout=60000)
                        self.random_sleep(3, 6)

                        # Get job cards
                        # Naukrigulf uses 'article.jobTuple' or similar containers
                        # We can iterate over titles and find parents
                        job_cards = page.locator(".srp-tuple-wrap").all()
                        if not job_cards:
                             # Fallback to article tag if class changed
                             job_cards = page.locator("article").all()

                        print(f"     Found {len(job_cards)} job cards.")
                        
                        if not job_cards:
                            print("     No jobs found on this page. Stopping pagination for this term.")
                            break

                        for i, card in enumerate(job_cards):
                            try:
                                # Basic info
                                title_elem = card.locator(".designation-title").first
                                if not title_elem.is_visible():
                                    continue
                                title = title_elem.inner_text().strip()
                                
                                company_elem = card.locator(".info-org").first
                                company = company_elem.inner_text().strip() if company_elem.is_visible() else "Unknown"
                                
                                loc_elem = card.locator(".info-loc").first
                                loc = loc_elem.inner_text().strip() if loc_elem.is_visible() else location
                                
                                # URL
                                link_elem = card.locator("a.info-position").first
                                job_url = link_elem.get_attribute("href")
                                if job_url and not job_url.startswith("http"):
                                    job_url = "https://www.naukrigulf.com" + job_url

                                # Description is usually not full on card, need to visit
                                # But for speed, we can grab the summary or visit.
                                # Let's visit to get full description and skills
                                detail_page = context.new_page()
                                try:
                                    detail_page.goto(job_url, timeout=30000)
                                    self.random_sleep(1, 3)
                                    
                                    # Description selector
                                    # Usually .job-description or .job-desc
                                    description = detail_page.locator(".job-description").first.inner_text()
                                except:
                                    # Fallback to summary on card if visit fails
                                    description = title # Placeholder
                                    try:
                                        description = card.inner_text()
                                    except:
                                        pass
                                finally:
                                    detail_page.close()

                                skills = self.extract_skills(description)

                                job_data = {
                                    "title": title,
                                    "company": company,
                                    "location": loc,
                                    "url": job_url,
                                    "description": description,
                                    "skills": skills,
                                    "source": "Naukrigulf",
                                    "job_type": "Unknown"
                                }

                                if self.db.save_job(job_data):
                                    print(f"     Saved: {title} at {company}")
                                else:
                                    print(f"     Duplicate: {title}")

                            except Exception as e:
                                print(f"     Error processing card {i}: {e}")
                                continue
                        
                        # Check if there is a next page button to decide whether to continue
                        # Naukrigulf usually has pagination at bottom
                        # If we found 0 cards, we already broke.
                        
                    except Exception as e:
                        print(f"  -> Naukrigulf page {page_num} failed: {e}")
                        break
                
                browser.close()

    def scrape_foundit(self, search_terms=["Software Engineer"], location="UAE", max_pages=5):
        for term in search_terms:
            print(f"Starting Foundit Gulf scrape for '{term}' in '{location}'...")
            
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False)
                context = browser.new_context(
                    user_agent=self.user_agent,
                    viewport={'width': 1280, 'height': 720}
                )
                page = context.new_page()
                Stealth().apply_stealth_sync(page)

                # Construct URL
                # https://www.founditgulf.com/search/software-engineer-jobs-in-uae
                q = term.replace(" ", "-").lower()
                l = location.replace(" ", "-").lower()
                if "united-arab-emirates" in l:
                    l = "uae"
                
                base_url = f"https://www.founditgulf.com/search/{q}-jobs-in-{l}"
                
                for page_num in range(1, max_pages + 1):
                    # Foundit pagination: ?searchId=...&page=2
                    # Or sometimes /search/...-jobs-in-uae?page=2
                    url = base_url if page_num == 1 else f"{base_url}?page={page_num}"
                    print(f"  -> Scraping page {page_num}: {url}")
                    
                    try:
                        page.goto(url, timeout=60000)
                        self.random_sleep(3, 6)

                        # Foundit uses shadow-job-card
                        job_cards = page.locator("div[class*='shadow-job-card']").all()
                        print(f"     Found {len(job_cards)} job cards.")
                        
                        if not job_cards:
                            print("     No jobs found on this page. Stopping pagination for this term.")
                            break

                        for i, card in enumerate(job_cards):
                            try:
                                # Try to find the main link
                                link = card.locator("a").first
                                title = link.inner_text().strip()
                                job_url = link.get_attribute("href")
                                if job_url and not job_url.startswith("http"):
                                    job_url = "https://www.founditgulf.com" + job_url
                                    
                                # Company
                                card_text = card.inner_text()
                                company = "Unknown" 
                                lines = card_text.split('\n')
                                if len(lines) > 1:
                                    company = lines[1]

                                # Visit for description
                                detail_page = context.new_page()
                                try:
                                    detail_page.goto(job_url, timeout=30000)
                                    self.random_sleep(1, 3)
                                    description = detail_page.locator("body").inner_text() 
                                except:
                                    description = card_text
                                finally:
                                    detail_page.close()

                                skills = self.extract_skills(description)

                                job_data = {
                                    "title": title,
                                    "company": company,
                                    "location": location, 
                                    "url": job_url,
                                    "description": description,
                                    "skills": skills,
                                    "source": "Foundit Gulf",
                                    "job_type": "Unknown"
                                }

                                if self.db.save_job(job_data):
                                    print(f"     Saved: {title}")
                                else:
                                    print(f"     Duplicate: {title}")

                            except Exception as e:
                                print(f"     Error processing card {i}: {e}")
                                continue
                                
                    except Exception as e:
                        print(f"  -> Foundit page {page_num} failed: {e}")
                        break
                
                browser.close()

    def scrape_dubizzle(self, search_terms=["Software Engineer"], location="UAE", max_pages=5):
        for term in search_terms:
            print(f"Starting Dubizzle scrape for '{term}' in '{location}'...")
            
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False)
                context = browser.new_context(
                    user_agent=self.user_agent,
                    viewport={'width': 1280, 'height': 720}
                )
                page = context.new_page()
                Stealth().apply_stealth_sync(page)

                # URL
                # https://dubai.dubizzle.com/jobs/software-engineering/?keywords=software+engineer&page=2
                # Dubizzle has specific categories. "software-engineering" is one.
                # Simplified: always search in jobs root with keywords
                # https://dubai.dubizzle.com/jobs/?keywords=software+engineer
                q = term.replace(" ", "+")
                base_url = f"https://dubai.dubizzle.com/jobs/?keywords={q}"
                
                for page_num in range(1, max_pages + 1):
                    url = base_url if page_num == 1 else f"{base_url}&page={page_num}"
                    print(f"  -> Scraping page {page_num}: {url}")
                    
                    try:
                        page.goto(url, timeout=60000)
                        self.random_sleep(3, 6)
                        
                        # Dubizzle listings
                        job_cards = page.locator("[data-testid='listing-card']").all()
                        if not job_cards:
                            job_cards = page.locator("div[class*='ListItem']").all()
                        
                        print(f"     Found {len(job_cards)} job cards.")
                        
                        if not job_cards:
                            print("     No jobs found on this page. Stopping pagination for this term.")
                            break

                        for i, card in enumerate(job_cards):
                            try:
                                # Title
                                title_elem = card.locator("h2").first
                                if not title_elem.is_visible():
                                     title_elem = card.locator("[data-testid='heading']").first
                                
                                title = title_elem.inner_text().strip()
                                
                                # URL
                                link = card.locator("a").first
                                job_url = link.get_attribute("href")
                                if job_url and not job_url.startswith("http"):
                                    job_url = "https://dubai.dubizzle.com" + job_url
                                    
                                # Company & Location
                                text_content = card.inner_text()
                                company = "Unknown"
                                loc = "Dubai" 

                                # Visit
                                detail_page = context.new_page()
                                try:
                                    detail_page.goto(job_url, timeout=30000)
                                    self.random_sleep(1, 3)
                                    description = detail_page.locator("[data-testid='description']").first.inner_text()
                                except:
                                    description = text_content
                                finally:
                                    detail_page.close()

                                skills = self.extract_skills(description)

                                job_data = {
                                    "title": title,
                                    "company": company,
                                    "location": loc,
                                    "url": job_url,
                                    "description": description,
                                    "skills": skills,
                                    "source": "Dubizzle",
                                    "job_type": "Unknown"
                                }

                                if self.db.save_job(job_data):
                                    print(f"     Saved: {title}")
                                else:
                                    print(f"     Duplicate: {title}")

                            except Exception as e:
                                print(f"     Error processing card {i}: {e}")
                                continue
                                
                    except Exception as e:
                        print(f"  -> Dubizzle page {page_num} failed: {e}")
                        break
                
                browser.close()

    def scrape_linkedin_scrapingdog(self, api_key, search_terms=["Software Engineer"], location_geoid="104305776", max_pages=5):
        """
        Scrape LinkedIn using ScrapingDog API.
        API Key: Get from https://www.scrapingdog.com/
        GeoID: 104305776 is United Arab Emirates.
        """
        for term in search_terms:
            print(f"Starting LinkedIn scrape via ScrapingDog for '{term}'...")
            
            url = "https://api.scrapingdog.com/linkedinjobs"
            
            for page_num in range(1, max_pages + 1):
                print(f"  -> Requesting page {page_num} for '{term}'...")
                params = {
                    "api_key": api_key,
                    "field": term,
                    "geoid": location_geoid,
                    "page": str(page_num)
                }

                try:
                    response = requests.get(url, params=params)
                    
                    if response.status_code == 200:
                        data = response.json()
                        # ScrapingDog returns a list of jobs directly or inside a key depending on version
                        # Assuming list based on typical response
                        jobs = data if isinstance(data, list) else data.get('data', [])
                        
                        print(f"     Found {len(jobs)} LinkedIn jobs via API.")
                        
                        if not jobs:
                            print("No jobs found on this page. Stopping pagination for this term.")
                            break
                        
                        for job in jobs:
                            try:
                                title = job.get('job_position') or job.get('title')
                                company = job.get('company_name') or job.get('company')
                                loc = job.get('job_location') or job.get('location')
                                job_url = job.get('job_link') or job.get('url')
                                description = job.get('job_description') or job.get('description') or ""
                                
                                if not title or not job_url:
                                    continue

                                skills = self.extract_skills(description)

                                job_data = {
                                    "title": title,
                                    "company": company,
                                    "location": loc,
                                    "url": job_url,
                                    "description": description,
                                    "skills": skills,
                                    "source": "LinkedIn (API)",
                                    "job_type": "Unknown"
                                }

                                if self.db.save_job(job_data):
                                    print(f"Saved: {title} at {company}")
                                else:
                                    print(f"Duplicate: {title}")
                                    
                            except Exception as e:
                                print(f"Error processing LinkedIn API job: {e}")
                    else:
                        print(f"  -> ScrapingDog API Error: {response.status_code} - {response.text}")
                        break # Stop pagination on API error

                except Exception as e:
                    print(f"  -> LinkedIn API scrape failed: {e}")
                    break

    def run(self, api_key=None):
        search_terms = ["Software Engineer", "Software Developer", "Python Developer", "Data Scientist", "Backend Developer", "Frontend Developer", "Full Stack Developer", "Intern", "Software Intern"]
        
        self.scrape_indeed(search_terms=search_terms)
        self.random_sleep(5, 10)
        self.scrape_bayt(search_terms=search_terms)
        self.random_sleep(5, 10)
        self.scrape_naukrigulf(search_terms=search_terms)
        self.random_sleep(5, 10)
        self.scrape_foundit(search_terms=search_terms)
        self.random_sleep(5, 10)
        self.scrape_dubizzle(search_terms=search_terms)
        
        if api_key:
            self.scrape_linkedin_scrapingdog(api_key=api_key, search_terms=search_terms)
        else:
            print("Skipping LinkedIn scraping (No API Key provided).")
        
        self.db.close()
        print("Scraping completed.")

if __name__ == "__main__":
    print("--- Job Hunting Sucks Scraper ---")
    print("1. Scrape jobs and launch dashboard")
    print("2. Launch dashboard only")
    choice = input("Enter your choice (1 or 2): ").strip()

    if choice == "1":
        api_key_input = input("Enter your ScrapingDog API Key (press Enter to skip LinkedIn): ").strip()
        scraper = JobScraper()
        scraper.run(api_key=api_key_input if api_key_input else None)
    
    if choice in ["1", "2"]:
        print("\nLaunching Streamlit Dashboard...")
        subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py"])
    else:
        print("Invalid choice. Exiting.")
