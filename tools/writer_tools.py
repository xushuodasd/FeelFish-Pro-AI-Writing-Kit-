import os
import re
import argparse
import sys
import json
import datetime

# 尝试导入 yaml，如果失败则使用正则降级处理
try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

def create_file_if_missing(path, content=""):
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"已创建：{path}")
        return True
    return False

def init_project(base_dir):
    print("正在初始化项目结构...")
    dirs = [
        "chapters", 
        "objects", 
        "rules", 
        "help",
        os.path.join("roles", "主角阵营"),
        os.path.join("roles", "反派势力"),
        os.path.join("roles", "重要配角"),
        os.path.join("roles", "路人龙套"),
    ]
    for d in dirs:
        os.makedirs(os.path.join(base_dir, d), exist_ok=True)
    
    # 初始化标准百科全书文件
    encyclopedia_files = {
        "物品道具.md": "# 物品道具图鉴\n\n## 格式示例\n**【物品名】**\n- **类型**：[武器/丹药/材料]\n- **等级**：\n- **效果**：\n- **代价/限制**：\n\n---\n\n## 道具列表\n",
        "职业体系.md": "# 职业与境界体系\n\n## 格式示例\n**【职业/境界名】**\n- **前置条件**：\n- **核心能力**：\n- **晋升仪式**：\n- **弱点/代价**：\n\n---\n\n## 体系列表\n",
        "功法技能.md": "# 功法与技能\n\n## 格式示例\n**【技能名】**\n- **归属**：[某门派/某职业]\n- **效果**：\n- **消耗**：\n- **冷却/限制**：\n\n---\n\n## 技能列表\n",
        "地理势力.md": "# 地理与势力分布\n\n## 格式示例\n**【势力名】**\n- **性质**：[宗门/公司/教会]\n- **据点**：\n- **关键人物**：\n- **与主角关系**：\n\n---\n\n## 列表\n",
        "世界名词.md": "# 世界专有名词\n\n## 格式示例\n**【名词】**\n- **定义**：\n- **备注**：\n\n---\n\n## 列表\n"
    }

    print("\n[初始化设定百科]")
    for filename, content in encyclopedia_files.items():
        path = os.path.join(base_dir, "objects", filename)
        if create_file_if_missing(path, content):
            pass # create_file_if_missing already prints
        else:
            print(f"已存在（跳过）：{path}")

    # 交互式询问写作风格
    print("\n[选择文风预设]")
    style_options = {
        "1": "极简硬核风",
        "2": "华丽氛围感风",
        "3": "轻喜吐槽流风",
        "4": "细腻共情风",
        "5": "燃系爽感风",
        "6": "诡秘悬疑风",
        "7": "快节奏爽文风",
        "0": "跳过"
    }
    
    print("1. 极简硬核风 (无限流/刑侦)")
    print("2. 华丽氛围感风 (仙侠/古言)")
    print("3. 轻喜吐槽流风 (穿书/搞笑)")
    print("4. 细腻共情风 (言情/救赎)")
    print("5. 燃系爽感风 (玄幻/电竞)")
    print("6. 诡秘悬疑风 (克苏鲁/悬疑)")
    print("7. 快节奏爽文风 (赘婿/打脸)")
    print("0. 跳过 (稍后手动配置)")
    
    selected_style_key = input("请输入序号（默认跳过）: ").strip()
    selected_style_name = style_options.get(selected_style_key, "未配置（默认跳过）")
    
    style_content = f"# 作者文笔设定\n\n## 风格选择\n当前选择风格：**{selected_style_name}**\n\n"
    
    # 读取模板库填充内容
    style_template_path = os.path.join(base_dir, "help", "style_templates.md")
    template_content = ""
    if os.path.exists(style_template_path):
        with open(style_template_path, 'r', encoding='utf-8') as f:
            template_content = f.read()
    
    if selected_style_key in ["1", "2", "3", "4", "5", "6"]:
        # 简单提取对应段落
        pattern = re.compile(rf"## {selected_style_key}\. (.*?)\n(.*?)(?=\n## |\Z)", re.DOTALL)
        match = pattern.search(template_content)
        if match:
            style_content += f"## 风格详情\n{match.group(2).strip()}\n"
        else:
             style_content += "（自动提取模板失败，请手动从 help/style_templates.md 复制）\n"
    else:
        style_content += "## 自定义风格\n（请在此处填写您的文笔偏好、禁忌词、叙事习惯等）\n"

    # 强制写入/覆盖作者文笔设定（因为这是交互式明确要求的）
    style_path = os.path.join(base_dir, "help", "作者文笔设定.md")
    os.makedirs(os.path.dirname(style_path), exist_ok=True)
    with open(style_path, 'w', encoding='utf-8') as f:
        f.write(style_content)
    print(f"已更新配置：{style_path}")

    # 创建必要文件与模板
    # 初始化全局台账
    ledger_path = os.path.join(base_dir, "rules", "ledger.yaml")
    if not os.path.exists(ledger_path):
        with open(ledger_path, 'w', encoding='utf-8') as f:
            f.write("""# 全局资产与人员台账 (Global Asset Ledger)
# 这是一个机器可读的数据库，用于精确追踪“物品所有权”与“势力花名册”。
# 禁止手动删除条目，物品损毁/人员死亡请修改 status 字段。

version: 1.0

# ==========================================
# 物品流转追踪 (Item Ownership)
# 记录核心道具（神器/信物/稀有材料）的当前持有者与状态。
# ==========================================
items:
  # 示例：
  # - id: "I001"
  #   name: "青铜古灯"
  #   type: "法宝"
  #   owner: "主角"  # 当前持有者
  #   location: "储物袋" # 具体位置
  #   status: "active" # active(正常)/damaged(受损)/lost(遗失)/destroyed(销毁)
  #   history: # 流转记录
  #     - "第1章：从古墓获得"

# ==========================================
# 势力花名册 (Faction Roster)
# 记录各势力的人员构成，避免弟子“串门”或“复活”。
# ==========================================
factions:
  # 示例：
  # - name: "玄天宗"
  #   type: "正道宗门"
  #   members:
  #     - name: "赵无极"
  #       role: "宗主"
  #       status: "alive"
  #       tier: "化神期"
""")
        print(f"已创建台账：{ledger_path}")

    create_file_if_missing(os.path.join(base_dir, "rules", "剧情大纲.md"), 
"""# 剧情大纲

## META

```yaml
schema: feelfish_outline_v1
book:
  title: ""
  genre: ""
  target_readers: ""
  tone_keywords: []
  pov: ""
  tense: ""
  length_type: ""
  target_total_words: 0
  chapter_words_min: 3000
  chapter_words_max: 4500
  subplot_ratio_max: 0.5
world:
  era: ""
  location: ""
  structure: ""
  factions: []
  core_rules: []

power_system:
  name: ""
  levels: []
  costs_and_limits: []
hooks:
  core_hook: ""
  long_term_goal: ""
  early_enemy: ""
```

## 全书主线

（待补充）

## 分卷规划 (Volumes)
建议按“地图/大事件”分卷，每卷约20-50万字。

### 第一卷：[卷名]（新手村/第一张地图）
- **核心目标**：
- **主要反派**：
- **高潮事件**：

## 黄金三章细纲

### 第一章：
- **爽点节奏**：
  - **抑**：
  - **扬**：
  - **爆**：
- **结尾钩子**：

## 进度摘要（机器可读）

追加规则：每写完一章，在此处追加一个 `yaml` 块，且字段顺序保持一致。

```yaml
chapter: <number>
title: "<title>"
beats:
  - "<beat>"
new_lore:
  - "<new_lore>"
character_changes:
  - "<character_change>"
foreshadowing:
  - "<foreshadowing>"
next_goal: "<next_goal>"
```

## 伏笔台账（机器可读）

建议把“埋下的伏笔/承诺/未回收悬念”统一登记，便于长篇回收与一致性检查。

```yaml
- id: "F001"
  setup_chapter: 1
  payoff_chapter: 3
  description: ""
  status: "open"
```
""")

    print("初始化完成。")

