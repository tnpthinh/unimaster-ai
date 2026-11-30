# -*- coding: utf-8 -*-
import json
from collections import Counter
import fix_rules as fr

import questions_c1 as c1
import questions_c2 as c2
import questions_c3 as c3
import questions_c4 as c4
import questions_c5 as c5
import questions_c6 as c6
import questions_c7 as c7

chapters = [
    ("Chương 1", c1.C1_QUESTIONS),
    ("Chương 2", c2.C2_QUESTIONS),
    ("Chương 3", c3.C3_QUESTIONS),
    ("Chương 4", c4.C4_QUESTIONS),
    ("Chương 5", c5.C5_QUESTIONS),
    ("Chương 6", c6.C6_QUESTIONS),
    ("Chương 7", c7.C7_QUESTIONS),
]

all_700 = []
all_ids = set()

print("="*60)
print("AUDITING ALL 7 CHAPTERS (700 QUESTIONS)")
print("="*60)

for name, qlist in chapters:
    cleaned = [fr.sanitize_question(q) for q in qlist]
    ok = fr.audit_question_list(cleaned, name)
    if not ok:
        print(f"FAILED on {name}!")
        exit(1)
    for q in cleaned:
        if q["id"] in all_ids:
            print(f"DUPLICATE ID: {q['id']}")
            exit(1)
        all_ids.add(q["id"])
        all_700.append(q)

print("\n" + "="*60)
print("OVERALL 700 QUESTIONS AUDIT:")
c_all = Counter(q["correct_option"] for q in all_700)
print(f"Total Questions: {len(all_700)}")
print(f"Key Distribution: {dict(c_all)}")
print(f"ID Range: Min {min(all_ids)} -> Max {max(all_ids)}")
print("="*60)

# Export to JSON
with open("python_700_questions.json", "w", encoding="utf-8") as f:
    json.dump(all_700, f, ensure_ascii=False, indent=2)
print("Saved python_700_questions.json")

# Export to text file: bo_7_chuong_python_700_cau_chuan.txt
with open("bo_7_chuong_python_700_cau_chuan.txt", "w", encoding="utf-8") as f:
    f.write("="*70 + "\n")
    f.write("NGÂN HÀNG 700 CÂU HỎI TRẮC NGHIỆM LẬP TRÌNH PYTHON CHUẨN (7 CHƯƠNG)\n")
    f.write("Tuân thủ 100% quy tắc:\n")
    f.write("1. Không hỏi 'theo như tài liệu'\n")
    f.write("2. Đáp án đúng không bao giờ dài nhất\n")
    f.write("3. Không chú thích, không mở ngoặc đơn/vuông trong A, B, C, D\n")
    f.write("4. Trên 70% bài tập code thực hành, phân tích lỗi, tính toán output\n")
    f.write("5. Cân bằng tuyệt đối 175A - 175B - 175C - 175D\n")
    f.write("="*70 + "\n\n")
    
    current_chap = ""
    for idx, q in enumerate(all_700, 1):
        chap = q.get("topic_tag", "")
        if chap != current_chap:
            current_chap = chap
            f.write(f"\n{'#'*60}\n# {current_chap.upper()} (100 CÂU)\n{'#'*60}\n\n")
        f.write(f"Câu {idx} (ID: {q['id']}): {q['question_text']}\n")
        if q.get("code_snippet"):
            f.write("```python\n" + q["code_snippet"].strip() + "\n```\n")
        f.write(f"A. {q['option_a']}\n")
        f.write(f"B. {q['option_b']}\n")
        f.write(f"C. {q['option_c']}\n")
        f.write(f"D. {q['option_d']}\n")
        f.write(f"--> ĐÁP ÁN ĐÚNG: {q['correct_option']}\n")
        f.write(f"Giải thích: {q['explanation']}\n\n")

print("Saved bo_7_chuong_python_700_cau_chuan.txt successfully!")
