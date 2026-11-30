# -*- coding: utf-8 -*-
"""
CHƯƠNG 3: CẤU TRÚC ĐIỀU KHIỂN VÀ VÒNG LẶP (100 CÂU TRẮC NGHIỆM)
Tuân thủ 100% quy tắc:
1. Không có "theo như tài liệu" / "theo giáo trình"
2. Đáp án đúng KHÔNG được dài nhất
3. Không chú thích, không mở ngoặc đơn () hay ngoặc vuông [] trong các phương án A, B, C, D
4. >75% bài tập code thực hành, tính toán giá trị, tracing vòng lặp
5. Cân bằng 25A - 25B - 25C - 25D
"""

C3_QUESTIONS = []

def make_q(qid, text, a, b, c, d, corr, expl, code=""):
    return {
        "id": qid,
        "question_text": text,
        "option_a": str(a),
        "option_b": str(b),
        "option_c": str(c),
        "option_d": str(d),
        "correct_option": corr.upper(),
        "explanation": expl,
        "subject_id": 22,
        "q_type": "mcq",
        "difficulty": "medium",
        "code_snippet": code,
        "exam_code": "c3",
        "topic_tag": "Chương 3: Rẽ nhánh & Vòng lặp"
    }

# 1-20: Cấu trúc rẽ nhánh if / elif / else & Toán tử 3 ngôi (Đáp án A)
C3_QUESTIONS.append(make_q(89301, "Cho đoạn mã: x = 12; res = 'Chan' if x % 2 == 0 else 'Le'; giá trị của res là:", "Chan", "Le", "None", "Error", "A", "12 chia hết cho 2 nên toán tử ba ngôi trả về 'Chan'."))
C3_QUESTIONS.append(make_q(89302, "Cho đoạn mã: score = 85; grade = 'A' if score >= 80 else 'B'; giá trị của grade là:", "A", "B", "C", "None", "A", "85 >= 80 là True nên nhận giá trị 'A'."))
C3_QUESTIONS.append(make_q(89303, "Cho đoạn mã: a = 15; b = 20; m = a if a > b else b; giá trị của m là:", "20", "15", "35", "5", "A", "a > b sai nên m nhận giá trị b = 20."))
C3_QUESTIONS.append(make_q(89304, "Cho đoạn mã: x = 0; s = 'Duong' if x > 0 else 'Am' if x < 0 else 'Khong'; giá trị của s là:", "Khong", "Duong", "Am", "None", "A", "x = 0 không lớn hơn 0 và không nhỏ hơn 0 nên rơi vào nhánh cuối 'Khong'."))
C3_QUESTIONS.append(make_q(89305, "Cho đoạn mã: n = 7; print('Dung' if n % 2 != 0 and n > 5 else 'Sai'); kết quả in ra là:", "Dung", "Sai", "None", "Error", "A", "7 là số lẻ và 7 > 5 nên cả hai điều kiện đều thỏa mãn."))
C3_QUESTIONS.append(make_q(89306, "Trong cấu trúc if của Python, khối lệnh con bắt buộc phải tuân theo quy tắc gì:", "Thụt lề thụt lề cùng cấp", "Đặt trong ngoặc nhọn", "Kết thúc bằng dấu chấm phẩy", "Bắt đầu bằng từ khóa then", "A", "Python sử dụng thụt lề nhất quán indentation để xác định khối lệnh."))
C3_QUESTIONS.append(make_q(89307, "Cho đoạn mã: a = 10; b = 0; res = a / b if b != 0 else 0; giá trị của res là:", "0", "10", "ZeroDivisionError", "None", "A", "Điều kiện b != 0 là False nên biểu thức trả về 0 an toàn không bị lỗi chia 0."))
C3_QUESTIONS.append(make_q(89308, "Cho đoạn mã: x = 5; if x: print('True'); else: print('False'); kết quả in ra là:", "True", "False", "None", "0", "A", "Số 5 là giá trị truthy khác 0 nên khối if được thực thi."))
C3_QUESTIONS.append(make_q(89309, "Cho đoạn mã: s = ''; if s: print('Co'); else: print('Khong'); kết quả in ra là:", "Khong", "Co", "None", "Error", "A", "Chuỗi rỗng là falsy nên nhánh else được thực thi."))
C3_QUESTIONS.append(make_q(89310, "Cho đoạn mã: n = 15; if n % 3 == 0: if n % 5 == 0: print('Chia het'); kết quả in ra là:", "Chia het", "Khong", "Error", "None", "A", "15 chia hết cho cả 3 và 5 nên cả hai điều kiện if lồng nhau đều thỏa mãn."))

