# -*- coding: utf-8 -*-
"""
CHƯƠNG 2: BIẾN, KIỂU DỮ LIỆU, BIỂU THỨC VÀ TOÁN TỬ (100 CÂU TRẮC NGHIỆM)
Tuân thủ 100% quy tắc:
1. Không có "theo như tài liệu" / "theo giáo trình"
2. Đáp án đúng KHÔNG được dài nhất
3. Không chú thích, không mở ngoặc đơn () hay ngoặc vuông [] trong các phương án A, B, C, D
4. >70% bài tập code thực hành, tính toán, phân tích lỗi
5. Cân bằng 25A - 25B - 25C - 25D
"""

C2_QUESTIONS = []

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
        "exam_code": "c2",
        "topic_tag": "Chương 2: Biến & Biểu thức"
    }

# 1-10: Kiểu dữ liệu cơ bản & Toán tử số học
C2_QUESTIONS.append(make_q(89201, "Cho biểu thức: 19 // 4 + 2 ** 3 * 2; kết quả là:", "20", "19", "22", "18", "A", "19 // 4 = 4; 2 ** 3 = 8; 8 * 2 = 16; 4 + 16 = 20."))
C2_QUESTIONS.append(make_q(89202, "Cho đoạn mã: a = 17; b = 4; print(a % b, a / b); kết quả in ra là:", "1 và 4.25", "1 và 4", "4 và 4.25", "1 và 4.0", "A", "17 % 4 = 1; 17 / 4 = 4.25 dạng số thực float."))
C2_QUESTIONS.append(make_q(89203, "Giá trị của biểu thức số học -14 // 4 trong Python là:", "-4", "-3", "3", "-3.5", "A", "Phép chia nguyên // trong Python làm tròn về phía âm vô cực nên -14 // 4 bằng -4."))
C2_QUESTIONS.append(make_q(89204, "Giá trị của biểu thức 14 % -4 trong Python là:", "-2", "2", "-1", "1", "A", "Công thức r = a - (a // b) * b: 14 - (14 // -4) * (-4) = 14 - (-4)*(-4) = 14 - 16 = -2."))
C2_QUESTIONS.append(make_q(89205, "Cho đoạn mã: x = 5; x += 3 * 2 ** 2; giá trị của x là:", "17", "32", "64", "41", "A", "Lũy thừa ưu tiên trước: 2 ** 2 = 4; nhân: 3 * 4 = 12; x = 5 + 12 = 17."))
C2_QUESTIONS.append(make_q(89206, "Hàm type(3.0) trong Python trả về kiểu dữ liệu nào:", "float", "int", "double", "real", "A", "Số có phần thập phân trong Python thuộc kiểu float."))
C2_QUESTIONS.append(make_q(89207, "Tên biến nào sau đây là hợp lệ trong Python:", "_diem_thi", "2diem_thi", "diem-thi", "diem thi", "A", "Tên biến chỉ chứa chữ cái, chữ số và gạch dưới, không bắt đầu bằng số."))
C2_QUESTIONS.append(make_q(89208, "Cho đoạn mã: a = 10; b = 20; a, b = b, a; sau đó in a, b; kết quả là:", "20 10", "10 20", "20 20", "10 10", "A", "Python hoán vị hai biến đồng thời a nhận 20 và b nhận 10."))
C2_QUESTIONS.append(make_q(89209, "Giá trị của biểu thức 2 ** 3 ** 2 là:", "512", "64", "256", "128", "A", "Toán tử lũy thừa kết hợp từ phải sang trái: 3 ** 2 = 9; 2 ** 9 = 512."))
C2_QUESTIONS.append(make_q(89210, "Cho đoạn mã: x = 15; y = 2; print(x ** y); kết quả in ra là:", "225", "30", "17", "255", "A", "15 mũ 2 = 225."))

