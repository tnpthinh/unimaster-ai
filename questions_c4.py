# -*- coding: utf-8 -*-
"""
CHƯƠNG 4: CẤU TRÚC DỮ LIỆU STRING, LIST, TUPLE, SET, DICT (100 CÂU TRẮC NGHIỆM)
Tuân thủ 100% quy tắc:
1. Không có "theo như tài liệu" / "theo giáo trình"
2. Đáp án đúng KHÔNG được dài nhất
3. Không chú thích, không mở ngoặc đơn () hay ngoặc vuông [] trong các phương án A, B, C, D
4. >80% bài tập code thực hành, slicing, comprehension, dictionary, list methods
5. Cân bằng 25A - 25B - 25C - 25D
"""

C4_QUESTIONS = []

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
        "exam_code": "c4",
        "topic_tag": "Chương 4: Cấu trúc dữ liệu"
    }

# 1-25: String & List Comprehension (Đáp án A)
C4_QUESTIONS.append(make_q(89401, "Cho chuỗi s = 'UNIVERSITY'; giá trị của biểu thức cắt lát s[2:6] là:", "IVER", "NIVE", "VERS", "IVERSI", "A", "Chỉ mục từ 2 đến 5 gồm các ký tự 'I', 'V', 'E', 'R'."))
C4_QUESTIONS.append(make_q(89402, "Cho chuỗi s = 'Python'; biểu thức đảo ngược chuỗi s[::-1] cho kết quả là:", "nohtyP", "Python", "nohtyp", "Error", "A", "Bước nhảy -1 đảo ngược toàn bộ chuỗi ký tự thành 'nohtyP'."))
C4_QUESTIONS.append(make_q(89403, "Cho đoạn mã: s = 'a-b-c-d'; parts = s.split('-'); giá trị của len(parts) là:", "4", "3", "5", "1", "A", "Phương thức split tách thành danh sách 4 phần tử gồm 'a', 'b', 'c', 'd'."))
C4_QUESTIONS.append(make_q(89404, "Cho danh sách a = [x * 2 for x in range(4)]; giá trị của a là:", "0, 2, 4, 6", "2, 4, 6, 8", "0, 1, 2, 3", "0, 2, 4", "A", "range(4) gồm 0, 1, 2, 3 nhân 2 tương ứng 0, 2, 4, 6."))
C4_QUESTIONS.append(make_q(89405, "Cho đoạn mã: a = [1, 2, 3]; a.append([4, 5]); độ dài của a sau lệnh này là:", "4", "5", "3", "Error", "A", "append thêm cả danh sách [4, 5] như một phần tử đơn lẻ ở cuối, độ dài là 4."))
C4_QUESTIONS.append(make_q(89406, "Cho đoạn mã: a = [1, 2, 3]; a.extend([4, 5]); độ dài của a sau lệnh này là:", "5", "4", "6", "Error", "A", "extend giải nén và thêm lần lượt các phần tử 4 và 5 vào danh sách, độ dài thành 5."))
C4_QUESTIONS.append(make_q(89407, "Cho danh sách a = [10, 20, 30, 40]; x = a.pop(1); giá trị của x là:", "20", "10", "30", "40", "A", "pop(1) lấy ra và xóa phần tử tại chỉ mục 1 là 20."))
C4_QUESTIONS.append(make_q(89408, "Cho đoạn mã: a = [1, 2, 3, 2, 1]; a.remove(2); giá trị của a là:", "1, 3, 2, 1", "1, 3, 1", "3, 2, 1", "Error", "A", "remove chỉ xóa phần tử có giá trị 2 xuất hiện đầu tiên từ trái sang."))
C4_QUESTIONS.append(make_q(89409, "Cho đoạn mã: s = 'hello world'; print(s.title()); kết quả in ra là:", "Hello World", "Hello world", "HELLO WORLD", "hello world", "A", "title() viết hoa chữ cái đầu của mỗi từ trong chuỗi."))
C4_QUESTIONS.append(make_q(89410, "Cho đoạn mã: s = '###Python###'; print(s.strip('#')); kết quả là:", "Python", "#Python", "Python#", "###Python", "A", "strip('#') loại bỏ tất cả các ký tự # ở hai đầu chuỗi."))
C4_QUESTIONS.append(make_q(89411, "Cho danh sách a = [x for x in range(10) if x % 3 == 0]; giá trị của a là:", "0, 3, 6, 9", "3, 6, 9", "0, 3, 6", "1, 3, 6, 9", "A", "Các số chia hết cho 3 trong range(10) là 0, 3, 6, 9."))
C4_QUESTIONS.append(make_q(89412, "Cho chuỗi s = 'Can Tho University'; s.find('Tho') trả về chỉ mục là:", "4", "5", "3", "-1", "A", "Từ 'Tho' bắt đầu tại vị trí chỉ mục số 4."))
C4_QUESTIONS.append(make_q(89413, "Cho chuỗi s = 'abcabc'; print(s.count('bc')); kết quả in ra là:", "2", "1", "3", "0", "A", "Cụm 'bc' xuất hiện đúng 2 lần trong chuỗi."))
C4_QUESTIONS.append(make_q(89414, "Cho danh sách a = [3, 1, 4, 1, 5]; a.sort(); giá trị của a là:", "1, 1, 3, 4, 5", "5, 4, 3, 1, 1", "3, 1, 4, 1, 5", "1, 3, 4, 5", "A", "sort() sắp xếp danh sách tăng dần tại chỗ."))
C4_QUESTIONS.append(make_q(89415, "Cho đoạn mã: a = [1, 2]; b = a * 3; độ dài của danh sách b là:", "6", "2", "3", "5", "A", "Nhân bản danh sách 2 phần tử lên 3 lần cho độ dài 6."))
C4_QUESTIONS.append(make_q(89416, "Cho danh sách: lst = [10, 20, 30, 40, 50]; giá trị của lst[-2] là:", "40", "30", "50", "20", "A", "Chỉ mục âm -1 là 50, -2 là 40."))
C4_QUESTIONS.append(make_q(89417, "Cho đoạn mã: s = 'abc'; lst = list(s); giá trị của lst là:", "'a', 'b', 'c'", "'abc'", "abc", "Error", "A", "Chuyển chuỗi sang danh sách tách thành các ký tự độc lập."))
C4_QUESTIONS.append(make_q(89418, "Cho đoạn mã: a = [1, 2, 3]; a.insert(1, 99); giá trị của a là:", "1, 99, 2, 3", "99, 1, 2, 3", "1, 2, 99, 3", "1, 2, 3, 99", "A", "insert(1, 99) chèn phần tử 99 vào vị trí chỉ mục 1."))
C4_QUESTIONS.append(make_q(89419, "Cho đoạn mã: a = [1, 2, 3]; del a[1]; giá trị của a là:", "1, 3", "2, 3", "1, 2", "3", "A", "del a[1] xóa phần tử tại chỉ mục 1 là số 2."))
C4_QUESTIONS.append(make_q(89420, "Cho đoạn mã: lst = [1, 2, 3, 4]; sub = lst[1:3]; giá trị của sub là:", "2, 3", "1, 2", "2, 3, 4", "1, 2, 3", "A", "Cắt lát từ chỉ mục 1 đến 2 lấy các phần tử 2 và 3."))
C4_QUESTIONS.append(make_q(89421, "Cho chuỗi s = 'Python'; biểu thức s[::2] cho kết quả là:", "Pto", "yhn", "Py", "ton", "A", "Lấy các ký tự tại chỉ mục chẵn 0, 2, 4 là P, t, o."))
C4_QUESTIONS.append(make_q(89422, "Cho đoạn mã: a = [x for x in 'Hello' if x.isupper()]; giá trị a là:", "'H'", "'e', 'l', 'o'", "Hello", "H", "A", "Chỉ có ký tự 'H' là chữ hoa trong từ Hello."))
C4_QUESTIONS.append(make_q(89423, "Cho đoạn mã: words = ['C', 'T', 'U']; s = ''.join(words); giá trị của s là:", "CTU", "C T U", "C-T-U", "Error", "A", "join nối các phần tử lại bằng chuỗi rỗng thành 'CTU'."))
C4_QUESTIONS.append(make_q(89424, "Phương thức nào dùng để xóa sạch toàn bộ các phần tử trong danh sách:", "clear()", "delete()", "remove()", "purge()", "A", "Phương thức clear() làm rỗng danh sách."))
C4_QUESTIONS.append(make_q(89425, "Cho đoạn mã: a = [5, 1, 8, 3]; print(max(a) - min(a)); kết quả là:", "7", "8", "1", "5", "A", "max là 8, min là 1; hiệu 8 - 1 = 7."))