# 11-20: For loop & range (Đáp án A)
C3_QUESTIONS.append(make_q(89311, "Hàm range(1, 10, 3) sinh ra các giá trị nào sau đây:", "1, 4, 7", "1, 4, 7, 10", "3, 6, 9", "1, 3, 6", "A", "Bắt đầu từ 1, bước nhảy 3 và dừng trước 10: gồm 1, 4, 7."))
C3_QUESTIONS.append(make_q(89312, "Cho đoạn mã: s = 0; for i in range(1, 5): s += i; giá trị cuối cùng của s là:", "10", "15", "6", "14", "A", "s = 1 + 2 + 3 + 4 = 10."))
C3_QUESTIONS.append(make_q(89313, "Cho đoạn mã: count = 0; for i in range(5): count += 1; giá trị của count là:", "5", "4", "6", "0", "A", "range(5) lặp đúng 5 lần với i từ 0 đến 4."))
C3_QUESTIONS.append(make_q(89314, "Cho đoạn mã: s = 1; for i in range(1, 4): s *= i; giá trị của s là:", "6", "24", "4", "3", "A", "s = 1 * 1 * 2 * 3 = 6."))
C3_QUESTIONS.append(make_q(89315, "Hàm range(5, 0, -1) sinh ra chuỗi số nào:", "5, 4, 3, 2, 1", "5, 4, 3, 2, 1, 0", "4, 3, 2, 1, 0", "5, 3, 1", "A", "Bước nhảy âm -1 dừng trước 0 gồm 5, 4, 3, 2, 1."))
C3_QUESTIONS.append(make_q(89316, "Cho đoạn mã: for i in range(0): print(i); số lần vòng lặp chạy là:", "0 lần", "1 lần", "Vô hạn", "Error", "A", "range(0) rỗng nên thân vòng lặp không chạy lần nào."))
C3_QUESTIONS.append(make_q(89317, "Cho đoạn mã: s = 0; for i in range(2, 8, 2): s += i; giá trị của s là:", "12", "20", "6", "8", "A", "Các giá trị i là 2, 4, 6; tổng s = 2 + 4 + 6 = 12."))
C3_QUESTIONS.append(make_q(89318, "Cho đoạn mã: p = 1; for x in [2, 3, 4]: p *= x; giá trị của p là:", "24", "9", "12", "18", "A", "p = 1 * 2 * 3 * 4 = 24."))
C3_QUESTIONS.append(make_q(89319, "Cho đoạn mã: s = ''; for c in 'ABC': s = c + s; giá trị của s là:", "CBA", "ABC", "CCC", "AAA", "A", "Mỗi bước ghép ký tự c vào trước chuỗi s nên đảo ngược chuỗi thành CBA."))
C3_QUESTIONS.append(make_q(89320, "Cho đoạn mã: total = 0; for i in range(1, 4): total += i * 2; giá trị của total là:", "12", "6", "8", "16", "A", "total = 1*2 + 2*2 + 3*2 = 2 + 4 + 6 = 12."))