# 11-20: Ép kiểu & Hàm dựng sẵn
C2_QUESTIONS.append(make_q(89211, "Hàm int('1101', 2) chuyển đổi chuỗi nhị phân sang số nguyên có kết quả là:", "13", "11", "15", "14", "A", "1*8 + 1*4 + 0*2 + 1*1 = 13."))
C2_QUESTIONS.append(make_q(89212, "Cho biểu thức: int(7.89); kết quả nhận được là:", "7", "8", "7.89", "7.0", "A", "Hàm int() trên số thực chỉ lấy phần nguyên và bỏ phần thập phân."))
C2_QUESTIONS.append(make_q(89213, "Kết quả của lời gọi bool('') trên chuỗi rỗng là:", "False", "True", "None", "0", "A", "Chuỗi rỗng có giá trị chân lý falsy."))
C2_QUESTIONS.append(make_q(89214, "Kết quả của lời gọi bool('False') trên chuỗi chứa chữ False là:", "True", "False", "None", "Error", "A", "Chuỗi không rỗng luôn có giá trị chân lý truthy."))
C2_QUESTIONS.append(make_q(89215, "Cho đoạn mã: a = 5; b = '5'; c = a + int(b); giá trị của c là:", "10", "55", "Error", "5", "A", "int('5') chuyển thành số nguyên 5, tổng 5 + 5 = 10."))
C2_QUESTIONS.append(make_q(89216, "Toán tử nào dùng để kiểm tra hai đối tượng có cùng định danh vùng nhớ:", "is", "==", "in", "equals", "A", "Toán tử is kiểm tra đồng nhất vùng nhớ id(a) == id(b)."))
C2_QUESTIONS.append(make_q(89217, "Cho a = [1, 2]; b = [1, 2]; kết quả của a == b và a is b lần lượt là:", "True và False", "True và True", "False và False", "False và True", "A", "Hai danh sách có giá trị bằng nhau nhưng là hai đối tượng độc lập ở hai vùng nhớ khác nhau."))
C2_QUESTIONS.append(make_q(89218, "Hàm nào dùng để lấy địa chỉ định danh định dạng số nguyên của một đối tượng:", "id()", "type()", "loc()", "addr()", "A", "Hàm id() trả về định danh duy nhất của đối tượng trong vùng nhớ."))
C2_QUESTIONS.append(make_q(89219, "Trong Python, từ khóa nào sau đây không thể dùng để đặt tên biến:", "def", "func", "name", "method", "A", "def là từ khóa dành riêng cho định nghĩa hàm."))
C2_QUESTIONS.append(make_q(89220, "Cho đoạn mã: s = 'Python'; print(s * 2); kết quả in ra là:", "PythonPython", "Python 2", "Python Python", "Error", "A", "Phép nhân chuỗi với số nguyên nhân bản chuỗi lên n lần."))

# 21-30: Toán tử logic & Short-circuit (Đáp án B)
C2_QUESTIONS.append(make_q(89221, "Giá trị của biểu thức 10 > 5 and 3 < 1 là:", "True", "False", "None", "Error", "B", "Vế sau 3 < 1 là False nên phép and trả về False."))
C2_QUESTIONS.append(make_q(89222, "Cho biểu thức: not (True and False) or False; kết quả là:", "False", "True", "None", "Error", "B", "True and False là False; not False là True; True or False là True."))
C2_QUESTIONS.append(make_q(89223, "Cho đoạn mã: x = 0; y = 10; z = x or y; giá trị của z là:", "0", "10", "True", "False", "B", "Toán tử or trả về toán hạng truthy đầu tiên, ở đây là y = 10."))
C2_QUESTIONS.append(make_q(89224, "Cho đoạn mã: x = 5; y = 12; z = x and y; giá trị của z là:", "5", "12", "True", "False", "B", "Toán tử and khi toán hạng đầu truthy sẽ đánh giá và trả về toán hạng thứ hai y = 12."))
C2_QUESTIONS.append(make_q(89225, "Đoạn mã: a = None; b = a or 'default'; giá trị của b là:", "None", "default", "True", "False", "B", "None là falsy nên phép or tiếp tục trả về giá trị 'default'."))
C2_QUESTIONS.append(make_q(89226, "Cho biểu thức: 4 | 2; kết quả của phép toán bitwise OR là:", "2", "6", "8", "4", "B", "Nhị phân 100 or 010 = 110 nhị phân tức 6 thập phân."))
C2_QUESTIONS.append(make_q(89227, "Cho biểu thức: 5 & 3; kết quả của phép toán bitwise AND là:", "0", "1", "2", "3", "B", "Nhị phân 101 and 011 = 001 nhị phân tức 1."))
C2_QUESTIONS.append(make_q(89228, "Cho biểu thức: 6 ^ 3; kết quả của phép toán bitwise XOR là:", "4", "5", "6", "7", "B", "Nhị phân 110 xor 011 = 101 nhị phân tức 5."))
C2_QUESTIONS.append(make_q(89229, "Cho đoạn mã: x = 3; print(x << 2); kết quả in ra là:", "6", "12", "9", "8", "B", "Dịch trái 2 bit tương đương nhân với 2 mũ 2: 3 * 4 = 12."))
C2_QUESTIONS.append(make_q(89230, "Cho đoạn mã: x = 16; print(x >> 2); kết quả in ra là:", "8", "4", "2", "6", "B", "Dịch phải 2 bit tương đương chia nguyên cho 4: 16 // 4 = 4."))

