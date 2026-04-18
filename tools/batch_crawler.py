import requests
from bs4 import BeautifulSoup
import re
import os
import time
import random
from urllib.parse import urljoin
from evolution_agent import analyze_text, update_db, load_db, save_db, generate_profile

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

def get_top_books(ranking_url):
    print(f"[Crawler] Fetching ranking: {ranking_url}")
    try:
        resp = requests.get(ranking_url, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        resp.encoding = resp.apparent_encoding
        soup = BeautifulSoup(resp.text, 'lxml')
        
        book_links = []
        
        # 1. Look for direct book links in ranking lists
        # Qimao specific selector (might need adjustment if site changes)
        # Often in <div class="rank-list"> ... <a href="/shuku/...">
        for a in soup.find_all('a', href=True):
            href = a['href']
            # Pattern: /shuku/123456-7890/ or /shuku/123456/
            if re.search(r'/shuku/\d+(-\d+)?/?$', href):
                full_url = urljoin(ranking_url, href)
                if full_url not in book_links:
                    book_links.append(full_url)
                    
        print(f"[Crawler] Found {len(book_links)} books on the ranking page.")
        return book_links[:5] # Limit to top 5 for demo speed, user can increase later
    except Exception as e:
        print(f"[Error] Failed to parse ranking: {e}")
        return []

def get_first_chapter_url(book_url):
    try:
        resp = requests.get(book_url, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, 'lxml')
        
        # Strategy 1: Look for "立即阅读" button
        # Usually it's an <a> tag with class 'read-btn' or similar text
        read_btn = soup.find('a', class_=re.compile(r'read-btn|start-read|btn-read'))
        if not read_btn:
            read_btn = soup.find('a', string=re.compile(r'立即阅读|开始阅读|免费阅读'))
            
        if read_btn and read_btn.get('href') and not read_btn['href'].startswith('javascript'):
            return urljoin(book_url, read_btn['href'])

        # Strategy 2: Catalog URL pattern
        # Convert /shuku/123456/ -> /shuku/123456-catalog/ or look for catalog link
        # Qimao specific: The catalog is often at the bottom or in a tab
        # Let's try to find a link that looks like a chapter: /shuku/123456-7890/
        
        # Find the first chapter link in the "latest chapters" or "directory" section
        # Qimao chapter links usually look like: /shuku/BOOKID-CHAPTERID/
        
        # Extract book ID from URL
        book_id_match = re.search(r'/shuku/(\d+)', book_url)
        if book_id_match:
            book_id = book_id_match.group(1)
            # Regex for chapter link: /shuku/{book_id}-\d+/
            chapter_pattern = re.compile(rf'/shuku/{book_id}-\d+/?')
            
            # Strategy: Find all chapter links and look for Chapter 1
            all_chapter_links = soup.find_all('a', href=chapter_pattern)
            
            # 1. Try to find "Chapter 1" explicitly
            for link in all_chapter_links:
                text = link.get_text(strip=True)
                if re.search(r'第[0]*1章|第一章|序章|开篇', text):
                    print(f"  -> Found Chapter 1: {text}")
                    return urljoin(book_url, link['href'])
            
            # 2. If not found, try to avoid "latest chapter" or "update info"
            # The latest chapter is usually in a div with class 'update-info' or similar
            for link in all_chapter_links:
                parent_classes = []
                for p in link.parents:
                    if p.name == 'div':
                        parent_classes.extend(p.get('class', []))
                        if 'book-detail-body' in parent_classes: # Likely inside catalog
                            return urljoin(book_url, link['href'])
                        if 'update-info' in parent_classes:
                            break # Skip this link
            
            # 3. Fallback: just return the first one (might be latest chapter, but better than nothing)
            if all_chapter_links:
                return urljoin(book_url, all_chapter_links[0]['href'])
                
    except Exception as e:
        print(f"[Error] Failed to get chapter list for {book_url}: {e}")
    return None

def extract_chapter_content(chapter_url):
    try:
        print(f"  -> Fetching chapter: {chapter_url}")
        resp = requests.get(chapter_url, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        resp.encoding = resp.apparent_encoding
        soup = BeautifulSoup(resp.text, 'lxml')
        
        # Qimao content div usually has class 'article-content' or similar
        # We try a few common selectors
        content_div = soup.find('div', class_=re.compile(r'article-content|chapter-content|read-content'))
        
        if content_div:
            text = content_div.get_text(separator='\n')
        else:
            # Fallback: generic text extraction
            text = soup.get_text(separator='\n')
            
        return text
    except Exception as e:
        print(f"  [Error] Failed to fetch chapter: {e}")
        return None

def batch_learn(ranking_url):
    books = get_top_books(ranking_url)
    if not books:
        print("No books found. Check the URL or selector.")
        return

    db = load_db()
    
    for i, book_url in enumerate(books):
        print(f"\n[Book {i+1}/{len(books)}] Processing: {book_url}")
        
        # 1. Get First Chapter (Golden 3 Chapters rule: 1st chapter is most important for style)
        chap_url = get_first_chapter_url(book_url)
        if not chap_url:
            print("  -> Could not find first chapter.")
            continue
            
        # 2. Extract Content
        content = extract_chapter_content(chap_url)
        if not content:
            continue
            
        # 3. Analyze
        print("  -> Analyzing style...")
        stats = analyze_text(content)
        if not stats:
            print("  -> Analysis failed (content too short or invalid).")
            continue
            
        print(f"     * Avg Len: {stats['avg_len']:.1f}")
        print(f"     * Dialogue: {stats['dialogue_ratio']*100:.1f}%")
        
        # 4. Update DB
        db = update_db(db, stats, book_url)
        
        # Sleep to be polite
        time.sleep(random.uniform(1, 3))
        
    save_db(db)
    generate_profile(db)
    print("\n[Done] Batch learning complete. Style profile updated.")

if __name__ == "__main__":
    import sys
    url = "https://www.qimao.com/paihang/"
    if len(sys.argv) > 1:
        url = sys.argv[1]
    batch_learn(url)