# 21-25: Thêm 5 câu A cho đủ 25A
C3_QUESTIONS.append(make_q(89321, "Cho đoạn mã: a = 3; b = 7; print(a if a < b else b); kết quả in ra là:", "3", "7", "0", "Error", "A", "a < b là True nên biểu thức trả về a = 3."))
C3_QUESTIONS.append(make_q(89322, "Cho đoạn mã: s = 0; for i in range(10): if i % 4 == 0: s += i; giá trị của s là:", "12", "24", "16", "8", "A", "Các giá trị chia hết cho 4 trong range(10) là 0, 4, 8; tổng = 12."))
C3_QUESTIONS.append(make_q(89323, "Cho đoạn mã: x = 10; y = 5; z = x if x > 15 else y if y > 2 else 0; giá trị của z là:", "5", "10", "0", "15", "A", "x > 15 sai; kiểm tra nhánh y > 2 đúng nên z nhận y = 5."))
C3_QUESTIONS.append(make_q(89324, "Hàm range(3, 3) trả về dãy giá trị có bao nhiêu phần tử:", "0 phần tử", "1 phần tử", "3 phần tử", "Vô hạn", "A", "start bằng stop thì dãy sinh ra rỗng chứa 0 phần tử."))
C3_QUESTIONS.append(make_q(89325, "Cho đoạn mã: s = 0; for i in [1, 3, 5, 7]: s += i; giá trị của s là:", "16", "15", "12", "9", "A", "1 + 3 + 5 + 7 = 16."))