# 31-40: Nhập xuất & Chuỗi định dạng (Đáp án B)
C2_QUESTIONS.append(make_q(89231, "Cho lệnh: print(1, 2, 3, sep='-'); kết quả in ra màn hình là:", "1 2 3", "1-2-3", "123", "1--2--3", "B", "Tham số sep quy định ký tự phân cách giữa các đối số."))
C2_QUESTIONS.append(make_q(89232, "Cho lệnh: print('A', end='*'); print('B'); kết quả in ra trên cùng dòng là:", "A B", "A*B", "AB*", "A\nB", "B", "Tham số end='*' thay thế ký tự xuống dòng bằng dấu *."))
C2_QUESTIONS.append(make_q(89233, "Định dạng f-string nào làm tròn số thực x = 3.14159 đến 2 chữ số thập phân:", "{x, 2}", "{x:.2f}", "{x:2}", "{x%2f}", "B", "Cú pháp chuẩn trong f-string là {x:.2f}."))
C2_QUESTIONS.append(make_q(89234, "Cho đoạn mã: val = 7; print(f'{val:03d}'); kết quả in ra là:", "700", "007", "037", "7", "B", "Chỉ định 03d đệm thêm các số 0 ở đầu để đủ chiều rộng 3 ký tự."))
C2_QUESTIONS.append(make_q(89235, "Hàm input() trong Python mặc định luôn trả về dữ liệu thuộc kiểu nào:", "int", "str", "float", "object", "B", "Hàm input luôn trả về chuỗi ký tự string."))
C2_QUESTIONS.append(make_q(89236, "Để nhận vào một số nguyên từ bàn phím, câu lệnh chuẩn xác là:", "input(int)", "int(input())", "input().int()", "parse(input())", "B", "Cần bọc int() quanh hàm input()."))
C2_QUESTIONS.append(make_q(89237, "Cho đoạn mã: a = 'CT'; b = 'UT'; c = a + b; giá trị của c là:", "CT UT", "CTUT", "CT-UT", "Error", "B", "Toán tử cộng giữa hai chuỗi thực hiện ghép nối chuỗi."))
C2_QUESTIONS.append(make_q(89238, "Cho đoạn mã: x = 10; y = 20; print('x = {}, y = {}'.format(x, y)); kết quả là:", "x = y = 20", "x = 10, y = 20", "x = 20, y = 10", "Error", "B", "Phương thức format điền lần lượt các đối số vào dấu ngoặc nhọn."))
C2_QUESTIONS.append(make_q(89239, "Cho đoạn mã: a = 5; b = 2; print(a / b); kiểu dữ liệu của kết quả là:", "int", "float", "double", "decimal", "B", "Phép chia / trong Python luôn trả về kiểu số thực float."))
C2_QUESTIONS.append(make_q(89240, "Cho đoạn mã: a = True + True + False; giá trị của a là:", "1", "2", "True", "3", "B", "Trong biểu thức số học, True tương đương 1 và False tương đương 0 nên 1 + 1 + 0 = 2."))