def create_new_chapter(base_dir, title):
    chapters_dir = os.path.join(base_dir, "chapters")
    existing = list_md_files(chapters_dir)
    
    # Determine next chapter number
    max_num = 0
    for p in existing:
        n = parse_chapter_number(os.path.basename(p))
        if n is not None and n > max_num:
            max_num = n
    
    next_num = max_num + 1
    filename = f"第{next_num}章：{title}.md"
    filepath = os.path.join(chapters_dir, filename)
    
    content = f"""# 第{next_num}章：{title}

## 本章大纲
- 开篇钩子：
- 核心冲突：
- 结尾悬念：

（正文开始）

"""
    create_file_if_missing(filepath, content)
    print(f"已创建章节：{filepath}")

def has_chapter_hook(content: str):
    tail = content.strip()
    if not tail:
        return False
    tail = tail[-300:]
    hook_markers = ["？", "！", "?", "!", "……", "...", "——", "未完", "待续", "就在这时", "忽然", "下一刻"]
    return any(m in tail for m in hook_markers)

def extract_foreshadow_ledger_yaml(outline_content: str):
    if not outline_content:
        return ""
    m = re.search(r"##\s*伏笔台账（机器可读）[\s\S]*?```yaml\s*([\s\S]*?)\s*```", outline_content)
    return m.group(1) if m else ""

def parse_foreshadow_ledger(ledger_yaml: str):
    items = {}
    if not ledger_yaml.strip():
        return items
    blocks = re.split(r"(?m)^\s*-\s*id\s*:\s*", ledger_yaml)
    for b in blocks[1:]:
        first_line, _, rest = b.partition("\n")
        item_id = first_line.strip().strip("\"' ")
        chunk = rest
        items[item_id] = chunk
    return items

def extract_foreshadow_ids_from_progress_block(progress_yaml: str):
    ids = []
    m = re.search(r"(?m)^\s*foreshadowing\s*:\s*$([\s\S]*?)(?=^\s*\w+\s*:|\Z)", progress_yaml)
    if not m:
        return ids
    block = m.group(1)
    for line in block.splitlines():
        t = line.strip()
        if not t.startswith("-"):
            continue
        text = t.lstrip("-").strip()
        for mm in re.findall(r"\bF\d{3,5}\b", text):
            ids.append(mm)
        mm2 = re.search(r"\bid\s*[:=]\s*\"?([A-Za-z0-9_-]{3,})\"?", text)
        if mm2:
            ids.append(mm2.group(1))
    return ids

def scan_sensitive_terms(content: str, terms):
    found = set()
    if not content:
        return found
    for t in terms:
        if t and t in content:
            found.add(t)
    return found

def approx_word_count_from_text(text: str):
    if not text:
        return 0
    clean_content = text.replace("\r", "")
    count = 0
    token = []
    for ch in clean_content:
        if '\u4e00' <= ch <= '\u9fff':
            if token:
                count += 1
                token.clear()
            count += 1
        elif ch.isalnum() or ch in ("_", "-"):
            token.append(ch)
        else:
            if token:
                count += 1
                token.clear()
    if token:
        count += 1
    return count

def extract_first_screen_text(content: str, max_chars: int = 400):
    if not content:
        return ""
    lines = []
    for line in content.replace("\r", "").split("\n"):
        t = line.strip()
        if not t:
            continue
        if t.startswith("#"):
            continue
        if t.startswith("```") and t.endswith("```"):
            continue
        lines.append(t)
        if sum(len(x) for x in lines) >= max_chars:
            break
    return "\n".join(lines)[:max_chars]

def has_opening_conflict(content: str):
    head = extract_first_screen_text(content, max_chars=450)
    if not head:
        return False
    markers = [
        "追", "杀", "围", "逼", "欠", "债", "退婚", "灭", "辱", "跪", "滚", "死",
        "威胁", "赌", "夺", "抢", "崩", "塌", "爆", "断", "封", "禁", "押",
        "崩溃", "绝望", "危机", "限时", "最后", "必须", "否则", "要命", "来不及",
    ]
    hit = sum(1 for m in markers if m in head)
    return hit >= 2 or ("？" in head) or ("!" in head) or ("！" in head)

def estimate_dialogue_ratio(content: str):
    if not content:
        return 0.0
    text = content.replace("\r", "")
    quote = text.count("“") + text.count("”") + text.count("\"")
    total = max(len(text), 1)
    return quote / total

def count_very_long_lines(content: str, limit: int = 120):
    if not content:
        return 0
    n = 0
    for line in content.replace("\r", "").split("\n"):
        if len(line) >= limit and not line.strip().startswith("```"):
            n += 1
    return n

def detect_filler_overuse(content: str):
    if not content:
        return []
    text = content.replace("\r", "")
    wc = approx_word_count_from_text(text)
    if wc <= 0:
        return []
    phrases = ["不由得", "忍不住", "不禁", "下一刻", "然而", "顿时", "刹那", "仿佛", "似乎"]
    threshold = max(8, int(wc / 800) * 6)
    hits = []
    for p in phrases:
        c = text.count(p)
        if c >= threshold:
            hits.append((p, c))
    return hits

def detect_immersion_breakers(content: str):
    if not content:
        return []
    # Filter words that distance the reader from the experience
    filter_words = ["看到", "看见", "听到", "听见", "感觉到", "觉得", "似乎", "仿佛", "好像"]
    hits = []
    text = content.replace("\r", "")
    for w in filter_words:
        count = text.count(w)
        # Threshold: if a chapter uses "saw/heard/felt" too often, it's telling, not showing.
        if count >= 5: 
            hits.append(f"{w}×{count}")
    return hits

def count_words(directory):
    total_words = 0
    file_stats = []
    
    if not os.path.exists(directory):
        return 0, []

    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith(".md"):
                filepath = os.path.join(root, file)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                        clean_content = content.replace("\r", "")
                        count = 0
                        token = []
                        for ch in clean_content:
                            if '\u4e00' <= ch <= '\u9fff':
                                if token:
                                    count += 1
                                    token.clear()
                                count += 1
                            elif ch.isalnum() or ch in ("_", "-"):
                                token.append(ch)
                            else:
                                if token:
                                    count += 1
                                    token.clear()
                        if token:
                            count += 1
                        total_words += count
                        file_stats.append({"file": file, "words": count})
                except Exception as e:
                    print(f"读取文件出错 {file}: {e}")
    
    return total_words, file_stats

def read_text(file_path: str):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception:
        return ""