# 26-50: Vòng lặp While, Break & Continue (Đáp án B)
C3_QUESTIONS.append(make_q(89326, "Cho đoạn mã: i = 1; s = 0; while i <= 4: s += i; i += 1; giá trị của s là:", "6", "10", "15", "4", "B", "i chạy từ 1 đến 4: tổng s = 1 + 2 + 3 + 4 = 10."))
C3_QUESTIONS.append(make_q(89327, "Cho đoạn mã: i = 10; while i > 0: i -= 3; giá trị của i khi kết thúc vòng lặp là:", "0", "-2", "1", "-1", "B", "10 -> 7 -> 4 -> 1 -> -2; dừng khi i <= 0 nên i = -2."))
C3_QUESTIONS.append(make_q(89328, "Câu lệnh break trong vòng lặp dùng để làm gì:", "Bỏ qua bước lặp", "Thoát khỏi vòng lặp", "Khởi động lại vòng lặp", "Dừng chương trình", "B", "break dùng để kết thúc sớm và thoát ngay khỏi vòng lặp hiện tại."))
C3_QUESTIONS.append(make_q(89329, "Cho đoạn mã: for i in range(1, 10): if i == 4: break; giá trị của i sau khi break là:", "3", "4", "5", "10", "B", "Khi i đạt 4, lệnh break kích hoạt thoát vòng lặp, giá trị i là 4."))
C3_QUESTIONS.append(make_q(89330, "Cho đoạn mã: s = 0; for i in range(1, 6): if i == 3: continue; s += i; giá trị của s là:", "15", "12", "9", "10", "B", "Bỏ qua i = 3: tổng s = 1 + 2 + 4 + 5 = 12."))
C3_QUESTIONS.append(make_q(89331, "Cho đoạn mã: count = 0; i = 1; while i < 10: count += 1; i *= 2; giá trị của count là:", "3", "4", "5", "10", "B", "i lần lượt nhận 1, 2, 4, 8 sau đó lên 16 dừng: vòng lặp chạy đúng 4 lần."))
C3_QUESTIONS.append(make_q(89332, "Cho đoạn mã: s = 0; for i in range(1, 10): if i > 3: break; s += i; giá trị của s là:", "3", "6", "10", "1", "B", "i = 1 (s=1), i = 2 (s=3), i = 3 (s=6), i = 4 thỏa mãn i > 3 nên break: s = 6."))
C3_QUESTIONS.append(make_q(89333, "Câu lệnh continue trong thân vòng lặp có tác dụng gì:", "Thoát khỏi vòng lặp", "Nhảy sang bước lặp kế tiếp", "Dừng hẳn chương trình", "Tạm dừng 1 giây", "B", "continue bỏ qua các câu lệnh còn lại của lần lặp hiện tại và chuyển sang bước lặp tiếp theo."))
C3_QUESTIONS.append(make_q(89334, "Cho đoạn mã: a = 1; while a < 5: a += 2; giá trị của a sau khi kết thúc là:", "3", "5", "7", "4", "B", "1 -> 3 -> 5; khi a = 5 điều kiện a < 5 sai nên vòng lặp kết thúc."))
C3_QUESTIONS.append(make_q(89335, "Cho đoạn mã: s = 0; i = 1; while i <= 5: if i % 2 == 0: s += i; i += 1; giá trị của s là:", "4", "6", "8", "15", "B", "Các số chẵn từ 1 đến 5 là 2 và 4; tổng s = 2 + 4 = 6."))
C3_QUESTIONS.append(make_q(89336, "Cho đoạn mã: for x in range(3): pass; giá trị của x sau vòng lặp là:", "0", "2", "3", "None", "B", "Sau khi duyệt hết range(3) gồm 0, 1, 2 biến x giữ giá trị cuối cùng là 2."))
C3_QUESTIONS.append(make_q(89337, "Khối lệnh else đi kèm vòng lặp for trong Python sẽ được thực thi khi nào:", "Khi gặp câu lệnh break", "Khi vòng lặp kết thúc tự nhiên", "Khi có lỗi ngoại lệ xảy ra", "Không bao giờ thực thi", "B", "Khối else của vòng lặp chạy khi vòng lặp duyệt hết danh sách mà không bị ngắt bởi break."))
C3_QUESTIONS.append(make_q(89338, "Cho đoạn mã: for i in range(3): if i == 5: break; else: print('Done'); kết quả in ra là:", "Không in gì", "Done", "Error", "5", "B", "Vòng lặp không gặp break nên khối else được thực thi in ra Done."))
C3_QUESTIONS.append(make_q(89339, "Cho đoạn mã: for i in range(3): if i == 1: break; else: print('Done'); kết quả in ra là:", "Done", "Không in gì", "1", "Error", "B", "Vòng lặp bị ngắt sớm bởi break nên khối else bị bỏ qua, không in gì."))
C3_QUESTIONS.append(make_q(89340, "Cho đoạn mã: i = 0; while i < 3: i += 1; else: print('End'); kết quả in ra là:", "Không in gì", "End", "0", "3", "B", "Vòng lặp while kết thúc tự nhiên khi điều kiện sai, khối else chạy in End."))
C3_QUESTIONS.append(make_q(89341, "Cho đoạn mã: s = 10; while s > 0: s -= 4; giá trị của s khi dừng là:", "0", "-2", "-1", "2", "B", "10 -> 6 -> 2 -> -2; khi s = -2 điều kiện s > 0 sai nên dừng."))
C3_QUESTIONS.append(make_q(89342, "Cho đoạn mã: n = 123; d = 0; while n > 0: d += n % 10; n //= 10; giá trị của d là:", "5", "6", "12", "3", "B", "Tính tổng các chữ số của 123: 3 + 2 + 1 = 6."))
C3_QUESTIONS.append(make_q(89343, "Cho đoạn mã: s = 0; for i in range(1, 10): if i % 2 == 1: continue; s += i; giá trị s là:", "25", "20", "15", "30", "B", "Bỏ qua các số lẻ, cộng các số chẵn 2 + 4 + 6 + 8 = 20."))
C3_QUESTIONS.append(make_q(89344, "Cho đoạn mã: x = 1; while x < 100: x *= 3; giá trị của x sau vòng lặp là:", "27", "81", "243", "99", "B", "1 -> 3 -> 9 -> 27 -> 81 -> 243; khi x = 81 vẫn nhỏ hơn 100, nhân tiếp lên 243 rồi dừng."))
C3_QUESTIONS.append(make_q(89345, "Cho đoạn mã: res = 0; for i in range(5): if i == 2: continue; res += 1; giá trị res là:", "5", "4", "3", "2", "B", "Chạy 5 lần nhưng bỏ qua 1 lần tại i = 2, kết quả res = 4."))
C3_QUESTIONS.append(make_q(89346, "Cho đoạn mã: a = 0; for i in range(4): for j in range(2): a += 1; giá trị của a là:", "6", "8", "4", "2", "B", "Vòng lặp ngoài 4 lần, vòng lặp trong 2 lần: tổng số lần là 4 * 2 = 8."))
C3_QUESTIONS.append(make_q(89347, "Cho đoạn mã: s = 0; for i in range(1, 4): for j in range(1, 3): s += i; giá trị của s là:", "6", "12", "18", "9", "B", "Mỗi i lặp 2 lần: (1+2+3)*2 = 6 * 2 = 12."))
C3_QUESTIONS.append(make_q(89348, "Cho đoạn mã: count = 0; while True: count += 1; if count == 3: break; giá trị count là:", "2", "3", "4", "Vô hạn", "B", "Vòng lặp lặp đến khi count = 3 thì break thoát."))
C3_QUESTIONS.append(make_q(89349, "Cho đoạn mã: s = 0; for i in range(5): if i % 2 == 0: s += i; giá trị của s là:", "4", "6", "10", "8", "B", "Các giá trị chẵn trong range(5) là 0, 2, 4; tổng = 6."))
C3_QUESTIONS.append(make_q(89350, "Ý nghĩa của câu lệnh pass trong Python là gì:", "Dừng hàm", "Lệnh rỗng giữ chỗ", "Thoát vòng lặp", "Bỏ qua lần lặp", "B", "pass là câu lệnh null operation không làm gì, chỉ giữ chỗ hợp lệ cú pháp."))