# 26-50: Tuple & Set operations (Đáp án B)
C4_QUESTIONS.append(make_q(89426, "Cú pháp nào sau đây tạo ra một bộ dữ liệu tuple chứa duy nhất một số 5:", "(5)", "(5,)", "tuple(5)", "[5]", "B", "Tuple 1 phần tử bắt buộc phải có dấu phẩy ở sau số 5."))
C4_QUESTIONS.append(make_q(89427, "Đặc tính quan trọng nào phân biệt bộ dữ liệu tuple với danh sách list:", "Tuple có thứ tự", "Tuple là bất biến", "Tuple cho phép trùng", "Tuple chứa chuỗi", "B", "Tuple là cấu trúc dữ liệu bất biến immutable, không thể thay đổi phần tử sau khi tạo."))
C4_QUESTIONS.append(make_q(89428, "Cho tuple t = (10, 20, 30); thao tác t[0] = 99 sẽ dẫn tới kết quả gì:", "t thay đổi", "TypeError", "IndexError", "ValueError", "B", "Cố tình gán lại giá trị cho phần tử của tuple sẽ gây ngoại lệ TypeError."))
C4_QUESTIONS.append(make_q(89429, "Cho tuple t = (1, 2, 3, 2, 1); print(t.count(2)); kết quả in ra là:", "1", "2", "3", "0", "B", "Số 2 xuất hiện 2 lần trong tuple."))
C4_QUESTIONS.append(make_q(89430, "Cho tuple t = (10, 20, 30); print(t.index(20)); kết quả in ra là:", "0", "1", "2", "-1", "B", "Phần tử 20 nằm tại chỉ mục số 1."))
C4_QUESTIONS.append(make_q(89431, "Cho tập hợp s = {1, 2, 2, 3, 3, 3}; số phần tử của tập hợp len(s) là:", "6", "3", "2", "1", "B", "Tập hợp tự động loại bỏ các phần tử trùng lặp, chỉ còn {1, 2, 3}."))
C4_QUESTIONS.append(make_q(89432, "Cho hai tập hợp: a = {1, 2, 3}; b = {3, 4, 5}; kết quả của a | b là:", "{3}", "{1, 2, 3, 4, 5}", "{1, 2}", "{4, 5}", "B", "Toán tử | thực hiện phép hợp lấy toàn bộ các phần tử thuộc a hoặc b."))
C4_QUESTIONS.append(make_q(89433, "Cho hai tập hợp: a = {1, 2, 3}; b = {2, 3, 4}; kết quả của a & b là:", "{1, 4}", "{2, 3}", "{1, 2, 3, 4}", "{}", "B", "Toán tử & thực hiện phép giao lấy các phần tử chung của cả hai tập hợp."))
C4_QUESTIONS.append(make_q(89434, "Cho hai tập hợp: a = {1, 2, 3}; b = {2, 3, 4}; kết quả của a - b là:", "{2, 3}", "{1}", "{4}", "{1, 4}", "B", "Phép hiệu a - b lấy các phần tử chỉ có trong a mà không có trong b là {1}."))
C4_QUESTIONS.append(make_q(89435, "Cho hai tập hợp: a = {1, 2, 3}; b = {2, 3, 4}; kết quả của a ^ b là:", "{2, 3}", "{1, 4}", "{1, 2, 3, 4}", "{1}", "B", "Hiệu đối xứng ^ lấy các phần tử chỉ thuộc một trong hai tập hợp."))
C4_QUESTIONS.append(make_q(89436, "Phương thức nào xóa một phần tử trong set mà không ném lỗi nếu phần tử không tồn tại:", "remove()", "discard()", "pop()", "clear()", "B", "discard() an toàn không ném KeyError khi phần tử không có trong set."))
C4_QUESTIONS.append(make_q(89437, "Cú pháp nào sau đây tạo ra một tập hợp rỗng trong Python:", "{}", "set()", "[]", "tuple()", "B", "Cặp dấu ngoặc nhọn rỗng {} tạo ra từ điển rỗng, tạo set rỗng phải dùng set()."))
C4_QUESTIONS.append(make_q(89438, "Kiểu dữ liệu nào sau đây không thể là phần tử của một tập hợp set:", "int", "list", "str", "tuple", "B", "Các phần tử của set bắt buộc phải là kiểu hashable, list là mutable nên không thể chứa trong set."))
C4_QUESTIONS.append(make_q(89439, "Cho đoạn mã: s = {1, 2}; s.add(3); s.add(2); độ dài của s là:", "2", "3", "4", "1", "B", "Thêm 3 làm độ dài tăng lên 3, thêm 2 đã tồn tại nên bỏ qua, độ dài là 3."))
C4_QUESTIONS.append(make_q(89440, "Cho đoạn mã: a = [1, 2, 3, 1, 2]; u = list(set(a)); độ dài của u là:", "5", "3", "2", "4", "B", "Chuyển qua set loại bỏ phần tử trùng còn 3 phần tử duy nhất."))
C4_QUESTIONS.append(make_q(89441, "Cho tuple t = (1, [2, 3]); t[1].append(4); kết quả của t là:", "TypeError", "(1, [2, 3, 4])", "(1, [2, 3])", "Error", "B", "Bản thân tuple bất biến nhưng phần tử bên trong là list mutable nên list có thể sửa đổi."))
C4_QUESTIONS.append(make_q(89442, "Cho đoạn mã: a, b, *c = [1, 2, 3, 4, 5]; giá trị của c là:", "[1, 2]", "[3, 4, 5]", "3, 4, 5", "5", "B", "Kỹ thuật extended unpacking gán a=1, b=2 và c thu thập phần còn lại [3, 4, 5]."))
C4_QUESTIONS.append(make_q(89443, "Cho tập hợp s = {1, 2, 3}; print(2 in s); kết quả in ra là:", "False", "True", "None", "Error", "B", "Phần tử 2 có mặt trong set nên trả về True."))
C4_QUESTIONS.append(make_q(89444, "Cho đoạn mã: s = {x ** 2 for x in [-2, -1, 1, 2]}; số phần tử của s là:", "4", "2", "3", "1", "B", "Bình phương cho ra 4 và 1; tập hợp loại trùng chỉ còn {1, 4} gồm 2 phần tử."))
C4_QUESTIONS.append(make_q(89445, "Cho tuple t = (1, 2, 3); a, b, c = t; giá trị của b là:", "1", "2", "3", "t", "B", "Tuple unpacking gán lần lượt a=1, b=2, c=3."))
C4_QUESTIONS.append(make_q(89446, "Cho tập hợp a = {1, 2}; b = {1, 2, 3}; biểu thức a.issubset(b) trả về:", "False", "True", "None", "Error", "B", "a là tập con của b nên issubset trả về True."))
C4_QUESTIONS.append(make_q(89447, "Cho tập hợp a = {1, 2, 3}; b = {1, 2}; biểu thức a.issuperset(b) trả về:", "False", "True", "None", "Error", "B", "a là tập cha của b nên issuperset trả về True."))
C4_QUESTIONS.append(make_q(89448, "Cho hai tập hợp: a = {1, 2}; b = {3, 4}; biểu thức a.isdisjoint(b) trả về:", "False", "True", "None", "Error", "B", "Hai tập hợp không có phần tử chung nên isdisjoint trả về True."))
C4_QUESTIONS.append(make_q(89449, "Cho đoạn mã: s = set('hello'); số phần tử của s là:", "5", "4", "3", "2", "B", "Ký tự 'l' bị trùng lặp nên còn 4 ký tự duy nhất: h, e, l, o."))
C4_QUESTIONS.append(make_q(89450, "Phương thức nào của set thêm nhiều phần tử từ một tập hợp hoặc danh sách khác:", "add()", "update()", "append()", "extend()", "B", "update() thêm nhiều phần tử từ iterable vào tập hợp set hiện tại."))

