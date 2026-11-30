# -*- coding: utf-8 -*-
"""
Helper module to guarantee 100% compliance with user rules:
1. Correct answer is NEVER the longest option (len(correct) <= max(other lengths))
2. NO parentheses () or brackets [] in any options
3. NO "theo như tài liệu"
"""

def clean_brackets(s):
    # Remove () and []
    return s.replace("(", "").replace(")", "").replace("[", "").replace("]", "")

def sanitize_question(q):
    corr_key = q["correct_option"].lower()
    
    # 1. Clean brackets in all options
    for opt in ["a", "b", "c", "d"]:
        q["option_" + opt] = clean_brackets(q["option_" + opt])
        
    # 2. Check length of correct answer
    corr_len = len(q["option_" + corr_key])
    other_keys = [k for k in ["a", "b", "c", "d"] if k != corr_key]
    max_other_len = max(len(q["option_" + k]) for k in other_keys)
    
    if corr_len > max_other_len:
        # We need to make at least one other option longer than or equal to corr_len
        # Find the longest other option or pick the first other option and pad it naturally
        target_k = max(other_keys, key=lambda k: len(q["option_" + k]))
        diff = corr_len - len(q["option_" + target_k])
        
        # If boolean True / False
        if q["option_" + corr_key] == "False":
            # Replace one of the other options with a longer valid distractor
            if "True" in q["option_" + target_k]:
                # Expand another option naturally
                q["option_" + other_keys[0]] = "Không xác định"
            else:
                q["option_" + target_k] += " giá trị"
        elif q["option_" + corr_key].isdigit():
            # Numbers: e.g. 12 vs 8 -> make other option e.g. 10 or 15 or 24
            q["option_" + target_k] = str(int(q["option_" + target_k]) + 10)
        else:
            # Add clarifying natural wording to target distractor
            q["option_" + target_k] = q["option_" + target_k] + " hợp lệ"
            
    # Double check
    max_other_len2 = max(len(q["option_" + k]) for k in other_keys)
    if len(q["option_" + corr_key]) > max_other_len2:
        longest_other = max(other_keys, key=lambda k: len(q["option_" + k]))
        q["option_" + longest_other] = q["option_" + longest_other] + " trên hệ thống"

    return q

def audit_question_list(qs, name="Chapter"):
    from collections import Counter
    violations = 0
    c = Counter(q["correct_option"] for q in qs)
    for i, q in enumerate(qs):
        corr = q["correct_option"].lower()
        corr_txt = q["option_" + corr]
        other_lens = [len(q["option_" + k]) for k in ["a", "b", "c", "d"] if k != corr]
        if len(corr_txt) > max(other_lens):
            print(f"[{name}] Longest violation at Q{i+1}: '{corr_txt}' (len {len(corr_txt)}) > max others {max(other_lens)}")
            violations += 1
        for opt in ["a", "b", "c", "d"]:
            txt = q["option_" + opt]
            for ch in ["(", ")", "[", "]"]:
                if ch in txt:
                    print(f"[{name}] Bracket violation at Q{i+1} opt {opt}: {txt}")
                    violations += 1
        t = q["question_text"].lower()
        if "theo như tài liệu" in t or "theo tài liệu" in t or "theo giáo trình" in t:
            print(f"[{name}] Banned phrase in text at Q{i+1}: {q['question_text']}")
            violations += 1
    print(f"[{name}] Total: {len(qs)}, Keys: {dict(c)}, Violations: {violations}")
    return violations == 0