def chinese_to_int(s: str):
    s = s.strip()
    if not s:
        return None
    digits = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
    units = {"十": 10, "百": 100, "千": 1000}
    total = 0
    num = 0
    hit = False
    for ch in s:
        if ch in digits:
            num = digits[ch]
            hit = True
        elif ch in units:
            hit = True
            unit = units[ch]
            if num == 0:
                num = 1
            total += num * unit
            num = 0
        else:
            return None
    total += num
    return total if hit else None

def parse_chapter_number(filename: str):
    base = filename[:-3] if filename.lower().endswith(".md") else filename
    m = re.search(r"第\s*([0-9]+)\s*章", base)
    if m:
        return int(m.group(1))
    m = re.search(r"第\s*([一二两三四五六七八九十百千〇零]+)\s*章", base)
    if m:
        return chinese_to_int(m.group(1))
    m = re.search(r"^\s*([0-9]{1,4})\s*[._-]?\s*", base)
    if m:
        return int(m.group(1))
    return None

def extract_title_from_content(content: str):
    for line in content.replace("\r", "").split("\n"):
        t = line.strip()
        if not t:
            continue
        if t.startswith("#"):
            return t.lstrip("#").strip()
        return t[:50]
    return ""

def list_md_files(root_dir: str):
    out = []
    if not os.path.exists(root_dir):
        return out
    for root, dirs, files in os.walk(root_dir):
        for file in files:
            if file.lower().endswith(".md"):
                out.append(os.path.join(root, file))
    return out

def project_check(base_dir: str):
    problems = []
    warnings = []

    required_files = [
        os.path.join(base_dir, "rules", "AI_Engine_Core.md"),
        os.path.join(base_dir, "rules", "Creation_Protocol.md"),
        os.path.join(base_dir, "rules", "剧情大纲.md"),
        os.path.join(base_dir, "rules", "ledger.yaml"),
    ]
    for p in required_files:
        if not os.path.exists(p):
            problems.append(f"缺少文件：{os.path.relpath(p, base_dir)}")

    chapters_dir = os.path.join(base_dir, "chapters")
    roles_dir = os.path.join(base_dir, "roles")
    objects_dir = os.path.join(base_dir, "objects")

    chapter_files = list_md_files(chapters_dir)
    if not chapter_files:
        warnings.append("未发现任何章节文件（chapters 为空）")

    chapter_numbers = {}
    title_map = {}
    empty_chapters = []
    chapter_hook_weak = []
    opening_conflict_weak = []
    dialogue_ratio_weird = []
    long_line_chapters = []
    filler_overuse_chapters = {}
    immersion_breaker_chapters = {}
    sensitive_hits = {}
    sensitive_terms = [
        "未成年性行为",
        "强奸",
        "恋童",
        "毒品",
        "吸毒",
        "赌博",
        "赌球",
        "邪教",
        "恐怖主义",
        "自杀",
        "枪支",
        "炸药",
    ]

    for p in chapter_files:
        rel = os.path.relpath(p, base_dir)
        filename = os.path.basename(p)
        n = parse_chapter_number(filename)
        if n is not None:
            chapter_numbers.setdefault(n, []).append(rel)
        content = read_text(p)
        if content and not has_opening_conflict(content):
            opening_conflict_weak.append(rel)
        if content and not has_chapter_hook(content):
            chapter_hook_weak.append(rel)
        dr = estimate_dialogue_ratio(content)
        if dr <= 0.005:
            dialogue_ratio_weird.append((rel, "对话偏少"))
        if dr >= 0.25:
            dialogue_ratio_weird.append((rel, "对话偏多"))
        ll = count_very_long_lines(content, limit=140)
        if ll >= 8:
            long_line_chapters.append((rel, ll))
        filler_hits = detect_filler_overuse(content)
        if filler_hits:
            filler_overuse_chapters[rel] = filler_hits
        
        immersion_hits = detect_immersion_breakers(content)
        if immersion_hits:
            immersion_breaker_chapters[rel] = immersion_hits

        hit = scan_sensitive_terms(content, sensitive_terms)
        if hit:
            sensitive_hits[rel] = sorted(list(hit))
        if len(content.strip()) < 50:
            empty_chapters.append(rel)
        title = extract_title_from_content(content) or filename[:-3]
        key = title.strip()
        if key:
            title_map.setdefault(key, []).append(rel)

    dup_numbers = {k: v for k, v in chapter_numbers.items() if len(v) > 1}
    if dup_numbers:
        for n, paths in sorted(dup_numbers.items(), key=lambda x: x[0]):
            problems.append(f"章节号重复：第{n}章 -> {', '.join(paths)}")

    nums = sorted([n for n in chapter_numbers.keys() if isinstance(n, int)])
    if nums:
        expected = set(range(nums[0], nums[-1] + 1))
        missing = sorted(expected - set(nums))
        if missing:
            warnings.append("章节号缺失：" + ", ".join([f"第{x}章" for x in missing]))

    dup_titles = {k: v for k, v in title_map.items() if len(v) > 1}
    if dup_titles:
        for t, paths in list(dup_titles.items())[:10]:
            warnings.append(f"章节标题疑似重复：{t} -> {', '.join(paths)}")

    if empty_chapters:
        for rel in empty_chapters[:20]:
            warnings.append(f"章节内容过短：{rel}")

    if chapter_hook_weak:
        for rel in chapter_hook_weak[:20]:
            warnings.append(f"章末钩子疑似偏弱：{rel}（建议结尾留悬念/任务/反转）")

    if opening_conflict_weak:
        for rel in opening_conflict_weak[:20]:
            warnings.append(f"开篇首屏冲突疑似偏弱：{rel}（建议前300字直接上对抗/危机/难题）")

    if dialogue_ratio_weird:
        for rel, msg in dialogue_ratio_weird[:20]:
            warnings.append(f"对话占比提示：{rel}（{msg}）")

    if long_line_chapters:
        for rel, nlines in long_line_chapters[:20]:
            warnings.append(f"手机阅读提示：{rel}（超长行 {nlines} 条，建议多分段）")

    if filler_overuse_chapters:
        for rel, hits in list(filler_overuse_chapters.items())[:10]:
            top = "、".join([f"{p}×{c}" for p, c in hits[:3]])
            warnings.append(f"疑似口水词偏多：{rel}（{top}）")

    if immersion_breaker_chapters:
        for rel, hits in list(immersion_breaker_chapters.items())[:10]:
            top = "、".join(hits[:3])
            warnings.append(f"沉浸感破坏（过滤词过多）：{rel}（{top}，建议改为直接描写动作/环境）")

    if sensitive_hits:
        for rel, hits in list(sensitive_hits.items())[:10]:
            warnings.append(f"疑似敏感/违规风险词：{rel} -> {', '.join(hits)}")

    role_files = list_md_files(roles_dir)
    object_files = list_md_files(objects_dir)
    if not role_files:
        warnings.append("未发现任何角色卡（roles 为空）")
    if not object_files:
        warnings.append("未发现任何设定文件（objects 为空）")

    role_object_texts = []
    for p in role_files + object_files:
        role_object_texts.append((os.path.basename(p)[:-3], read_text(p)))

    term_pattern = re.compile(r"【([^】]{2,20})】")
    terms = {}
    for p in chapter_files:
        rel = os.path.relpath(p, base_dir)
        content = read_text(p)
        for m in term_pattern.findall(content):
            term = m.strip()
            if term:
                terms.setdefault(term, set()).add(rel)

    unlanded = []
    for term, occurs in terms.items():
        hit = False
        for name, text in role_object_texts:
            if term in name or term in text:
                hit = True
                break
        if not hit:
            unlanded.append((term, sorted(list(occurs))))
    if unlanded:
        for term, occurs in unlanded[:30]:
            warnings.append(f"疑似未落盘设定：{term}（出现于 {', '.join(occurs)}）")

    outline_path = os.path.join(base_dir, "rules", "剧情大纲.md")
    outline_content = read_text(outline_path)
    if outline_content:
        if "schema: feelfish_outline_v1" not in outline_content:
            warnings.append("剧情大纲未使用机器可读 schema（建议使用 feelfish_outline_v1）")

        meta_yaml = extract_outline_meta_yaml(outline_content)
        if not meta_yaml.strip():
            warnings.append("剧情大纲缺少 META yaml 块或格式异常")
        else:
            required_meta_keys = ["title", "genre", "pov", "length_type", "target_total_words"]
            missing_meta = [k for k in required_meta_keys if is_yaml_placeholder(meta_yaml, k)]
            if missing_meta:
                warnings.append("剧情大纲 META 仍为占位符：" + "、".join(missing_meta))

        m_main = re.search(r"##\s*全书主线[\s\S]*?(?=^##\s|\Z)", outline_content, flags=re.MULTILINE)
        if m_main:
            main_text = m_main.group(0)
            main_text = re.sub(r"^##\s*全书主线\s*", "", main_text).strip()
            main_text = re.sub(r"\(待补充\)|（待补充）", "", main_text).strip()
            if len(main_text) < 30:
                warnings.append("全书主线内容偏空（建议补一段100字以内的主线梗概）")

        ledger_yaml = extract_foreshadow_ledger_yaml(outline_content)
        ledger_items = parse_foreshadow_ledger(ledger_yaml)
        if nums and not ledger_items:
            warnings.append("存在章节文件但未建立伏笔台账（建议在剧情大纲中补充“伏笔台账（机器可读）”）")

        progress_logs = re.findall(r"```yaml\s*([\s\S]*?)\s*```", outline_content)
        logged_chapters = {}
        referenced_foreshadow_ids = set()
        for block in progress_logs:
            m = re.search(r"^\s*chapter\s*:\s*(\d+)\s*$", block, flags=re.MULTILINE)
            if not m:
                continue
            cnum = int(m.group(1))
            logged_chapters.setdefault(cnum, 0)
            logged_chapters[cnum] += 1
            for fid in extract_foreshadow_ids_from_progress_block(block):
                referenced_foreshadow_ids.add(fid)

        if ledger_items and referenced_foreshadow_ids:
            missing_ids = sorted([x for x in referenced_foreshadow_ids if x not in ledger_items])
            for mid in missing_ids[:20]:
                warnings.append(f"伏笔引用未登记：{mid}（建议补入“伏笔台账（机器可读）”）")

        if ledger_items and nums:
            max_ch = max(nums)
            overdue = []
            for fid, chunk in ledger_items.items():
                m_pay = re.search(r"(?m)^\s*payoff_chapter\s*:\s*(\d+)\s*$", chunk)
                m_status = re.search(r"(?m)^\s*status\s*:\s*\"?([A-Za-z0-9_-]+)\"?\s*$", chunk)
                if not m_pay or not m_status:
                    continue
                payoff = int(m_pay.group(1))
                status = m_status.group(1).strip().lower()
                if payoff <= max_ch and status in ("open", "todo", "pending"):
                    overdue.append(fid)
            for fid in overdue[:20]:
                warnings.append(f"伏笔疑似逾期未回收：{fid}（payoff_chapter 已到达但仍为 open）")

        dup_logs = [k for k, v in logged_chapters.items() if v > 1]
        for cnum in sorted(dup_logs):
            warnings.append(f"进度摘要重复：chapter={cnum} 出现 {logged_chapters[cnum]} 次")

        if nums and logged_chapters:
            max_ch = max(nums)
            max_log = max(logged_chapters.keys())
            if max_log < max_ch:
                warnings.append(f"进度摘要可能落后：最新章节第{max_ch}章，但最新摘要为第{max_log}章")
        if nums and not logged_chapters:
            warnings.append("存在章节文件，但剧情大纲中未发现任何进度摘要 yaml 块")

    return problems, warnings