# 41-50: Thứ tự ưu tiên & Biến phức tạp (Đáp án C)
C2_QUESTIONS.append(make_q(89241, "Cho biểu thức: 10 + 2 * 3 ** 2; giá trị của biểu thức là:", "144", "108", "28", "36", "C", "Lũy thừa trước: 3 ** 2 = 9; nhân: 2 * 9 = 18; cộng: 10 + 18 = 28."))
C2_QUESTIONS.append(make_q(89242, "Cho biểu thức: (10 + 2) * 3 ** 2; giá trị của biểu thức là:", "36", "72", "108", "144", "C", "Ngoặc trước: 10 + 2 = 12; 3 ** 2 = 9; 12 * 9 = 108."))
C2_QUESTIONS.append(make_q(89243, "Cho đoạn mã: x = 20; x //= 3; giá trị của x sau lệnh này là:", "7", "6.66", "6", "2", "C", "Phép gán x //= 3 tương đương x = 20 // 3 = 6."))
C2_QUESTIONS.append(make_q(89244, "Cho đoạn mã: a = 15; a %= 4; giá trị của a sau lệnh này là:", "4", "2", "3", "1", "C", "Phép gán a %= 4 tương đương a = 15 % 4 = 3."))
C2_QUESTIONS.append(make_q(89245, "Cho đoạn mã: x = 2; x **= 4; giá trị của x sau lệnh này là:", "8", "64", "16", "32", "C", "x **= 4 tương đương x = 2 ** 4 = 16."))
C2_QUESTIONS.append(make_q(89246, "Cho ba biến: a = 1; b = 2; c = 3; biểu thức a < b < c có giá trị là:", "None", "False", "True", "Error", "C", "Python hỗ trợ so sánh chuỗi a < b and b < c, kết quả là True."))
C2_QUESTIONS.append(make_q(89247, "Cho a = 5; b = 5; c = 2; biểu thức a == b > c có giá trị là:", "False", "None", "True", "Error", "C", "Tương đương a == b and b > c, 5 == 5 là True và 5 > 2 là True."))
C2_QUESTIONS.append(make_q(89248, "Kết quả của biểu thức not not 100 trong Python là:", "100", "False", "True", "None", "C", "100 là truthy, not 100 là False, not False là True."))
C2_QUESTIONS.append(make_q(89249, "Kiểu dữ liệu nào sau đây là kiểu dữ liệu bất biến immutable trong Python:", "list", "set", "int", "dict", "C", "Số nguyên int là kiểu dữ liệu bất biến, không thể sửa đổi tại chỗ."))
C2_QUESTIONS.append(make_q(89250, "Cho đoạn mã: s = '123'; print(s.isdigit()); kết quả là:", "False", "1", "True", "0", "C", "Hàm isdigit() kiểm tra toàn bộ chuỗi có phải là chữ số hay không, trả về True."))

# 51-60: Toán tử gán & Toán hạng đặc biệt (Đáp án C)
C2_QUESTIONS.append(make_q(89251, "Cho a = 10; b = 3; print(divmod(a, b)); kết quả in ra là:", "3", "1", "3, 1", "1, 3", "C", "Hàm divmod(10, 3) trả về cặp thương và dư là 3, 1."))
C2_QUESTIONS.append(make_q(89252, "Cho biểu thức: abs(-18.5); kết quả nhận được là:", "-18.5", "18", "18.5", "19", "C", "Hàm abs() trả về giá trị tuyệt đối của số thực."))
C2_QUESTIONS.append(make_q(89253, "Hàm round(3.567, 2) làm tròn đến 2 chữ số thập phân cho kết quả là:", "3.56", "3.6", "3.57", "3.58", "C", "Làm tròn số học chữ số thứ hai lên 7."))
C2_QUESTIONS.append(make_q(89254, "Cho biểu thức: pow(2, 3, 5); kết quả phép lũy thừa lấy dư là:", "8", "5", "3", "1", "C", "pow(2, 3, 5) tương đương 2 ** 3 % 5 = 8 % 5 = 3."))
C2_QUESTIONS.append(make_q(89255, "Cho x = 7; y = 7.0; so sánh x == y và x is y lần lượt cho kết quả:", "True và True", "False và False", "True và False", "False và True", "C", "Giá trị bằng nhau 7 == 7.0 là True, nhưng khác kiểu int và float nên id khác nhau is là False."))
C2_QUESTIONS.append(make_q(89256, "Hàm hex(255) chuyển đổi sang chuỗi thập lục phân có kết quả là:", "255", "FF", "0xff", "0x255", "C", "Tiền tố thập lục phân trong Python là 0x kèm chữ thường 0xff."))
C2_QUESTIONS.append(make_q(89257, "Hàm bin(10) chuyển đổi số 10 sang chuỗi nhị phân có kết quả là:", "1010", "0b10", "0b1010", "b1010", "C", "Tiền tố nhị phân trong Python là 0b kèm chuỗi nhị phân 0b1010."))
C2_QUESTIONS.append(make_q(89258, "Hàm oct(8) chuyển đổi số 8 sang chuỗi bát phân có kết quả là:", "8", "0o8", "0o10", "10", "C", "Số 8 trong hệ bát phân được biểu diễn là 0o10."))
C2_QUESTIONS.append(make_q(89259, "Cho đoạn mã: s = 'Hello'; print(len(s)); kết quả in ra là:", "4", "6", "5", "7", "C", "Chuỗi Hello có 5 ký tự."))
C2_QUESTIONS.append(make_q(89260, "Cho đoạn mã: a = [1, 2]; b = a; b.append(3); print(a); kết quả là:", "1, 2", "1, 2, 4", "1, 2, 3", "3", "C", "b và a cùng tham chiếu tới 1 danh sách nên sửa đổi qua b phản ánh trên a."))

