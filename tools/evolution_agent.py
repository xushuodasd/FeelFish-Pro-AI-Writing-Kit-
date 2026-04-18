import os
import re
import json
import argparse
import math
import collections
import requests
import datetime
from bs4 import BeautifulSoup

# Configuration
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "rules", "learning_db.json")
PROFILE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "rules", "Custom_Style_Profile.md")
LEXICON_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "rules", "lexicon_db.json")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

def load_db():
    if os.path.exists(DB_PATH):
        with open(DB_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        "version": 1.0,
        "sample_count": 0,
        "stats": {
            "avg_len": 0, "std_dev": 0, "dialogue_ratio": 0, 
            "punc_ratio": {}, "sensory_scores": {"visual":0, "auditory":0, "tactile":0, "olfactory":0}
        },
        "history": []
    }

def load_lexicon_db():
    if os.path.exists(LEXICON_DB_PATH):
        with open(LEXICON_DB_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return collections.defaultdict(list)

def save_db(db):
    with open(DB_PATH, 'w', encoding='utf-8') as f:
        json.dump(db, f, indent=4, ensure_ascii=False)

def save_lexicon_db(lexicon_db):
    with open(LEXICON_DB_PATH, 'w', encoding='utf-8') as f:
        json.dump(lexicon_db, f, indent=2, ensure_ascii=False)

def fetch_content(source):
    """
    Fetches content from a URL or local file.
    """
    if os.path.exists(source):
        print(f"[Loader] Reading local file: {source}")
        with open(source, 'r', encoding='utf-8') as f:
            return f.read()
    
    if source.startswith("http"):
        print(f"[Loader] Fetching URL: {source}")
        try:
            resp = requests.get(source, headers=HEADERS, timeout=10)
            resp.raise_for_status()
            resp.encoding = resp.apparent_encoding
            
            # Better HTML parsing
            soup = BeautifulSoup(resp.text, 'html.parser')
            
            # Check for login redirect in title or url
            if "login" in resp.url or "登录" in soup.title.string if soup.title else False:
                print("[Loader] Page redirected to login. Skipping.")
                return None

            # Strategy 1: Known classes
            content_div = soup.find('div', class_=re.compile(r'article-content|chapter-content|read-content|txtnav|content|main-text'))
            
            # Strategy 2: Find div with most text (heuristic)
            if not content_div:
                max_len = 0
                best_div = None
                for div in soup.find_all('div'):
                    # Remove scripts/styles from this div copy for checking
                    # (Doing this efficiently)
                    txt = div.get_text(strip=True)
                    if len(txt) > max_len:
                        max_len = len(txt)
                        best_div = div
                
                if best_div and max_len > 500: # Threshold
                    print(f"[Loader] Used heuristic extraction (len={max_len})")
                    content_div = best_div

            if content_div:
                # Cleanup script/style inside the found div
                for s in content_div(["script", "style", "a", "iframe"]):
                    s.extract()
                text = content_div.get_text(separator='\n')
            else:
                # Fallback: remove scripts/styles and get body text
                for script in soup(["script", "style"]):
                    script.extract()
                text = soup.get_text(separator='\n')
            
            # Normalize whitespace
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            full_text = "\n".join(lines)
            return full_text
            
        except Exception as e:
            print(f"[Error] Failed to fetch URL: {e}")
            return None
            
    print(f"[Error] Invalid source: {source}")
    return None

def extract_good_sentences(text):
    """
    Extracts high-quality sentences for the lexicon.
    """
    sentences = re.split(r'[。！？]', text)
    good_sentences = collections.defaultdict(list)
    
    for s in sentences:
        s = s.strip()
        if len(s) < 10 or len(s) > 100: continue
        
        # Heuristics for "Good Sentences"
        
        # Filter out garbage/instructional text
        if any(x in s for x in ["【提示】", "例：", "例:", "注：", "pinyin", "http", "www"]):
            continue
        
        # Check for Chinese character dominance to avoid pinyin/garbage lines
        chinese_char_count = len(re.findall(r'[\u4e00-\u9fa5]', s))
        if chinese_char_count / len(s) < 0.7:
            continue

        # 1. Detail/Sensory (Contains Sensory Words)
        sensory_keywords = ["看", "听", "闻", "摸", "感", "痛", "冷", "热", "光", "影", "声", "味"]
        if sum(1 for k in sensory_keywords if k in s) >= 2:
            good_sentences["细节"].append(s)
            continue
            
        # 2. Character Action/Expression
        char_keywords = ["笑", "哭", "怒", "喊", "道", "说", "眼神", "眉头", "脸", "手"]
        if any(k in s for k in char_keywords) and len(s) > 20:
            good_sentences["人物"].append(s)
            continue
            
    return good_sentences

def analyze_text(text):
    """
    Analyzes text style features.
    """
    # 1. Clean and Filter
    # We only want narrative text. Filter out lines that are too short or look like menu items
    lines = []
    for line in text.split('\n'):
        line = line.strip()
        if len(line) < 2: continue
        # Skip lines with common website keywords
        if any(x in line for x in ["首页", "登录", "注册", "下载", "Copyright", "ICP备"]):
            continue
        lines.append(line)
    
    clean_text = "\n".join(lines)
    total_chars = len(clean_text)
    if total_chars < 500:
        print("[Analyzer] Text too short to analyze.")
        return None

    # 2. Burstiness (Sentence Length)
    sentences = re.split(r'[。！？!?]', clean_text)
    sentences = [s for s in sentences if len(s) > 1]
    if not sentences:
        return None
        
    sentence_lengths = [len(s) for s in sentences]
    avg_len = sum(sentence_lengths) / len(sentences)
    variance = sum((x - avg_len) ** 2 for x in sentence_lengths) / len(sentences)
    std_dev = math.sqrt(variance)

    # 3. Dialogue Ratio
    dialogue_chars = 0
    quotes = re.findall(r'[“"『]([^”"』]+)[”"』]', clean_text)
    for q in quotes:
        dialogue_chars += len(q)
    dialogue_ratio = dialogue_chars / max(total_chars, 1)

    # 4. Punctuation Fingerprint
    punctuations = collections.Counter(re.findall(r'[，。！？：……—]', clean_text))
    punc_ratio = {k: v/total_chars * 1000 for k, v in punctuations.items()}

    # 5. Sensory Words
    sensory_keywords = {
        "visual": ["看", "色", "光", "黑", "白", "红", "影", "亮", "暗", "睹", "视", "颜"],
        "auditory": ["声", "响", "听", "鸣", "静", "吼", "叫", "音", "噪", "喊"],
        "tactile": ["冷", "热", "痛", "硬", "软", "滑", "糙", "温", "痒", "麻"],
        "olfactory": ["香", "臭", "味", "腥", "酸", "霉"],
    }
    sensory_scores = {k: 0 for k in sensory_keywords}
    for k, words in sensory_keywords.items():
        count = sum(clean_text.count(w) for w in words)
        sensory_scores[k] = count / total_chars * 1000

    return {
        "avg_len": avg_len,
        "std_dev": std_dev,
        "dialogue_ratio": dialogue_ratio,
        "punc_ratio": punc_ratio,
        "sensory_scores": sensory_scores
    }

def update_db(db, new_stats, source_name):
    """
    Updates the database using a weighted moving average.
    """
    n = db["sample_count"]
    # New average = (Old * n + New) / (n + 1)
    
    def update_val(old, new, count):
        return (old * count + new) / (count + 1)

    db["stats"]["avg_len"] = update_val(db["stats"]["avg_len"], new_stats["avg_len"], n)
    db["stats"]["std_dev"] = update_val(db["stats"]["std_dev"], new_stats["std_dev"], n)
    db["stats"]["dialogue_ratio"] = update_val(db["stats"]["dialogue_ratio"], new_stats["dialogue_ratio"], n)
    
    # Update nested dicts
    for k, v in new_stats["sensory_scores"].items():
        db["stats"]["sensory_scores"][k] = update_val(db["stats"]["sensory_scores"].get(k, 0), v, n)
        
    for k, v in new_stats["punc_ratio"].items():
        db["stats"]["punc_ratio"][k] = update_val(db["stats"]["punc_ratio"].get(k, 0), v, n)

    db["sample_count"] += 1
    db["history"].append({
        "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source": source_name,
        "summary": {
            "avg_len": round(new_stats["avg_len"], 1),
            "dialogue": round(new_stats["dialogue_ratio"], 2)
        }
    })
    
    print(f"[Database] Updated. Total samples: {db['sample_count']}")
    return db

def generate_profile(db):
    stats = db["stats"]
    
    # Logic for descriptions (Same as style_analyzer but using aggregated stats)
    pace_desc = "极快" if stats['avg_len'] < 15 else "沉稳" if stats['avg_len'] > 35 else "标准平衡"
    burst_desc = "极高" if stats['std_dev'] > 20 else "平稳"
    
    d_ratio = stats['dialogue_ratio']
    dialogue_desc = "对话驱动" if d_ratio > 0.4 else "旁白驱动" if d_ratio < 0.1 else "混合驱动"
    
    visual_score = stats['sensory_scores']['visual']
    auditory_score = stats['sensory_scores']['auditory']
    
    content = f"""# 进化型风格指纹 (Evolutionary Style Profile)

> 自动进化引擎生成
> 样本库规模：{db['sample_count']} 个爆款样本
> 最后更新：{datetime.datetime.now().strftime("%Y-%m-%d")}

## 1. 综合节奏 (Rhythm)
*   **平均句长**：{stats['avg_len']:.1f} 字
*   **句长波动**：{stats['std_dev']:.1f}
*   **当前策略**：{pace_desc}。{"请保持短促有力的节奏。" if stats['avg_len'] < 20 else "请保持张弛有度的叙事。"}

## 2. 叙事重心 (Focus)
*   **对话占比**：{d_ratio*100:.1f}%
*   **当前策略**：{dialogue_desc}。
    *   {"禁止大段独白，用对话推动剧情。" if d_ratio > 0.35 else "注重环境渲染与心理描写。"}

## 3. 感官数据 (Sensory)
*   **视觉**：{visual_score:.2f}/千字
*   **听觉**：{auditory_score:.2f}/千字
*   **策略**：
    *   {"多描写颜色、光影和动作细节。" if visual_score > 10 else "视觉描写适度即可。"}
    *   {"加入声音描写（爆炸声、惨叫、低语）。" if auditory_score > 5 else ""}

## 4. 标点偏好 (Punctuation)
*   **感叹号**：{stats['punc_ratio'].get('！', 0):.2f}/千字
*   **省略号**：{stats['punc_ratio'].get('……', 0):.2f}/千字
*   **策略**：{"允许使用感叹号增强情绪。" if stats['punc_ratio'].get('！', 0) > 4 else "控制情绪，少用感叹号。"}

## 5. [Auto-Generated Prompt Injection]
```markdown
[Style Protocol v{db['sample_count']}]
1. Rhythm: Target avg sentence length {int(stats['avg_len'])} chars. Variation {int(stats['std_dev'])}.
2. Mode: {dialogue_desc} ({int(d_ratio*100)}% dialogue).
3. Tone: High visual impact. {"Use exclamations for intensity." if stats['punc_ratio'].get('！', 0) > 4 else "Keep tone calm."}
```
"""
    with open(PROFILE_PATH, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"[Generator] Profile updated at: {PROFILE_PATH}")

import sys

def main():
    parser = argparse.ArgumentParser(description="Evolution Agent: Learn from novels")
    parser.add_argument("source", help="URL or File Path to learn from")
    args = parser.parse_args()

    # 1. Fetch
    content = fetch_content(args.source)
    if not content:
        sys.exit(1)

    # 2. Analyze
    print("[Agent] Analyzing content...")
    stats = analyze_text(content)
    if not stats:
        sys.exit(1)
    
    print(f"   -> Avg Len: {stats['avg_len']:.1f}")
    print(f"   -> Dialogue: {stats['dialogue_ratio']*100:.1f}%")

    # 3. Update DB
    db = load_db()
    db = update_db(db, stats, args.source)
    save_db(db)

    # 4. Extract Lexicon
    print("[Agent] Extracting lexicon...")
    lex_db = load_lexicon_db()
    new_sentences = extract_good_sentences(content)
    added_count = 0
    for cat, sents in new_sentences.items():
        # Dedup
        existing = set(lex_db[cat])
        for s in sents:
            if s not in existing:
                lex_db[cat].append(s)
                added_count += 1
    
    if added_count > 0:
        save_lexicon_db(lex_db)
        print(f"   -> Added {added_count} new entries to lexicon_db.json")

    # 5. Generate Profile
    generate_profile(db)

if __name__ == "__main__":
    main()