def extract_outline_meta_yaml(outline_content: str):
    if not outline_content:
        return ""
    m = re.search(r"##\s*META[\s\S]*?```yaml\s*([\s\S]*?)\s*```", outline_content)
    return m.group(1) if m else ""

def is_yaml_placeholder(meta_yaml: str, key: str):
    if not meta_yaml:
        return False
    patterns = [
        rf"^\s*{re.escape(key)}\s*:\s*\"\"\s*$",
        rf"^\s*{re.escape(key)}\s*:\s*0\s*$",
        rf"^\s*{re.escape(key)}\s*:\s*\[\]\s*$",
    ]
    for p in patterns:
        if re.search(p, meta_yaml, flags=re.MULTILINE):
            return True
    return False

def file_exists_and_nonempty(path: str):
    if not os.path.exists(path):
        return False, False
    try:
        return True, os.path.getsize(path) > 0
    except Exception:
        return True, False

def recommend_next_steps(base_dir: str, problems, warnings):
    suggestions = []

    outline_path = os.path.join(base_dir, "rules", "剧情大纲.md")
    outline_content = read_text(outline_path)
    meta_yaml = extract_outline_meta_yaml(outline_content)

    chapters_dir = os.path.join(base_dir, "chapters")
    roles_dir = os.path.join(base_dir, "roles")
    objects_dir = os.path.join(base_dir, "objects")

    has_chapters = len(list_md_files(chapters_dir)) > 0
    has_roles = len(list_md_files(roles_dir)) > 0
    has_objects = len(list_md_files(objects_dir)) > 0

    if problems:
        suggestions.append("先补齐项目必需文件（rules 下的核心协议与大纲）")

    if meta_yaml:
        need_meta = []
        if is_yaml_placeholder(meta_yaml, "title"):
            need_meta.append("书名")
        if is_yaml_placeholder(meta_yaml, "genre"):
            need_meta.append("题材")
        if is_yaml_placeholder(meta_yaml, "pov"):
            need_meta.append("视角")
        if is_yaml_placeholder(meta_yaml, "length_type"):
            need_meta.append("篇幅类型")
        if is_yaml_placeholder(meta_yaml, "target_total_words"):
            need_meta.append("目标字数")
        if need_meta:
            suggestions.append("补齐剧情大纲 META（" + "、".join(need_meta) + "）")
    else:
        suggestions.append("补齐剧情大纲 META（缺少 META yaml 块或格式异常）")

    if not has_chapters:
        suggestions.append("先走“开新书”流程：定篇幅与风格，再写第一章")
    else:
        suggestions.append("写下一章前先生成本章 8-15 条细纲，并标注回收点")

    if not has_roles:
        suggestions.append("创建主角/反派等核心角色卡，写清动机与关系网")
    if not has_objects:
        suggestions.append("补齐世界观与体系边界（等级/代价/限制），避免后文打架")

    help_rules_path = os.path.join(base_dir, "help", "创作规则.md")
    help_style_path = os.path.join(base_dir, "help", "作者文笔设定.md")
    help_tips_path = os.path.join(base_dir, "help", "写作技巧.md")

    help_rules_exists, help_rules_nonempty = file_exists_and_nonempty(help_rules_path)
    help_style_exists, help_style_nonempty = file_exists_and_nonempty(help_style_path)
    help_tips_exists, help_tips_nonempty = file_exists_and_nonempty(help_tips_path)

    if help_rules_exists and not help_rules_nonempty:
        suggestions.append("补充 help/创作规则.md（当前为空，会影响合规与节奏自检）")
    if help_style_exists and not help_style_nonempty:
        suggestions.append("补充 help/作者文笔设定.md（当前为空，会影响文风稳定）")
    if help_tips_exists and not help_tips_nonempty:
        suggestions.append("补充 help/写作技巧.md 或删除空文件，减少噪音")

    suggestions.append("发生新增/死亡/转向等大改动时，同步更新 roles 与进度摘要")

    seen = set()
    out = []
    for s in suggestions:
        if s in seen:
            continue
        seen.add(s)
        out.append(s)
    return out[:5]