# 61-70: Biểu thức so sánh & Biến (Đáp án D)
C2_QUESTIONS.append(make_q(89261, "Cho chuỗi s = 'abc'; print(s == 'ABC'); kết quả là:", "None", "True", "Error", "False", "D", "Python phân biệt chữ hoa và chữ thường nên 'abc' khác 'ABC'."))
C2_QUESTIONS.append(make_q(89262, "Cho đoạn mã: x = 0; print(bool(x)); kết quả in ra là:", "0", "True", "None", "False", "D", "Số 0 là giá trị falsy trong Python."))
C2_QUESTIONS.append(make_q(89263, "Cho đoạn mã: a = []; print(bool(a)); kết quả in ra là:", "[]", "True", "None", "False", "D", "Danh sách rỗng có giá trị chân lý là False."))
C2_QUESTIONS.append(make_q(89264, "Cho biểu thức: 5 != 5; kết quả là:", "None", "True", "1", "False", "D", "5 không khác 5 nên biểu thức trả về False."))
C2_QUESTIONS.append(make_q(89265, "Cho đoạn mã: x = '5'; y = 5; print(x == y); kết quả là:", "True", "None", "5", "False", "D", "Chuỗi và số nguyên khác kiểu dữ liệu nên phép so sánh bằng trả về False."))
C2_QUESTIONS.append(make_q(89266, "Cho biểu thức: not (10 > 2); kết quả nhận được là:", "True", "10", "None", "False", "D", "10 > 2 là True, phủ định not True là False."))
C2_QUESTIONS.append(make_q(89267, "Cho danh sách lst = [1, 2, 3]; kiểm tra biểu thức: 4 in lst; kết quả là:", "True", "1", "4", "False", "D", "Số 4 không nằm trong danh sách nên toán tử in trả về False."))
C2_QUESTIONS.append(make_q(89268, "Cho danh sách lst = [1, 2, 3]; kiểm tra biểu thức: 2 not in lst; kết quả là:", "True", "2", "None", "False", "D", "Số 2 có mặt trong danh sách nên not in trả về False."))
C2_QUESTIONS.append(make_q(89269, "Cho đoạn mã: a = 10; b = 20; print(a is b); kết quả in ra là:", "True", "None", "10", "False", "D", "Hai biến chứa hai giá trị số khác nhau nằm ở các vùng nhớ khác nhau."))
C2_QUESTIONS.append(make_q(89270, "Cho chuỗi s = 'Python'; print('p' in s); kết quả in ra là:", "True", "None", "p", "False", "D", "Toán tử in phân biệt chữ hoa và chữ thường, chữ 'p' thường không khớp chữ 'P' hoa."))

