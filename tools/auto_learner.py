import time
import argparse
from batch_crawler import get_top_books, get_first_chapter_url
from evolution_agent import main as evolve_single

# Configuration
# Default ranking URL (Qimao Hot List)
DEFAULT_RANKING_URL = "https://www.qimao.com/paihang/"

def auto_learn(ranking_url=DEFAULT_RANKING_URL, max_books=5):
    print(f"🚀 [Auto-Learner] Starting Self-Learning Loop...")
    print(f"   -> Target: {ranking_url}")
    print(f"   -> Max Books: {max_books}")

    # 1. Discovery
    print(f"\n📡 [Phase 1] Discovering new books...")
    book_links = get_top_books(ranking_url)
    
    if not book_links:
        print("❌ No books found. Aborting.")
        return

    # Shuffle to ensure variety if we run this often
    # But for "Top Ranking", maybe we want the top ones. 
    # Let's keep top 5.
    targets = book_links[:max_books]
    
    print(f"✅ Found {len(targets)} targets.")

    # 2. Learning Loop
    print(f"\n🧠 [Phase 2] Absorbing content...")
    
    success_count = 0
    for i, book_url in enumerate(targets):
        print(f"\n--- Book {i+1}/{len(targets)}: {book_url} ---")
        
        # Get Chapter URL
        chapter_url = get_first_chapter_url(book_url)
        if not chapter_url:
            print("   -> ⚠️  Skipping (No chapter found)")
            continue
            
        print(f"   -> Found Chapter: {chapter_url}")
        
        # Invoke Evolution Agent logic directly
        # We simulate the command line call by setting sys.argv or just calling the logic?
        # Ideally we refactored evolution_agent to be importable.
        # Yes, we can call it via subprocess OR better, import and run.
        # Since I didn't refactor `main()` to accept args in previous step (it uses argparse),
        # I will use subprocess to be safe and clean, OR refactor evolution_agent slightly.
        # Wait, I can just call: os.system(f"python tools/evolution_agent.py {chapter_url}")
        # But that's slower.
        # Let's use os.system for simplicity and isolation.
        
        try:
            # Using the same python interpreter
            import sys
            import subprocess
            
            cmd = [sys.executable, "tools/evolution_agent.py", chapter_url]
            result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
            
            if result.returncode == 0:
                print("   -> ✅ Learned successfully.")
                # Optional: Print summary output from the agent
                for line in result.stdout.split('\n'):
                    if "[Agent]" in line or "[Generator]" in line or "Added" in line:
                        print(f"      {line.strip()}")
                success_count += 1
            else:
                print(f"   -> ❌ Failed to learn.")
                # Print stdout/stderr to see what happened
                if result.stdout:
                    print(f"      [Output]: {result.stdout.strip()}")
                if result.stderr:
                    print(f"      [Error]: {result.stderr.strip()}")
                
        except Exception as e:
            print(f"   -> ❌ Execution error: {e}")
            
        # Be polite to the server
        time.sleep(2)

    print(f"\n🎉 [Auto-Learner] Session Complete.")
    print(f"   -> Successfully processed {success_count} books.")
    print("   -> Framework rules and lexicon have been evolved.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Auto Learner: Continuously improve framework")
    parser.add_argument("--url", default=DEFAULT_RANKING_URL, help="Ranking URL to crawl")
    parser.add_argument("--count", type=int, default=5, help="Number of books to learn from")
    
    args = parser.parse_args()
    auto_learn(args.url, args.count)