def generate_catalog(chapters_dir):
    catalog = []
    if not os.path.exists(chapters_dir):
        return "未找到章节目录"

    for root, dirs, files in os.walk(chapters_dir):
        level = root.replace(chapters_dir, "").count(os.sep)
        indent = "  " * level
        folder_name = os.path.basename(root)
        
        if folder_name != os.path.basename(chapters_dir) and folder_name:
            catalog.append(f"{indent}- **{folder_name}**")
        
        def sort_key(filename: str):
            base = filename[:-3] if filename.lower().endswith(".md") else filename
            digits = []
            cur = []
            for ch in base:
                if ch.isdigit():
                    cur.append(ch)
                else:
                    if cur:
                        digits.append(int("".join(cur)))
                        cur = []
            if cur:
                digits.append(int("".join(cur)))
            return (digits[0] if digits else 10**9, base)

        files.sort(key=sort_key)
        
        for file in files:
            if file.endswith(".md"):
                file_indent = "  " * (level + 1)
                rel_path = os.path.relpath(os.path.join(root, file), start=os.path.dirname(chapters_dir))
                rel_path = rel_path.replace("\\", "/")
                catalog.append(f"{file_indent}- [{file[:-3]}]({rel_path})")
    
    return "\n".join(catalog)

def collect_chapter_metrics(base_dir: str):
    chapters_dir = os.path.join(base_dir, "chapters")
    chapter_files = list_md_files(chapters_dir)

    sensitive_terms = [
        "未成年性行为",
        "强奸",
        "恋童",
        "毒品",
        "吸毒",
        "赌博",
        "赌球",
        "邪教",
        "恐怖主义",
        "自杀",
        "枪支",
        "炸药",
    ]

    items = []
    total_words = 0
    for p in chapter_files:
        rel = os.path.relpath(p, base_dir)
        filename = os.path.basename(p)
        num = parse_chapter_number(filename)
        content = read_text(p)
        words = approx_word_count_from_text(content)
        total_words += words
        items.append({
            "rel": rel,
            "num": num,
            "words": words,
            "opening_ok": has_opening_conflict(content) if content else False,
            "hook_ok": has_chapter_hook(content) if content else False,
            "dialogue_ratio": estimate_dialogue_ratio(content),
            "long_lines": count_very_long_lines(content, limit=140),
            "filler_hits": detect_filler_overuse(content),
            "sensitive_hits": sorted(list(scan_sensitive_terms(content, sensitive_terms))),
        })

    def sort_key(x):
        n = x.get("num")
        return (n if isinstance(n, int) else 10**9, x.get("rel", ""))

    items.sort(key=sort_key)
    return {
        "chapters": items,
        "total_words": total_words,
    }

def build_qidian_quality_report(base_dir: str, problems, warnings):
    outline_path = os.path.join(base_dir, "rules", "剧情大纲.md")
    outline_content = read_text(outline_path)
    meta_yaml = extract_outline_meta_yaml(outline_content)

    required_meta_keys = ["title", "genre", "pov", "length_type", "target_total_words"]
    meta_placeholders = [k for k in required_meta_keys if is_yaml_placeholder(meta_yaml, k)]

    m_main = re.search(r"##\s*全书主线[\s\S]*?(?=^##\s|\Z)", outline_content, flags=re.MULTILINE)
    main_plot_len = 0
    if m_main:
        main_text = m_main.group(0)
        main_text = re.sub(r"^##\s*全书主线\s*", "", main_text).strip()
        main_text = re.sub(r"\(待补充\)|（待补充）", "", main_text).strip()
        main_plot_len = len(main_text)

    has_golden = bool(re.search(r"##\s*黄金三章细纲", outline_content))
    golden_detail = bool(re.search(r"###\s*第一章", outline_content)) and bool(re.search(r"###\s*第二章", outline_content)) and bool(re.search(r"###\s*第三章", outline_content))

    metrics = collect_chapter_metrics(base_dir)
    chapters = metrics["chapters"]

    roles_dir = os.path.join(base_dir, "roles")
    objects_dir = os.path.join(base_dir, "objects")
    has_roles = len(list_md_files(roles_dir)) > 0
    has_objects = len(list_md_files(objects_dir)) > 0

    report = {
        "available": len(chapters) > 0,
        "score": None,
        "summary": [],
        "blockers": [],
        "improvements": [],
        "chapter_overview": [],
    }

    if not chapters:
        report["summary"].append("暂无章节文件，无法生成内容向评分；先写完第1章再运行。")
        return report

    score = 100

    def add_blocker(text: str, penalty: int):
        nonlocal score
        report["blockers"].append(text)
        score -= penalty

    def add_improvement(text: str, penalty: int):
        nonlocal score
        report["improvements"].append(text)
        score -= penalty

    if problems:
        add_blocker("项目结构存在错误项（先清零错误再写作）", 25)

    if meta_placeholders:
        add_blocker("剧情大纲 META 仍为占位符：" + "、".join(meta_placeholders), 12)

    if main_plot_len < 30:
        add_blocker("全书主线梗概偏空（建议补一段100字以内主线梗概）", 12)

    if not has_golden:
        add_blocker("缺少“黄金三章细纲”（起点开篇容错低，建议先补）", 10)
    elif not golden_detail:
        add_improvement("黄金三章细纲不完整（建议补齐一二三章要点与钩子）", 6)

    if not has_roles:
        add_improvement("roles 为空（主角/反派动机与关系易漂）", 6)
    if not has_objects:
        add_improvement("objects 为空（体系边界缺失，后文容易打架）", 6)

    sensitive_warning = [w for w in warnings if "疑似敏感/违规风险词" in w]
    if sensitive_warning:
        add_blocker("章节存在疑似敏感/违规风险词（建议先替换/弱化表达）", 30)

    early = [c for c in chapters if c.get("num") in (1, 2, 3)]
    if not early:
        early = chapters[:3]

    for c in early:
        num = c.get("num")
        label = f"第{num}章" if isinstance(num, int) else c.get("rel")
        if c.get("words", 0) < 2200:
            add_improvement(f"{label} 字数偏少（建议≥3000字，起点首批更抗打）", 4)
        if not c.get("opening_ok"):
            if c.get("num") == 1:
                add_blocker(f"{label} 首屏冲突偏弱（前300字需危机/对抗/难题）", 18)
            else:
                add_improvement(f"{label} 首屏冲突偏弱（建议前300字直接起事）", 6)
        if not c.get("hook_ok"):
            if c.get("num") == 1:
                add_blocker(f"{label} 章末钩子偏弱（结尾必须留悬念/任务/反转）", 16)
            else:
                add_improvement(f"{label} 章末钩子偏弱（建议结尾留悬念/任务/反转）", 6)

        dr = c.get("dialogue_ratio", 0.0)
        if dr <= 0.005:
            add_improvement(f"{label} 对话偏少（可用对话承载冲突/信息）", 2)
        if dr >= 0.25:
            add_improvement(f"{label} 对话偏多（注意叙事推进与信息密度）", 2)
        if (c.get("long_lines") or 0) >= 8:
            add_improvement(f"{label} 超长行偏多（手机阅读建议多分段）", 2)
        if c.get("filler_hits"):
            top = "、".join([f"{p}×{n}" for p, n in c.get("filler_hits")[:2]])
            add_improvement(f"{label} 口水词偏多（{top}）", 2)
        if c.get("sensitive_hits"):
            add_blocker(f"{label} 命中敏感词：{', '.join(c.get('sensitive_hits'))}", 18)

    hook_ok = sum(1 for c in chapters if c.get("hook_ok"))
    opening_ok = sum(1 for c in chapters if c.get("opening_ok"))
    long_line_bad = sum(1 for c in chapters if (c.get("long_lines") or 0) >= 8)
    filler_bad = sum(1 for c in chapters if c.get("filler_hits"))

    report["chapter_overview"] = [
        f"章节数：{len(chapters)}",
        f"总字数：{metrics['total_words']}",
        f"首屏冲突合格：{opening_ok}/{len(chapters)}",
        f"章末钩子合格：{hook_ok}/{len(chapters)}",
        f"手机阅读风险章数：{long_line_bad}/{len(chapters)}",
        f"口水词偏多章数：{filler_bad}/{len(chapters)}",
    ]

    score = max(0, min(100, score))
    report["score"] = score

    if score >= 85:
        report["summary"].append("整体接近可投递的开篇强度；继续按“黄金三章+伏笔台账”稳步推进。")
    elif score >= 70:
        report["summary"].append("开篇已具雏形，但仍有明显掉量点；建议先回炉前3章。")
    else:
        report["summary"].append("当前开篇强度不足；建议先补齐大纲与第1章首屏/钩子后再扩写。")

    seen = set()
    dedup_blockers = []
    for x in report["blockers"]:
        if x in seen:
            continue
        seen.add(x)
        dedup_blockers.append(x)
    report["blockers"] = dedup_blockers

    seen = set()
    dedup_improvements = []
    for x in report["improvements"]:
        if x in seen:
            continue
        seen.add(x)
        dedup_improvements.append(x)
    report["improvements"] = dedup_improvements

    return report