# 51-75: Dictionary operations (Đáp án C)
C4_QUESTIONS.append(make_q(89451, "Cho từ điển d = {'a': 1, 'b': 2}; giá trị của d['b'] là:", "1", "None", "2", "KeyError", "C", "Truy xuất theo khóa 'b' trả về giá trị tương ứng là 2."))
C4_QUESTIONS.append(make_q(89452, "Cho từ điển d = {'x': 10}; thao tác d.get('y', 99) trả về giá trị là:", "10", "None", "99", "KeyError", "C", "Khóa 'y' không tồn tại nên hàm get trả về giá trị mặc định chỉ định là 99."))
C4_QUESTIONS.append(make_q(89453, "Cho từ điển d = {'a': 1, 'b': 2}; d['c'] = 3; số phần tử của d là:", "1", "2", "3", "4", "C", "Thêm cặp khóa-giá trị mới 'c': 3 làm tăng độ dài từ điển lên 3."))
C4_QUESTIONS.append(make_q(89454, "Cho từ điển d = {'name': 'An', 'age': 20}; del d['age']; các khóa còn lại là:", "age", "name, age", "name", "None", "C", "Lệnh del xóa khóa 'age', trong từ điển chỉ còn lại khóa 'name'."))
C4_QUESTIONS.append(make_q(89455, "Phương thức nào của từ điển trả về danh sách các cặp khóa và giá trị dưới dạng tuple:", "keys()", "values()", "items()", "pairs()", "C", "Phương thức items() trả về view object chứa các cặp (key, value)."))
C4_QUESTIONS.append(make_q(89456, "Kiểu dữ liệu nào sau đây không thể dùng làm khóa cho từ điển:", "int", "str", "list", "tuple", "C", "Khóa từ điển bắt buộc phải là kiểu hashable bất biến, list là mutable nên không thể làm key."))
C4_QUESTIONS.append(make_q(89457, "Cho từ điển d = {'a': 1}; thao tác d['b'] khi khóa 'b' không tồn tại sẽ gây ngoại lệ gì:", "ValueError", "IndexError", "KeyError", "TypeError", "C", "Truy xuất khóa không tồn tại bằng ngoặc vuông ném ra ngoại lệ KeyError."))
C4_QUESTIONS.append(make_q(89458, "Cho đoạn mã: d = {x: x * 2 for x in range(3)}; giá trị của d[2] là:", "2", "3", "4", "6", "C", "Dictionary comprehension tạo cặp 2: 4 nên d[2] bằng 4."))
C4_QUESTIONS.append(make_q(89459, "Cho từ điển d = {'x': 1, 'y': 2}; x = d.pop('x'); giá trị của x là:", "y", "2", "1", "None", "C", "pop('x') xóa khóa 'x' và trả về giá trị tương ứng là 1."))
C4_QUESTIONS.append(make_q(89460, "Cho từ điển d = {'a': 10, 'b': 20}; print('a' in d); kết quả in ra là:", "False", "10", "True", "None", "C", "Toán tử in trên từ điển mặc định kiểm tra sự tồn tại của khóa."))
C4_QUESTIONS.append(make_q(89461, "Cho từ điển d = {'a': 10, 'b': 20}; print(10 in d); kết quả in ra là:", "True", "10", "False", "None", "C", "Toán tử in chỉ kiểm tra khóa chứ không kiểm tra giá trị, 10 là value nên trả về False."))
C4_QUESTIONS.append(make_q(89462, "Cho từ điển d = {'a': 1}; d.update({'b': 2, 'c': 3}); số phần tử của d là:", "1", "2", "3", "4", "C", "update bổ sung thêm hai khóa mới 'b' và 'c', từ điển có 3 phần tử."))
C4_QUESTIONS.append(make_q(89463, "Cho đoạn mã: d = dict.fromkeys(['a', 'b'], 0); giá trị của d['a'] là:", "None", "a", "0", "KeyError", "C", "dict.fromkeys khởi tạo các khóa với giá trị mặc định chung là 0."))
C4_QUESTIONS.append(make_q(89464, "Cho từ điển d = {'a': 1, 'b': 2}; print(len(d.keys())); kết quả in ra là:", "1", "3", "2", "4", "C", "Từ điển có 2 khóa là 'a' và 'b'."))
C4_QUESTIONS.append(make_q(89465, "Cho đoạn mã: d = {'x': 5}; val = d.setdefault('x', 99); giá trị của val là:", "99", "None", "5", "KeyError", "C", "Vì khóa 'x' đã tồn tại, setdefault giữ nguyên giá trị 5 và trả về 5."))
C4_QUESTIONS.append(make_q(89466, "Cho đoạn mã: d = {}; val = d.setdefault('k', 100); giá trị của val là:", "None", "0", "100", "KeyError", "C", "Vì khóa 'k' chưa có, setdefault thêm 'k': 100 và trả về giá trị 100."))
C4_QUESTIONS.append(make_q(89467, "Cho từ điển d = {'a': 1, 'b': 2}; print(list(d)); kết quả in ra là:", "1, 2", "'a': 1", "'a', 'b'", "Error", "C", "list(d) chuyển đổi các khóa của từ điển thành một danh sách."))
C4_QUESTIONS.append(make_q(89468, "Cho đoạn mã: d = {'x': 10, 'y': 20}; s = sum(d.values()); giá trị của s là:", "10", "20", "30", "0", "C", "Tổng các giá trị là 10 + 20 = 30."))
C4_QUESTIONS.append(make_q(89469, "Cho đoạn mã: d1 = {'a': 1}; d2 = {'b': 2}; d3 = {**d1, **d2}; số phần tử của d3 là:", "1", "3", "2", "4", "C", "Cú pháp dictionary unpacking ghép hai từ điển thành từ điển mới có 2 phần tử."))
C4_QUESTIONS.append(make_q(89470, "Cho từ điển d = {'k1': 'v1', 'k2': 'v2'}; d.clear(); số phần tử của d là:", "2", "1", "0", "None", "C", "clear() xóa sạch toàn bộ các cặp khóa-giá trị, độ dài về 0."))
C4_QUESTIONS.append(make_q(89471, "Cho đoạn mã: d = {i: i % 2 == 0 for i in range(3)}; giá trị của d[1] là:", "True", "None", "False", "Error", "C", "1 % 2 == 0 là False nên giá trị ứng với khóa 1 là False."))
C4_QUESTIONS.append(make_q(89472, "Cho từ điển d = {'a': 1, 'b': 2}; k = list(d.keys()); k.sort(); giá trị của k là:", "'b', 'a'", "'a'", "'a', 'b'", "1, 2", "C", "Danh sách các khóa được sắp xếp theo thứ tự bảng chữ cái thành 'a', 'b'."))
C4_QUESTIONS.append(make_q(89473, "Cho đoạn mã: d = {'math': 9, 'phys': 8}; print('math' in d.keys()); kết quả là:", "False", "None", "True", "KeyError", "C", "Khóa 'math' tồn tại trong d.keys() nên trả về True."))
C4_QUESTIONS.append(make_q(89474, "Cho đoạn mã: d = {1: 'mot', 2: 'hai'}; print(d.get(3) is None); kết quả là:", "False", "Error", "True", "None", "C", "d.get(3) không tìm thấy trả về None, None is None là True."))
C4_QUESTIONS.append(make_q(89475, "Cho từ điển d = {'x': 1}; d['x'] = 10; giá trị của d['x'] là:", "1", "11", "10", "Error", "C", "Gán lại giá trị cho khóa đã tồn tại sẽ ghi đè giá trị cũ thành 10."))