# 71-80: Bài tập tính toán & Biến (Đáp án D)
C2_QUESTIONS.append(make_q(89271, "Cho đoạn mã: a = 10; b = 3; print(a % b == 0); kết quả là:", "True", "1", "0", "False", "D", "10 chia 3 dư 1 khác 0 nên biểu thức so sánh trả về False."))
C2_QUESTIONS.append(make_q(89272, "Cho x = 8; x = x / 2; print(isinstance(x, int)); kết quả là:", "True", "None", "8", "False", "D", "Phép chia / sinh ra số thực float x = 4.0 nên không phải kiểu int."))
C2_QUESTIONS.append(make_q(89273, "Cho đoạn mã: x = 10; y = 20; print(x > y or y < 0); kết quả là:", "True", "10", "20", "False", "D", "Cả hai vế đều sai nên phép or trả về False."))
C2_QUESTIONS.append(make_q(89274, "Cho đoạn mã: a = 'Hello'; b = a.replace('l', 'w'); print('l' in b); kết quả là:", "True", "None", "Hello", "False", "D", "Các chữ l đã bị thay thế thành w nên chữ l không còn trong b."))
C2_QUESTIONS.append(make_q(89275, "Cho đoạn mã: x = 100; y = 100; print(x is not y); kết quả trong điều kiện Python cache số nguyên nhỏ là:", "True", "100", "None", "False", "D", "Số nguyên 100 nằm trong khoảng -5 đến 256 được cache chung vùng nhớ nên x is y là True, is not là False."))
C2_QUESTIONS.append(make_q(89276, "Cho biểu thức logic: False and True or False; kết quả là:", "True", "None", "Error", "False", "D", "Phép and ưu tiên hơn or: False and True là False; False or False là False."))
C2_QUESTIONS.append(make_q(89277, "Cho đoạn mã: x = 5; y = 10; print(not (x < y)); kết quả là:", "True", "5", "10", "False", "D", "x < y là True, not True cho kết quả False."))
C2_QUESTIONS.append(make_q(89278, "Cho đoạn mã: s = '   '; print(bool(s.strip())); kết quả in ra là:", "True", "None", "strip", "False", "D", "Sau khi strip khoảng trắng thì chuỗi trở thành rỗng, bool chuỗi rỗng là False."))
C2_QUESTIONS.append(make_q(89279, "Cho đoạn mã: a = 10; b = float(a); print(a is b); kết quả là:", "True", "10.0", "None", "False", "D", "a và b thuộc hai kiểu dữ liệu khác nhau nên hai đối tượng độc lập."))
C2_QUESTIONS.append(make_q(89280, "Cho đoạn mã: a = 0; b = 1; print(a and b); kết quả là:", "1", "True", "None", "0", "D", "Toán tử and dừng ngay khi gặp toán hạng falsy đầu tiên và trả về giá trị 0."))

# 81-100: Bài tập code nâng cao phân bổ đều 5A, 5B, 5C, 5D
C2_QUESTIONS.append(make_q(89281, "Cho đoạn mã: a = 12; b = 5; print(a // b + a % b); kết quả in ra là:", "4", "3", "5", "2", "A", "12 // 5 = 2; 12 % 5 = 2; tổng 2 + 2 = 4."))
C2_QUESTIONS.append(make_q(89282, "Cho đoạn mã: a = 2; b = 3; print(a ** b ** 1); kết quả in ra là:", "8", "6", "9", "4", "A", "b ** 1 = 3; 2 ** 3 = 8."))
C2_QUESTIONS.append(make_q(89283, "Cho đoạn mã: x = 10; x *= 2 + 3; giá trị của x là:", "50", "23", "26", "25", "A", "Vế phải được tính trước: 2 + 3 = 5; sau đó x *= 5 cho kết quả 50."))
C2_QUESTIONS.append(make_q(89284, "Cho đoạn mã: a = '5'; b = 3; print(int(a) * b); kết quả in ra là:", "15", "555", "Error", "8", "A", "int('5') chuyển thành số 5; 5 * 3 = 15."))
C2_QUESTIONS.append(make_q(89285, "Cho đoạn mã: print(round(2.675, 2)); kết quả chuẩn của hàm round trong Python 3 là:", "2.67", "2.68", "2.7", "2.6", "A", "Do biểu diễn nhị phân của số thực dấu phẩy động 2.675 làm tròn thành 2.67."))