def print_qidian_quality_report(report):
    print("\n[起点质量报告]")
    if not report.get("available"):
        for s in report.get("summary", []):
            print(f"- {s}")
        return

    print(f"综合评分（粗略）：{report.get('score', 0)}/100")
    for x in report.get("chapter_overview", []):
        print(f"- {x}")
    for s in report.get("summary", []):
        print(f"- {s}")

    blockers = report.get("blockers", [])
    if blockers:
        print("\n[优先回炉（阻断项）]")
        for b in blockers[:12]:
            print(f"- {b}")

    improvements = report.get("improvements", [])
    if improvements:
        print("\n[改进项（Top）]")
        for i in improvements[:12]:
            print(f"- {i}")

def generate_resume_context(base_dir):
    # 1. Get Project Stats
    total_words, _ = count_words(os.path.join(base_dir, "chapters"))
    
    # 2. Get Latest Chapter
    chapters_dir = os.path.join(base_dir, "chapters")
    chapter_files = list_md_files(chapters_dir)
    latest_chapter = "无"
    latest_num = 0
    if chapter_files:
        sorted_files = []
        for p in chapter_files:
            n = parse_chapter_number(os.path.basename(p))
            if n is not None:
                sorted_files.append((n, p))
        sorted_files.sort(key=lambda x: x[0])
        if sorted_files:
            latest_num, latest_path = sorted_files[-1]
            title = extract_title_from_content(read_text(latest_path))
            latest_chapter = f"第{latest_num}章 {title}"

    # 3. Get Outline Meta
    outline_path = os.path.join(base_dir, "rules", "剧情大纲.md")
    outline_content = read_text(outline_path)
    book_title = "未命名"
    genre = "未设定"
    
    m_title = re.search(r"title:\s*(?:[\"'](.*?)[\"']|([^#\r\n]+))", outline_content)
    if m_title:
        t = m_title.group(1) or m_title.group(2)
        if t:
            book_title = t.strip()

    msg = []
    msg.append(f"【写作上下文恢复】")
    msg.append(f"当前书名：{book_title}")
    msg.append(f"最新进度：{latest_chapter}")
    
    # Simple stats
    roles_count = len(list_md_files(os.path.join(base_dir, "roles")))
    objects_count = len(list_md_files(os.path.join(base_dir, "objects")))
    
    ledger_path = os.path.join(base_dir, "rules", "ledger.yaml")
    ledger_summary = "台账未建立"
    if os.path.exists(ledger_path):
        ledger_summary = "台账已就绪"
        
    msg.append(f"档案统计：角色 {roles_count} 个，设定 {objects_count} 条，{ledger_summary}")
    msg.append(f"")
    msg.append(f"我是你的小说创作助手。已加载所有规则、大纲与台账。")
    msg.append(f"请指示下一步行动（如：继续写第 {latest_num + 1} 章，或修改大纲）。")
    
    return "\n".join(msg)

def parse_ledger_simple(content):
    """
    Simple regex parser for ledger.yaml when PyYAML is missing.
    Returns a dict with 'currency' and 'items' keys (lists of dicts).
    """
    data = {"currency": [], "items": []}
    
    # Extract Currency Block
    currency_block_match = re.search(r"(?m)^currency:\s*\n((?:(?!^items:|^\w+:).*\n?)*)", content)
    if currency_block_match:
        block = currency_block_match.group(1)
        # Naive parsing: look for - owner: ... amount: ...
        entries = re.split(r"(?m)^\s*-\s*", block)
        for entry in entries:
            if not entry.strip(): continue
            item = {}
            for line in entry.splitlines():
                parts = line.split(":", 1)
                if len(parts) == 2:
                    k, v = parts[0].strip(), parts[1].strip().strip('"\'')
                    item[k] = v
            if item: data["currency"].append(item)

    # Extract Items Block
    items_block_match = re.search(r"(?m)^items:\s*\n((?:(?!^factions:|^\w+:).*\n?)*)", content)
    if items_block_match:
        block = items_block_match.group(1)
        entries = re.split(r"(?m)^\s*-\s*", block)
        for entry in entries:
            if not entry.strip(): continue
            item = {}
            for line in entry.splitlines():
                parts = line.split(":", 1)
                if len(parts) == 2:
                    k, v = parts[0].strip(), parts[1].strip().strip('"\'')
                    item[k] = v
            if item: data["items"].append(item)
            
    return data