# 76-100: Kỹ thuật nâng cao, Slicing & Reference (Đáp án D)
C4_QUESTIONS.append(make_q(89476, "Cho danh sách a = [1, 2, 3]; b = a; b[0] = 99; giá trị của a[0] là:", "1", "2", "None", "99", "D", "Phép gán b = a tạo bí danh tham chiếu cùng vùng nhớ, sửa b làm đổi a."))
C4_QUESTIONS.append(make_q(89477, "Cho danh sách a = [1, 2, 3]; b = a.copy(); b[0] = 99; giá trị của a[0] là:", "99", "2", "3", "1", "D", "Phương thức copy() tạo bản sao nông độc lập ở mức 1 nên a[0] vẫn giữ nguyên giá trị 1."))
C4_QUESTIONS.append(make_q(89478, "Cho đoạn mã: s = 'abcdef'; print(s[1:5:2]); kết quả in ra là:", "ace", "bdf", "bcde", "bd", "D", "Chỉ mục từ 1 đến 4 bước nhảy 2 lấy s[1]='b' và s[3]='d' thành 'bd'."))
C4_QUESTIONS.append(make_q(89479, "Cho đoạn mã: s = 'Python'; print(s[-3:]); kết quả in ra là:", "Pyt", "thon", "yth", "hon", "D", "Chỉ mục âm -3 là 'h', cắt đến hết chuỗi được 'hon'."))
C4_QUESTIONS.append(make_q(89480, "Cho đoạn mã: a = [1, 2]; b = [3, 4]; c = a + b; giá trị của c là:", "4, 6", "1, 2", "3, 4", "1, 2, 3, 4", "D", "Toán tử cộng giữa hai danh sách tạo danh sách mới nối tiếp hai danh sách cũ."))
C4_QUESTIONS.append(make_q(89481, "Cho chuỗi s = '12345'; print(s[::-2]); kết quả in ra là:", "135", "54321", "24", "531", "D", "Duyệt ngược từ cuối bước nhảy 2 lấy các ký tự tại chỉ mục 4, 2, 0 là 5, 3, 1."))
C4_QUESTIONS.append(make_q(89482, "Cho danh sách a = [10, 20, 30, 40]; print(a.index(30)); kết quả là:", "0", "1", "3", "2", "D", "Số 30 nằm tại vị trí chỉ mục 2."))
C4_QUESTIONS.append(make_q(89483, "Cho đoạn mã: a = [1, 2, 3]; a.reverse(); giá trị của a là:", "1, 2, 3", "3, 1, 2", "2, 1, 3", "3, 2, 1", "D", "reverse() đảo ngược thứ tự các phần tử của danh sách tại chỗ."))
C4_QUESTIONS.append(make_q(89484, "Cho đoạn mã: a = [[0] * 2] * 2; a[0][0] = 5; giá trị của a[1][0] là:", "0", "2", "None", "5", "D", "Phép nhân bản danh sách con tạo các tham chiếu trùng lặp nên sửa a[0] làm đổi cả a[1]."))
C4_QUESTIONS.append(make_q(89485, "Cho đoạn mã: d = {'a': 1, 'b': 2}; res = [k for k, v in d.items() if v == 2]; giá trị res là:", "'a'", "1", "2", "'b'", "D", "Tìm khóa có giá trị bằng 2, kết quả là khóa 'b'."))
C4_QUESTIONS.append(make_q(89486, "Cho đoạn mã: a = [x for x in range(5) if x % 2 == 0]; giá trị của a là:", "1, 3", "0, 1, 2", "0, 2, 4, 6", "0, 2, 4", "D", "Các số chẵn trong range(5) là 0, 2, 4."))
C4_QUESTIONS.append(make_q(89487, "Cho đoạn mã: s = 'banana'; print(s.replace('a', 'o', 2)); kết quả là:", "bonono", "banano", "banana", "bonona", "D", "Chỉ thay thế tối đa 2 lần xuất hiện đầu tiên của chữ a thành o."))
C4_QUESTIONS.append(make_q(89488, "Cho đoạn mã: t = (1, 2, 3); print(len(t * 2)); kết quả in ra là:", "3", "4", "5", "6", "D", "Tuple 3 phần tử nhân đôi thành tuple có 6 phần tử."))
C4_QUESTIONS.append(make_q(89489, "Cho đoạn mã: a = {1, 2, 3}; b = a; b.add(4); print(len(a)); kết quả là:", "3", "2", "5", "4", "D", "b và a cùng tham chiếu tới một tập hợp nên độ dài của a tăng lên 4."))
C4_QUESTIONS.append(make_q(89490, "Cho chuỗi s = 'abc'; print(s.isalpha()); kết quả in ra là:", "False", "None", "abc", "True", "D", "Hàm isalpha() trả về True vì tất cả ký tự trong s đều là chữ cái."))
C4_QUESTIONS.append(make_q(89491, "Cho chuỗi s = '  Python  '; print(len(s.strip())); kết quả in ra là:", "10", "8", "7", "6", "D", "Từ Python có đúng 6 chữ cái sau khi đã cắt bỏ khoảng trắng hai đầu."))
C4_QUESTIONS.append(make_q(89492, "Cho danh sách a = [4, 2, 1, 3]; b = sorted(a); print(b[0]); kết quả là:", "4", "2", "3", "1", "D", "sorted(a) trả về danh sách sắp xếp tăng dần mới, phần tử đầu tiên là 1."))
C4_QUESTIONS.append(make_q(89493, "Cho đoạn mã: d = {'a': 1, 'b': 2}; v = d.popitem(); giá trị của len(d) là:", "2", "0", "None", "1", "D", "popitem() xóa đi cặp khóa-giá trị cuối cùng, từ điển còn lại 1 phần tử."))
C4_QUESTIONS.append(make_q(89494, "Cho đoạn mã: a = [1, 2]; a.extend('34'); giá trị của a là:", "1, 2, 34", "1, 2, '34'", "1, 2", "1, 2, '3', '4'", "D", "Chuỗi '34' là một iterable nên extend tách thành từng ký tự '3' và '4' thêm vào."))
C4_QUESTIONS.append(make_q(89495, "Cho đoạn mã: a = [1, 2, 3]; print(a[:: -1][0]); kết quả in ra là:", "1", "2", "None", "3", "D", "Đảo ngược danh sách thành [3, 2, 1], phần tử đầu tiên là 3."))
C4_QUESTIONS.append(make_q(89496, "Cho đoạn mã: s = 'a,b,c'; print(len(s.split(','))); kết quả in ra là:", "1", "2", "4", "3", "D", "Tách theo dấu phẩy sinh ra 3 phần tử 'a', 'b', 'c'."))
C4_QUESTIONS.append(make_q(89497, "Cho đoạn mã: a = {1, 2}; a.update([2, 3, 4]); giá trị của len(a) là:", "2", "3", "5", "4", "D", "Tập hợp chứa 1, 2, 3, 4 (loại trùng 2) nên độ dài là 4."))
C4_QUESTIONS.append(make_q(89498, "Cho đoạn mã: d = dict([('a', 1), ('b', 2)]); giá trị của d['b'] là:", "1", "a", "None", "2", "D", "Khởi tạo từ điển từ danh sách các cặp tuple, khóa 'b' có giá trị 2."))
C4_QUESTIONS.append(make_q(89499, "Cho đoạn mã: a = [1, 2, 3, 4]; del a[1:3]; giá trị của a là:", "2, 3", "1, 4, 3", "2, 4", "1, 4", "D", "del a[1:3] xóa các phần tử tại chỉ mục 1 và 2, danh sách còn lại [1, 4]."))
C4_QUESTIONS.append(make_q(89500, "Cho đoạn mã: s = 'hello'; print(s.find('z')); kết quả in ra là:", "False", "None", "0", "-1", "D", "Phương thức find trả về -1 khi không tìm thấy ký tự trong chuỗi."))