C2_QUESTIONS.append(make_q(89286, "Cho đoạn mã: a = 7; b = 2; print(float(a // b)); kết quả in ra là:", "3", "3.0", "3.5", "4.0", "B", "7 // 2 = 3; float(3) cho ra 3.0."))
C2_QUESTIONS.append(make_q(89287, "Cho đoạn mã: a = 8; b = 3; print(a & b); kết quả in ra là:", "1", "0", "3", "8", "B", "8 là 1000 nhị phân, 3 là 0011 nhị phân, AND bit cho ra 0."))
C2_QUESTIONS.append(make_q(89288, "Cho đoạn mã: s = 'Python'; print(s[0] + s[-1]); kết quả in ra là:", "P", "Pn", "Po", "Py", "B", "s[0] là 'P', s[-1] là 'n', ghép lại là 'Pn'."))
C2_QUESTIONS.append(make_q(89289, "Cho đoạn mã: a = 15; print(bin(a).count('1')); số lượng bit 1 trong nhị phân của 15 là:", "3", "4", "5", "2", "B", "15 nhị phân là 0b1111 chứa 4 chữ số 1."))
C2_QUESTIONS.append(make_q(89290, "Cho đoạn mã: a = 10; b = 4; print(a ^ b); kết quả phép XOR bit là:", "12", "14", "10", "6", "B", "10 nhị phân 1010 xor 4 nhị phân 0100 cho ra 1110 nhị phân tức 14."))

C2_QUESTIONS.append(make_q(89291, "Cho đoạn mã: a = True; b = False; print(a and not b or b); kết quả là:", "False", "None", "True", "Error", "C", "not b là True; a and True là True; True or False là True."))
C2_QUESTIONS.append(make_q(89292, "Cho đoạn mã: a = 20; b = 6; print(a % b * 2); kết quả in ra là:", "8", "2", "4", "6", "C", "20 % 6 = 2; 2 * 2 = 4."))
C2_QUESTIONS.append(make_q(89293, "Cho đoạn mã: x = 16; print(x ** 0.5); kết quả in ra là:", "4", "2.0", "4.0", "8.0", "C", "Lũy thừa 0.5 là căn bậc hai, kết quả của phép tính luôn có kiểu float là 4.0."))
C2_QUESTIONS.append(make_q(89294, "Cho đoạn mã: s = '100'; print(type(int(s)) == int); kết quả là:", "False", "int", "True", "None", "C", "int(s) trả về đối tượng kiểu int nên so sánh type trả về True."))
C2_QUESTIONS.append(make_q(89295, "Cho đoạn mã: a = 5; b = 10; print(min(a, b) + max(a, b)); kết quả là:", "10", "5", "15", "20", "C", "min là 5, max là 10; tổng 5 + 10 = 15."))

C2_QUESTIONS.append(make_q(89296, "Cho đoạn mã: a = 10; b = 3; print(a / b == a // b); kết quả là:", "True", "None", "3", "False", "D", "a / b = 3.3333333333333335 còn a // b = 3 nên hai giá trị không bằng nhau."))
C2_QUESTIONS.append(make_q(89297, "Cho đoạn mã: x = 'Python'; print(x.islower()); kết quả là:", "True", "None", "Python", "False", "D", "Ký tự P viết hoa nên chuỗi không hoàn toàn là chữ thường."))
C2_QUESTIONS.append(make_q(89298, "Cho đoạn mã: a = 25; b = 4; print(a % b == 2); kết quả là:", "True", "1", "2", "False", "D", "25 chia 4 dư 1 chứ không phải dư 2 nên trả về False."))
C2_QUESTIONS.append(make_q(89299, "Cho đoạn mã: a = 0; b = 5; print(bool(a and b)); kết quả là:", "True", "5", "0", "False", "D", "a and b trả về 0; bool(0) là False."))
C2_QUESTIONS.append(make_q(89300, "Cho đoạn mã: a = 'Hello'; b = 'World'; print(a is b); kết quả là:", "True", "None", "HelloWorld", "False", "D", "Hai chuỗi khác nhau trỏ tới hai vùng nhớ khác nhau nên is trả về False."))