def check_assets(base_dir):
    """
    自动检查资产与交易状态
    1. 读取 ledger.yaml 中的 currency 和 items
    2. 读取主角角色卡中的【财富与资产】
    3. 扫描最新章节的潜在交易关键词
    """
    print("\n=== 💰 资产与交易检查 ===")
    
    # 1. Load Ledger
    ledger_path = os.path.join(base_dir, "rules", "ledger.yaml")
    ledger_data = {"currency": [], "items": []}
    
    if os.path.exists(ledger_path):
        try:
            content = read_text(ledger_path)
            if HAS_YAML:
                ledger_data = yaml.safe_load(content) or ledger_data
            else:
                ledger_data = parse_ledger_simple(content)
        except Exception as e:
            print(f"[警告] 台账解析失败: {e}")

    # Display Currency
    currencies = ledger_data.get("currency", [])
    if currencies:
        print("\n[Ledger 台账记录 - 资金]")
        for c in currencies:
            owner = c.get("owner", "未知")
            amt = c.get("amount", "0")
            update = c.get("last_updated", "")
            print(f"  • {owner}: {amt} (更新于: {update})")
    else:
        print("\n[Ledger 台账记录 - 资金]\n  (暂无记录，请在 rules/ledger.yaml 中添加 currency 字段)")

    # Display Items (Owner=主角)
    items = ledger_data.get("items", [])
    protagonist_items = [i for i in items if "主角" in str(i.get("owner", "")) or "陈默" in str(i.get("owner", ""))]
    if protagonist_items:
        print("\n[Ledger 台账记录 - 核心道具]")
        for i in protagonist_items:
            name = i.get("name", "未命名")
            status = i.get("status", "active")
            print(f"  • {name} [{status}]")

    # 2. Check Role Card
    roles_dir = os.path.join(base_dir, "roles", "主角阵营")
    role_files = list_md_files(roles_dir)
    # 假设第一个文件是主角，或者查找文件名包含“主角”或“陈默”的文件
    target_role = None
    for p in role_files:
        if "陈默" in p or "主角" in p:
            target_role = p
            break
    if not target_role and role_files:
        target_role = role_files[0]
        
    if target_role:
        print(f"\n[角色卡快照: {os.path.basename(target_role)}]")
        content = read_text(target_role)
        # Extract 财富与资产 section
        m = re.search(r"##\s*财富与资产([\s\S]*?)(?=^##|\Z)", content, re.MULTILINE)
        if m:
            print(m.group(1).strip())
        else:
            print("  (未找到“财富与资产”章节)")
    
    # 3. Scan Latest Chapter for Transaction Keywords
    chapters_dir = os.path.join(base_dir, "chapters")
    chapter_files = list_md_files(chapters_dir)
    if chapter_files:
        # Sort by chapter number
        sorted_files = []
        for p in chapter_files:
            n = parse_chapter_number(os.path.basename(p))
            if n is not None:
                sorted_files.append((n, p))
        sorted_files.sort(key=lambda x: x[0])
        
        if sorted_files:
            latest_num, latest_path = sorted_files[-1]
            content = read_text(latest_path)
            
            # Keywords
            keywords = ["灵石", "金币", "银两", "支付", "花费", "购买", "出售", "获得", "奖励", "储物袋"]
            hits = []
            for k in keywords:
                count = content.count(k)
                if count > 0:
                    hits.append(f"{k}×{count}")
            
            print(f"\n[最新章节扫描: 第{latest_num}章]")
            if hits:
                print(f"  发现潜在交易关键词: {', '.join(hits)}")
                print("  👉 请确认 ledger.yaml 与 角色卡 是否已更新上述变动。")
            else:
                print("  未发现明显交易关键词。")

def export_context(base_dir):
    """
    将所有章节内容按顺序合并到一个文件，方便 AI 一次性读取。
    """
    chapters_dir = os.path.join(base_dir, "chapters")
    chapter_files = list_md_files(chapters_dir)
    
    if not chapter_files:
        print("未发现章节文件，无法导出。")
        return

    # Sort
    sorted_files = []
    for p in chapter_files:
        n = parse_chapter_number(os.path.basename(p))
        if n is not None:
            sorted_files.append((n, p))
    sorted_files.sort(key=lambda x: x[0])
    
    # 也可以包含没有序号的文件，放在最后
    mapped_paths = set(p for n, p in sorted_files)
    others = [p for p in chapter_files if p not in mapped_paths]
    others.sort()
    
    final_list = [p for n, p in sorted_files] + others
    
    output_path = os.path.join(base_dir, "_context_export.txt")
    
    print(f"正在导出 {len(final_list)} 个章节...")
    
    with open(output_path, 'w', encoding='utf-8') as out_f:
        out_f.write(f"# 全书内容导出\n")
        out_f.write(f"生成时间: {os.path.basename(base_dir)}\n\n")
        
        for p in final_list:
            rel_name = os.path.basename(p)
            content = read_text(p)
            out_f.write(f"\n{'='*40}\n")
            out_f.write(f"文件: {rel_name}\n")
            out_f.write(f"{'='*40}\n\n")
            out_f.write(content)
            out_f.write("\n\n")
            
    print(f"导出成功！文件路径：{output_path}")
    print("提示：您可以让 AI 读取此文件以进行全书分析、角色提取或大纲梳理。")

class AI_Detector:
    def __init__(self, base_dir):
        self.base_dir = base_dir
        self.knowledge_path = os.path.join(base_dir, "rules", "Anti_AI_Knowledge.md")
        self.bad_words = self._load_bad_words()

    def _load_bad_words(self):
        default_words = [
            "紧接着", "随即", "旋即", "然而", "毋庸置疑", "值得注意的是", "总而言之", "综上所述",
            "一抹", "一丝", "难以言喻", "无法形容", "不仅仅是", "更是",
            "不由得", "忍不住", "不禁", "下一刻", "顿时", "刹那", "仿佛", "似乎",
            "深吸一口气", "嘴角勾起", "眉头紧锁", "眼中闪过", "心中暗道"
        ]
        if not os.path.exists(self.knowledge_path):
            return default_words
        
        try:
            content = read_text(self.knowledge_path)
            custom_words = []
            # Extract bullet points
            matches = re.findall(r"-\s*\*\*([^\*]+)\*\*", content)
            for m in matches:
                # Split by / or 、 if multiple words
                parts = re.split(r"[、/]", m)
                custom_words.extend([p.strip() for p in parts if p.strip()])
            
            # Also look for simple lists
            simple_matches = re.findall(r"-\s*([^:\n]+)$", content, re.MULTILINE)
            for m in simple_matches:
                custom_words.append(m.strip())
                
            return list(set(default_words + custom_words))
        except Exception:
            return default_words

    def check(self, text):
        if not text:
            return 0, ["无内容"]
            
        score = 0
        reasons = []
        
        # 1. Vocabulary Check
        hits = []
        for word in self.bad_words:
            if not word: continue
            count = text.count(word)
            if count > 0:
                hits.append(f"{word}×{count}")
                score += count * 2  # Each AI word adds 2 points
        
        if hits:
            reasons.append(f"AI常用词: {', '.join(hits[:5])} 等")

        # 2. Sentence Length Variance Check (AI often produces uniform sentence lengths)
        sentences = re.split(r"[。！？!?]", text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 2]
        
        if sentences:
            lengths = [len(s) for s in sentences]
            avg_len = sum(lengths) / len(lengths)
            variance = sum((l - avg_len) ** 2 for l in lengths) / len(lengths)
            stdev = variance ** 0.5
            
            if stdev < 8 and len(sentences) > 10:
                score += 15
                reasons.append(f"句式过于整齐 (标准差 {stdev:.1f} < 8.0)")

        # 3. Logic Connectors Density
        connectors = ["因此", "所以", "然而", "但是", "不过", "此外", "另外"]
        conn_count = sum(text.count(c) for c in connectors)
        if len(text) > 0 and (conn_count / len(text)) > 0.005: # High density
            score += 10
            reasons.append("逻辑连接词密度过高")

        return min(100, score), reasons