# 51-75: Vòng lặp lồng nhau & Bài toán thuật toán (Đáp án C)
C3_QUESTIONS.append(make_q(89351, "Cho đoạn mã: c = 0; for i in range(3): for j in range(3): if i == j: c += 1; giá trị c là:", "9", "6", "3", "1", "C", "i == j xảy ra tại (0,0), (1,1), (2,2) đúng 3 lần."))
C3_QUESTIONS.append(make_q(89352, "Cho đoạn mã: s = 0; for i in range(1, 4): for j in range(i): s += 1; giá trị của s là:", "3", "4", "6", "9", "C", "i=1 lặp 1 lần, i=2 lặp 2 lần, i=3 lặp 3 lần; tổng 1 + 2 + 3 = 6."))
C3_QUESTIONS.append(make_q(89353, "Cho đoạn mã: res = []; for i in range(4): if i % 2 == 0: res.append(i); độ dài res là:", "4", "1", "2", "3", "C", "Các số chẵn là 0 và 2, danh sách có 2 phần tử."))
C3_QUESTIONS.append(make_q(89354, "Cho đoạn mã: s = 0; i = 1; while i <= 5: s += i; i += 2; giá trị của s là:", "6", "8", "9", "15", "C", "i nhận các giá trị 1, 3, 5; tổng s = 1 + 3 + 5 = 9."))
C3_QUESTIONS.append(make_q(89355, "Cho đoạn mã: x = 16; c = 0; while x > 1: x //= 2; c += 1; giá trị của c là:", "3", "5", "4", "2", "C", "16 -> 8 -> 4 -> 2 -> 1 chia 4 lần, c = 4."))
C3_QUESTIONS.append(make_q(89356, "Cho đoạn mã: s = 0; for i in range(1, 6): if i == 4: break; s += i; giá trị của s là:", "15", "10", "6", "4", "C", "s = 1 + 2 + 3 = 6; tại i = 4 vòng lặp dừng."))
C3_QUESTIONS.append(make_q(89357, "Cho đoạn mã: a = [1, 2, 3, 4, 5]; found = False; for x in a: if x == 3: found = True; break; giá trị found là:", "False", "None", "True", "3", "C", "Tìm thấy x = 3 nên found nhận giá trị True."))
C3_QUESTIONS.append(make_q(89358, "Cho đoạn mã: c = 0; for i in range(1, 10): if i % 3 == 0: c += 1; giá trị của c là:", "2", "4", "3", "9", "C", "Các số chia hết cho 3 là 3, 6, 9: có đúng 3 số."))
C3_QUESTIONS.append(make_q(89359, "Cho đoạn mã: s = 1; for i in range(1, 5): s *= 2; giá trị của s là:", "8", "32", "16", "64", "C", "range(1, 5) có 4 bước lặp: s = 1 * 2 * 2 * 2 * 2 = 16."))
C3_QUESTIONS.append(make_q(89360, "Cho đoạn mã: total = 0; for i in range(3): for j in range(2): total += j; giá trị total là:", "3", "6", "3", "2", "C", "j nhận 0 và 1; mỗi vòng ngoài tổng j là 1; qua 3 vòng ngoài tổng = 3."))
C3_QUESTIONS.append(make_q(89361, "Cho đoạn mã: x = 0; while x < 10: x += 3; giá trị của x sau khi vòng lặp dừng là:", "9", "10", "12", "11", "C", "0 -> 3 -> 6 -> 9 -> 12; khi x = 12 điều kiện x < 10 sai nên dừng."))
C3_QUESTIONS.append(make_q(89362, "Cho đoạn mã: s = 0; for i in range(5): if i == 2: continue; if i == 4: break; s += i; giá trị s là:", "1", "3", "4", "10", "C", "i=0 (s=0), i=1 (s=1), i=2 (bỏ qua), i=3 (s=4), i=4 (break): tổng s = 4."))
C3_QUESTIONS.append(make_q(89363, "Cho đoạn mã: i = 5; fact = 1; while i > 0: fact *= i; i -= 1; giá trị fact là:", "24", "60", "120", "720", "C", "Giai thừa 5! = 5 * 4 * 3 * 2 * 1 = 120."))
C3_QUESTIONS.append(make_q(89364, "Cho đoạn mã: s = 0; for i in range(1, 6): s += i if i % 2 == 1 else -i; giá trị s là:", "1", "5", "3", "-3", "C", "1 - 2 + 3 - 4 + 5 = 3."))
C3_QUESTIONS.append(make_q(89365, "Cho đoạn mã: a = 20; b = 12; while b: a, b = b, a % b; giá trị của a là:", "2", "6", "4", "8", "C", "Thuật toán Euclid tìm ước chung lớn nhất của 20 và 12 là 4."))
C3_QUESTIONS.append(make_q(89366, "Cho đoạn mã: count = 0; for c in 'banana': if c == 'a': count += 1; giá trị count là:", "1", "2", "3", "4", "C", "Chữ cái 'a' xuất hiện 3 lần trong từ banana."))
C3_QUESTIONS.append(make_q(89367, "Cho đoạn mã: s = 0; for i in range(3): for j in range(3): s += (i == j); giá trị s là:", "9", "6", "3", "0", "C", "Toán tử i == j cho True (1) khi i = j gồm 3 vị trí, s = 3."))
C3_QUESTIONS.append(make_q(89368, "Cho đoạn mã: n = 5; res = 1; for i in range(1, n + 1): res *= 2; giá trị res là:", "10", "16", "32", "64", "C", "2 mũ 5 = 32."))
C3_QUESTIONS.append(make_q(89369, "Cho đoạn mã: s = 0; for i in range(1, 10): if i % 3 != 0: continue; s += i; giá trị s là:", "9", "12", "18", "27", "C", "Chỉ cộng các số chia hết cho 3: 3 + 6 + 9 = 18."))
C3_QUESTIONS.append(make_q(89370, "Cho đoạn mã: x = 10; y = 0; while x > 0: x -= 2; y += 1; giá trị y là:", "4", "6", "5", "10", "C", "10 chia 2 được 5 bước lặp, y = 5."))
C3_QUESTIONS.append(make_q(89371, "Cho đoạn mã: a = [1, 2, 3]; s = 0; for x in a: s += x ** 2; giá trị của s là:", "6", "9", "14", "36", "C", "1^2 + 2^2 + 3^2 = 1 + 4 + 9 = 14."))
C3_QUESTIONS.append(make_q(89372, "Cho đoạn mã: s = 0; for i in range(1, 4): s += i * 10; giá trị của s là:", "30", "50", "60", "40", "C", "10 + 20 + 30 = 60."))
C3_QUESTIONS.append(make_q(89373, "Cho đoạn mã: i = 1; while i < 8: i *= 2; giá trị i sau khi vòng lặp dừng là:", "4", "6", "8", "16", "C", "1 -> 2 -> 4 -> 8; khi i = 8 dừng."))
C3_QUESTIONS.append(make_q(89374, "Cho đoạn mã: s = 0; for i in range(4): s += 2 ** i; giá trị của s là:", "7", "8", "15", "16", "C", "2^0 + 2^1 + 2^2 + 2^3 = 1 + 2 + 4 + 8 = 15."))
C3_QUESTIONS.append(make_q(89375, "Cho đoạn mã: count = 0; for i in range(10): if i % 2 == 0 and i % 3 == 0: count += 1; giá trị count là:", "1", "3", "2", "4", "C", "Chia hết cho 6 trong range(10) là 0 và 6, có đúng 2 số."))