class Auto_Refiner:
    def __init__(self, base_dir):
        self.base_dir = base_dir
        self.detector = AI_Detector(base_dir)

    def humanize(self, text):
        """
        Simple rule-based humanization preview.
        Real implementation would use LLM, here we simulate by flagging/removing.
        """
        new_text = text
        report = []
        
        # 1. Remove "Filter Words" (Sensory Injection)
        filters = ["看到", "看见", "听到", "听见", "感觉到", "觉得"]
        for w in filters:
            if w in new_text:
                new_text = new_text.replace(w, "") # Naive removal for demo
                report.append(f"移除感官过滤词 '{w}'")

        # 2. Break Long Sentences (Simulation)
        # (Complex logic omitted, just a placeholder)
        
        return new_text, True, report

class Knowledge_Updater:
    def __init__(self, base_dir):
        self.path = os.path.join(base_dir, "rules", "Anti_AI_Knowledge.md")

    def learn(self, new_tips):
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        entry = f"\n- [{timestamp}] {new_tips}"
        
        if not os.path.exists(self.path):
            with open(self.path, 'w', encoding='utf-8') as f:
                f.write("# 反 AI 知识库\n\n## 自动学习记录\n")
        
        with open(self.path, 'a', encoding='utf-8') as f:
            f.write(entry)
        print(f"知识库已更新: {new_tips}")

def main():
    parser = argparse.ArgumentParser(description="FeelFish Lite 工具箱 (Trae版)")
    parser.add_argument("--init", action="store_true", help="初始化目录结构与默认大纲模板")
    parser.add_argument("--new-chapter", metavar="TITLE", help="创建下一章文件（自动编号）")
    parser.add_argument("--stats", action="store_true", help="仅统计字数")
    parser.add_argument("--catalog", action="store_true", help="仅生成目录 CATALOG.md")
    parser.add_argument("--check", action="store_true", help="仅执行项目检查与下一步建议")
    parser.add_argument("--resume", action="store_true", help="生成上下文恢复提示（用于启动时）")
    parser.add_argument("--assets", action="store_true", help="检查资产与交易变动")
    parser.add_argument("--export-context", action="store_true", help="将所有章节导出为单一文本文件")
    parser.add_argument("--check-ai", metavar="PATH", help="检测指定文件或目录的 AI 生成率")
    parser.add_argument("--learn", metavar="TIP", help="向反AI知识库添加新技巧")

    args = parser.parse_args()
    base_dir = os.getcwd()
    chapters_dir = os.path.join(base_dir, "chapters")

    run_all = not any([args.init, args.new_chapter, args.stats, args.catalog, args.check, args.resume, args.assets, args.export_context, args.check_ai, args.learn])

    if args.init:
        init_project(base_dir)
        return

    if args.new_chapter:
        create_new_chapter(base_dir, args.new_chapter)
        return

    print("=== FeelFish Lite 工具箱 (Trae版) ===")

    if args.stats or run_all:
        total, stats = count_words(chapters_dir)
        print(f"\n[统计结果]")
        print(f"当前全书总字数：{total}")
        print("-" * 30)
        for stat in stats:
            print(f"{stat['file']}: {stat['words']} 字")
        
    if args.catalog or run_all:
        catalog_content = "# 小说目录\n\n> 本目录由 writer_tools.py 自动生成\n\n" + generate_catalog(chapters_dir)
        catalog_path = os.path.join(base_dir, "CATALOG.md")

        try:
            with open(catalog_path, 'w', encoding='utf-8') as f:
                f.write(catalog_content)
            print(f"\n[目录生成]")
            print(f"已更新目录文件：CATALOG.md")
        except Exception as e:
            print(f"写入目录文件失败: {e}")

    if args.check:
        problems, warnings = project_check(base_dir)
        print(f"\n[项目检查]")
        if not problems and not warnings:
            print("未发现问题")
        else:
            if problems:
                print("错误：")
                for p in problems:
                    print(f"- {p}")
            if warnings:
                print("警告：")
                for w in warnings:
                    print(f"- {w}")

        suggestions = recommend_next_steps(base_dir, problems, warnings)
        if suggestions:
            print(f"\n[下一步建议]")
            for s in suggestions:
                print(f"- {s}")
        report = build_qidian_quality_report(base_dir, problems, warnings)
        print_qidian_quality_report(report)
        return

    if args.resume:
        print(generate_resume_context(base_dir))
        return

    if args.assets:
        check_assets(base_dir)
        return

    if args.export_context:
        export_context(base_dir)
        return

    if args.learn:
        updater = Knowledge_Updater(base_dir)
        updater.learn(args.learn)
        return

    if args.check_ai:
        target = args.check_ai
        if not os.path.exists(target):
            # Try to resolve relative to chapters if just a number or filename
            if target.isdigit():
                files = list_md_files(chapters_dir)
                for f in files:
                    if parse_chapter_number(os.path.basename(f)) == int(target):
                        target = f
                        break
            else:
                target = os.path.join(chapters_dir, target)
        
        if not os.path.exists(target):
            print(f"未找到文件或目录：{args.check_ai}")
            return

        detector = AI_Detector(base_dir)
        refiner = Auto_Refiner(base_dir)
        updater = Knowledge_Updater(base_dir)
        
        targets = []
        if os.path.isfile(target):
            targets.append(target)
        else:
            targets = list_md_files(target)

        print(f"\n=== AI 生成率检测 ({len(targets)} 文件) ===")
        for path in targets:
            rel = os.path.relpath(path, base_dir)
            content = read_text(path)
            score, reasons = detector.check(content)
            
            status = "✅ 安全"
            if score > 40: status = "⚠️ 疑似AI (需优化)"
            if score > 70: status = "🚨 高度AI (必须重写)"
            
            print(f"\n📄 {rel}")
            print(f"  • AI特征分: {score}/100 [{status}]")
            if reasons:
                print(f"  • 扣分项: {', '.join(reasons)}")
            
            if score > 40:
                print("  [自动优化建议]")
                _, _, report = refiner.humanize(content)
                for r in report:
                    print(f"    - {r}")
                print("  (运行优化命令可应用更改 - 当前仅预览)")
                
                # Auto-learning trigger simulation
                if score > 60:
                    print("  [触发主动学习]")
                    new_tip = f"发现高风险模式 (Score {score}) in {os.path.basename(path)}"
                    updater.learn(new_tip)

if __name__ == "__main__":
    main()