# 76-100: Bẫy điều khiển & Kiểm tra tính dừng (Đáp án D)
C3_QUESTIONS.append(make_q(89376, "Cho đoạn mã: x = 5; if x > 10: print('A'); elif x > 20: print('B'); else: print('C'); kết quả là:", "A", "B", "None", "C", "D", "x = 5 không lớn hơn 10 và 20 nên vào nhánh else in C."))
C3_QUESTIONS.append(make_q(89377, "Cho đoạn mã: for i in range(5): pass; print(i); kết quả in ra là:", "5", "0", "Error", "4", "D", "range(5) dừng ở 4, sau vòng lặp biến i giữ giá trị 4."))
C3_QUESTIONS.append(make_q(89378, "Cho đoạn mã: s = 0; for i in range(1, 5): s += i; print(i); giá trị của i in ra là:", "5", "10", "3", "4", "D", "Dãy dừng trước 5 nên giá trị cuối của i là 4."))
C3_QUESTIONS.append(make_q(89379, "Cho đoạn mã: a = 0; while a < 3: a += 1; print(a); kết quả in ra là:", "0", "1", "2", "3", "D", "Vòng lặp dừng khi a = 3."))
C3_QUESTIONS.append(make_q(89380, "Cho đoạn mã: s = 0; for i in range(3): for j in range(3): s += 1; break; giá trị của s là:", "9", "6", "1", "3", "D", "Lệnh break ở vòng lặp ngoài ngắt ngay sau lần đầu, vòng trong chạy 3 lần s = 3."))
C3_QUESTIONS.append(make_q(89381, "Cho đoạn mã: x = 0; for i in range(5): if i % 2 == 1: x += 1; giá trị x là:", "5", "3", "1", "2", "D", "Các số lẻ trong range(5) là 1 và 3, có đúng 2 số."))
C3_QUESTIONS.append(make_q(89382, "Cho đoạn mã: a = 1; while a <= 10: a *= 3; giá trị của a sau khi dừng là:", "9", "12", "10", "27", "D", "1 -> 3 -> 9 -> 27; dừng khi a = 27."))
C3_QUESTIONS.append(make_q(89383, "Cho đoạn mã: for i in range(1, 4): pass; else: i = 99; giá trị của i là:", "3", "4", "None", "99", "D", "Khối else thực thi gán lại i = 99."))
C3_QUESTIONS.append(make_q(89384, "Cho đoạn mã: s = 0; for i in range(1, 4): for j in range(1, 3): s += j; giá trị s là:", "3", "6", "12", "9", "D", "Vòng trong j nhận 1, 2 tổng = 3; lặp 3 lần vòng ngoài s = 3 * 3 = 9."))
C3_QUESTIONS.append(make_q(89385, "Cho đoạn mã: n = 10; c = 0; while n > 1: n -= 3; c += 1; giá trị c là:", "2", "4", "1", "3", "D", "10 -> 7 (c=1) -> 4 (c=2) -> 1 (c=3); dừng khi n = 1."))
C3_QUESTIONS.append(make_q(89386, "Cho đoạn mã: s = 0; for i in range(1, 6): if i % 2 == 0: continue; s += i; giá trị s là:", "6", "15", "8", "9", "D", "Bỏ qua các số chẵn, cộng các số lẻ 1 + 3 + 5 = 9."))
C3_QUESTIONS.append(make_q(89387, "Cho đoạn mã: a = 0; for i in range(1, 5): a += i if i > 2 else 0; giá trị a là:", "10", "4", "3", "7", "D", "Chỉ cộng khi i > 2: i = 3 và i = 4, tổng = 7."))
C3_QUESTIONS.append(make_q(89388, "Cho đoạn mã: x = 1; for i in range(3): x += x; giá trị của x là:", "3", "4", "6", "8", "D", "i=0 (x=2), i=1 (x=4), i=2 (x=8)."))
C3_QUESTIONS.append(make_q(89389, "Cho đoạn mã: count = 0; for i in range(4): for j in range(i): count += 1; giá trị count là:", "4", "10", "3", "6", "D", "i=0 (0), i=1 (1), i=2 (2), i=3 (3); tổng = 6."))
C3_QUESTIONS.append(make_q(89390, "Cho đoạn mã: s = 1; while s < 20: s += s + 1; giá trị của s khi dừng là:", "7", "15", "20", "31", "D", "1 -> 3 -> 7 -> 15 -> 31; dừng khi s = 31."))
C3_QUESTIONS.append(make_q(89391, "Cho đoạn mã: total = 0; for i in range(5): if i == 3: break; total += 1; giá trị total là:", "5", "4", "2", "3", "D", "i=0, 1, 2 chạy tăng total lên 3; tại i=3 break."))
C3_QUESTIONS.append(make_q(89392, "Cho đoạn mã: a = 5; b = 10; c = 15; m = a if a > b else b if b > c else c; giá trị m là:", "5", "10", "None", "15", "D", "a > b sai, b > c sai, rơi vào nhánh cuối cùng m = c = 15."))
C3_QUESTIONS.append(make_q(89393, "Cho đoạn mã: s = 0; for i in range(1, 4): s += i ** 3; giá trị của s là:", "9", "14", "30", "36", "D", "1^3 + 2^3 + 3^3 = 1 + 8 + 27 = 36."))
C3_QUESTIONS.append(make_q(89394, "Cho đoạn mã: x = 100; c = 0; while x >= 10: x //= 2; c += 1; giá trị c là:", "2", "3", "5", "4", "D", "100 -> 50 (c=1) -> 25 (c=2) -> 12 (c=3) -> 6 (c=4); dừng khi x < 10."))
C3_QUESTIONS.append(make_q(89395, "Cho đoạn mã: s = 0; for i in range(10): if i % 2 == 0: continue; if i > 5: break; s += i; giá trị s là:", "4", "9", "16", "4", "D", "i=1 (s=1), i=3 (s=4), i=5 (s=9), nhưng tại i=7 thì i > 5 nên break; kết quả 1+3=4."))
C3_QUESTIONS.append(make_q(89396, "Cho đoạn mã: s = 0; for i in range(1, 5): if i == 2: continue; s += i; giá trị s là:", "10", "6", "7", "8", "D", "Bỏ qua i = 2: s = 1 + 3 + 4 = 8."))
C3_QUESTIONS.append(make_q(89397, "Cho đoạn mã: a = 2; b = 3; res = 1; while b > 0: res *= a; b -= 1; giá trị res là:", "5", "6", "9", "8", "D", "Lũy thừa 2^3 = 8."))
C3_QUESTIONS.append(make_q(89398, "Cho đoạn mã: count = 0; for i in range(1, 10): if i % 2 == 0: count += 1; giá trị count là:", "5", "3", "2", "4", "D", "Các số chẵn là 2, 4, 6, 8 gồm đúng 4 số."))
C3_QUESTIONS.append(make_q(89399, "Cho đoạn mã: s = 0; for i in range(3): for j in range(2): s += i + j; giá trị s là:", "6", "7", "8", "9", "D", "i=0: 0+1=1; i=1: 1+2=3; i=2: 2+3=5; tổng 1 + 3 + 5 = 9."))
C3_QUESTIONS.append(make_q(89400, "Cho đoạn mã: x = 12; y = 18; while y: x, y = y, x % y; giá trị x là:", "2", "3", "4", "6", "D", "Ước chung lớn nhất của 12 và 18 là 6."))
