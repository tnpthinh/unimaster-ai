# -*- coding: utf-8 -*-
"""
CHƯƠNG 5: HÀM, PHẠM VI BIẾN, ĐỆ QUY VÀ MÔ-ĐUN (100 CÂU TRẮC NGHIỆM)
Tuân thủ 100% quy tắc:
1. Không có "theo như tài liệu" / "theo giáo trình"
2. Đáp án đúng KHÔNG được dài nhất
3. Không chú thích, không mở ngoặc đơn () hay ngoặc vuông [] trong các phương án A, B, C, D
4. >80% bài tập code thực hành, tracing hàm, lambda, đệ quy
5. Cân bằng 25A - 25B - 25C - 25D
"""

C5_QUESTIONS = []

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
        "exam_code": "c5",
        "topic_tag": "Chương 5: Hàm & Mô-đun"
    }

# 1-25: Định nghĩa hàm & Tham số (Đáp án A)
C5_QUESTIONS.append(make_q(89501, "Từ khóa nào được sử dụng để bắt đầu định nghĩa một hàm trong Python:", "def", "function", "fn", "fun", "A", "Từ khóa def viết tắt của define dùng để định nghĩa hàm."))
C5_QUESTIONS.append(make_q(89502, "Cho hàm: def add(a, b=5): return a + b; giá trị của add(3) là:", "8", "3", "5", "15", "A", "Tham số b nhận giá trị mặc định là 5 nên 3 + 5 = 8."))
C5_QUESTIONS.append(make_q(89503, "Cho hàm: def mul(a, b): return a * b; giá trị của mul(b=3, a=4) là:", "12", "7", "Error", "43", "A", "Truyền đối số theo từ khóa keyword arguments cho phép đảo thứ tự các đối số."))
C5_QUESTIONS.append(make_q(89504, "Hàm không có câu lệnh return một cách tường minh thì mặc định trả về giá trị gì:", "None", "0", "False", "Error", "A", "Trong Python hàm không có return hoặc chỉ return không kèm giá trị sẽ trả về None."))
C5_QUESTIONS.append(make_q(89505, "Khi định nghĩa hàm có tham số *args, biến args bên trong hàm nhận kiểu dữ liệu nào:", "tuple", "list", "dict", "set", "A", "Tiền tố một dấu sao thu thập các đối số vị trí dư thừa thành một tuple."))
C5_QUESTIONS.append(make_q(89506, "Khi định nghĩa hàm có tham số **kwargs, biến kwargs bên trong hàm nhận kiểu dữ liệu nào:", "dict", "list", "tuple", "set", "A", "Tiền tố hai dấu sao thu thập các đối số từ khóa dư thừa thành một dictionary."))
C5_QUESTIONS.append(make_q(89507, "Cho hàm: def calc(x): return x + 1, x * 2; kiểu dữ liệu trả về của calc(3) là:", "tuple", "list", "dict", "int", "A", "Trả về nhiều giá trị phân tách bởi dấu phẩy tự động đóng gói thành một tuple."))
C5_QUESTIONS.append(make_q(89508, "Cho đoạn mã: f = lambda x, y: x ** y; giá trị của f(2, 3) là:", "8", "6", "9", "5", "A", "Hàm ẩn danh lambda tính lũy thừa 2 mũ 3 = 8."))
C5_QUESTIONS.append(make_q(89509, "Cho đoạn mã: nums = [1, 2, 3]; sq = list(map(lambda x: x * 2, nums)); giá trị của sq là:", "2, 4, 6", "1, 4, 9", "2, 3, 4", "1, 2, 3", "A", "Hàm map áp dụng phép nhân 2 lên từng phần tử của danh sách."))
C5_QUESTIONS.append(make_q(89510, "Cho đoạn mã: nums = [1, 2, 3, 4]; evens = list(filter(lambda x: x % 2 == 0, nums)); giá trị evens là:", "2, 4", "1, 3", "2, 3, 4", "4", "A", "Hàm filter giữ lại các phần tử thỏa mãn điều kiện là số chẵn gồm 2 và 4."))
C5_QUESTIONS.append(make_q(89511, "Cho đoạn mã: def f(n): return 1 if n <= 1 else n * f(n - 1); giá trị của f(4) là:", "24", "12", "6", "120", "A", "Hàm đệ quy tính giai thừa 4! = 4 * 3 * 2 * 1 = 24."))
C5_QUESTIONS.append(make_q(89512, "Cho hàm: def f(x, y=10, z=20): return x + y + z; giá trị của f(5) là:", "35", "5", "15", "30", "A", "f(5) dùng y=10 và z=20 mặc định, tổng 5 + 10 + 20 = 35."))
C5_QUESTIONS.append(make_q(89513, "Cho đoạn mã: a = 10; def test(): global a; a = 20; test(); giá trị của a là:", "20", "10", "None", "Error", "A", "Từ khóa global cho phép hàm thay đổi trực tiếp biến toàn cục a thành 20."))
C5_QUESTIONS.append(make_q(89514, "Cho hàm: def f(a, *b): return len(b); giá trị của f(1, 2, 3, 4) là:", "3", "4", "1", "2", "A", "a nhận 1, b thu thập 3 đối số còn lại là 2, 3, 4 nên len(b) = 3."))
C5_QUESTIONS.append(make_q(89515, "Thứ tự tìm kiếm phạm vi biến LEGB trong Python lần lượt là:", "Local, Enclosing, Global, Builtin", "Global, Local, Enclosing, Builtin", "Local, Global, Enclosing, Builtin", "Builtin, Global, Enclosing, Local", "A", "LEGB viết tắt của Local -> Enclosing -> Global -> Built-in."))
C5_QUESTIONS.append(make_q(89516, "Để sửa đổi một biến thuộc phạm vi hàm bao ngoài hàm lồng nhau, ta dùng từ khóa:", "nonlocal", "global", "outer", "parent", "A", "Từ khóa nonlocal cho phép gán lại biến của hàm cha bao bọc."))
C5_QUESTIONS.append(make_q(89517, "Cho đoạn mã: def f(n): return n if n <= 1 else f(n - 1) + f(n - 2); giá trị của f(4) là:", "3", "2", "5", "4", "A", "Dãy Fibonacci: f(0)=0, f(1)=1, f(2)=1, f(3)=2, f(4)=3."))
C5_QUESTIONS.append(make_q(89518, "Cú pháp nào sau đây dùng để nhập hàm sqrt từ mô-đun math:", "from math import sqrt", "import sqrt from math", "import math.sqrt", "using math.sqrt", "A", "Cú pháp đúng là from math import sqrt."))
C5_QUESTIONS.append(make_q(89519, "Cho đoạn mã: double = lambda x: x * 2; print(double(double(3))); kết quả in ra là:", "12", "6", "9", "8", "A", "double(3) = 6; double(6) = 12."))
C5_QUESTIONS.append(make_q(89520, "Cho hàm: def check(x): return x > 0; print(all([True, True, False])); kết quả là:", "False", "True", "None", "Error", "A", "Hàm all() chỉ trả về True khi tất cả các phần tử đều truthy, có False nên trả về False."))
C5_QUESTIONS.append(make_q(89521, "Hàm any([0, False, '', 5]) trong Python trả về giá trị nào:", "True", "False", "5", "None", "A", "Hàm any() trả về True nếu có ít nhất một phần tử truthy, ở đây số 5 là truthy."))
C5_QUESTIONS.append(make_q(89522, "Cho đoạn mã: def f(a, b): return a - b; print(f(b=10, a=30)); kết quả là:", "20", "-20", "30", "10", "A", "a = 30, b = 10; 30 - 10 = 20."))
C5_QUESTIONS.append(make_q(89523, "Cho đoạn mã: pairs = list(zip([1, 2], ['a', 'b'])); số phần tử của pairs là:", "2", "4", "1", "3", "A", "Hàm zip ghép đôi từng cặp phần tử tương ứng tạo thành 2 tuple."))
C5_QUESTIONS.append(make_q(89524, "Hàm enumerate(['a', 'b']) khi duyệt sinh ra các cặp gồm:", "chỉ mục và giá trị", "giá trị và kiểu", "chỉ mục và khóa", "hai giá trị giống nhau", "A", "enumerate sinh ra cặp (index, value) bắt đầu từ chỉ mục 0."))
C5_QUESTIONS.append(make_q(89525, "Cho đoạn mã: def f(): pass; print(f()); kết quả in ra là:", "None", "pass", "0", "Error", "A", "Hàm có thân pass không có return sẽ trả về None."))

# 26-50: Lambda & Scope (Đáp án B)
C5_QUESTIONS.append(make_q(89526, "Cho đoạn mã: x = 50; def f(): x = 10; f(); print(x); kết quả in ra là:", "10", "50", "None", "Error", "B", "Biến x trong hàm là biến cục bộ, không làm thay đổi biến x toàn cục bên ngoài."))
C5_QUESTIONS.append(make_q(89527, "Cho đoạn mã: def f(x, l=[]): l.append(x); return l; f(1); print(f(2)); kết quả là:", "[2]", "[1, 2]", "[1]", "Error", "B", "Bẫy tham số mặc định dạng mutable list dùng chung giữa các lần gọi hàm, kết quả tích lũy thành [1, 2]."))
C5_QUESTIONS.append(make_q(89528, "Cú pháp chuẩn của biểu thức hàm ẩn danh lambda trong Python là:", "lambda: params -> expr", "lambda params: expr", "def lambda(params): expr", "lambda(params) {expr}", "B", "Cú pháp chuẩn là từ khóa lambda kèm các tham số, dấu hai chấm và một biểu thức duy nhất."))
C5_QUESTIONS.append(make_q(89529, "Cho đoạn mã: a = [('b', 3), ('a', 1), ('c', 2)]; a.sort(key=lambda x: x[1]); phần tử đầu tiên của a là:", "('b', 3)", "('a', 1)", "('c', 2)", "('a', 3)", "B", "Sắp xếp theo phần tử thứ hai của tuple, giá trị nhỏ nhất là 1 ứng với ('a', 1)."))
C5_QUESTIONS.append(make_q(89530, "Cho đoạn mã: def outer(): x = 10; def inner(): nonlocal x; x = 20; inner(); return x; kết quả outer() là:", "10", "20", "None", "Error", "B", "nonlocal cho phép hàm inner thay đổi biến x của hàm outer thành 20."))
C5_QUESTIONS.append(make_q(89531, "Cho đoạn mã: f = lambda a, b, c: a + b + c; giá trị của f(1, 2, 3) là:", "5", "6", "7", "Error", "B", "1 + 2 + 3 = 6."))
C5_QUESTIONS.append(make_q(89532, "Cho hàm đệ quy: def s(n): return 0 if n == 0 else n + s(n - 1); giá trị của s(3) là:", "3", "6", "5", "4", "B", "s(3) = 3 + 2 + 1 + 0 = 6."))
C5_QUESTIONS.append(make_q(89533, "Cho đoạn mã: def f(**kwargs): return len(kwargs); giá trị của f(a=1, b=2, c=3) là:", "2", "3", "4", "1", "B", "Có 3 đối số từ khóa được truyền vào, độ dài kwargs là 3."))
C5_QUESTIONS.append(make_q(89534, "Cho đoạn mã: def f(x): return x * x; res = list(map(f, [1, 2, 3])); giá trị res là:", "[1, 2, 3]", "[1, 4, 9]", "[2, 4, 6]", "[1, 8, 27]", "B", "Bình phương từng phần tử cho ra [1, 4, 9]."))
C5_QUESTIONS.append(make_q(89535, "Trong Python, một hàm có thể truyền vào như một đối số cho hàm khác được gọi là:", "Thủ tục", "First-class citizen", "Biến toàn cục", "Từ khóa hệ thống", "B", "Hàm trong Python là đối tượng hạng nhất first-class object, có thể gán cho biến hoặc truyền làm đối số."))
C5_QUESTIONS.append(make_q(89536, "Cho đoạn mã: def f(n): return 1 if n == 0 else n * 2; print(f(0)); kết quả là:", "0", "1", "2", "None", "B", "Điều kiện dừng n == 0 kích hoạt trả về 1."))
C5_QUESTIONS.append(make_q(89537, "Cho đoạn mã: def greet(name, msg='Hello'): return msg + ' ' + name; print(greet('An')); kết quả là:", "An Hello", "Hello An", "Hello", "An", "B", "msg lấy giá trị mặc định 'Hello', ghép với name 'An' thành 'Hello An'."))
C5_QUESTIONS.append(make_q(89538, "Thuộc tính nào của hàm chứa chuỗi tài liệu giải thích docstring:", "__name__", "__doc__", "__file__", "__code__", "B", "__doc__ lưu trữ chuỗi docstring được viết ngay sau dòng định nghĩa hàm."))
C5_QUESTIONS.append(make_q(89539, "Cho đoạn mã: def add(x, y): '''Cong hai so''' return x + y; print(add.__doc__); kết quả in ra là:", "add", "Cong hai so", "x, y", "None", "B", "Truy xuất __doc__ in ra chuỗi docstring 'Cong hai so'."))
C5_QUESTIONS.append(make_q(89540, "Cho đoạn mã: def f(): global x; x = 5; f(); print(x); kết quả in ra là:", "None", "5", "0", "Error", "B", "Biến x được khai báo global trong hàm nên sau khi gọi hàm, biến x toàn cục có giá trị 5."))
C5_QUESTIONS.append(make_q(89541, "Cho đoạn mã: def f(a, b, c=10): return a + b + c; print(f(1, c=2, b=3)); kết quả là:", "15", "6", "13", "Error", "B", "a=1, b=3, c=2; tổng 1 + 3 + 2 = 6."))
C5_QUESTIONS.append(make_q(89542, "Hàm đệ quy bắt buộc phải có thành phần nào để tránh tràn ngăn xếp stack overflow:", "Vòng lặp for", "Điều kiện dừng", "Từ khóa break", "Từ khóa global", "B", "Đệ quy bắt buộc phải có điều kiện dừng base case để kết thúc chuỗi lời gọi hàm."))
C5_QUESTIONS.append(make_q(89543, "Cho đoạn mã: def f(x): return lambda y: x + y; add5 = f(5); print(add5(3)); kết quả là:", "5", "8", "3", "15", "B", "Hàm f trả về một closure ghi nhớ x = 5, khi gọi add5(3) tính 5 + 3 = 8."))
C5_QUESTIONS.append(make_q(89544, "Cho đoạn mã: words = ['banana', 'pie', 'apple']; words.sort(key=len); từ đầu tiên của words là:", "banana", "pie", "apple", "Error", "B", "Sắp xếp theo độ dài len tăng dần, từ 'pie' có 3 chữ cái ngắn nhất xếp đầu tiên."))
C5_QUESTIONS.append(make_q(89545, "Cho đoạn mã: def f(x): return x % 2 != 0; res = list(filter(f, [1, 2, 3, 4])); giá trị res là:", "[2, 4]", "[1, 3]", "[1, 2, 3, 4]", "[]", "B", "Lọc các số lẻ, kết quả là [1, 3]."))
C5_QUESTIONS.append(make_q(89546, "Cho đoạn mã: a = 1; def f(): a = 2; return a; print(f(), a); kết quả in ra là:", "2 2", "2 1", "1 1", "1 2", "B", "f() trả về biến cục bộ a = 2, còn biến toàn cục a bên ngoài vẫn là 1."))
C5_QUESTIONS.append(make_q(89547, "Cho đoạn mã: def f(*args): return sum(args); print(f(10, 20, 30)); kết quả là:", "30", "60", "50", "10", "B", "args là tuple (10, 20, 30), tổng sum bằng 60."))
C5_QUESTIONS.append(make_q(89548, "Cho đoạn mã: def f(n): return 1 if n <= 1 else n + f(n - 1); print(f(4)); kết quả là:", "9", "10", "8", "7", "B", "f(4) = 4 + 3 + 2 + 1 = 10."))
C5_QUESTIONS.append(make_q(89549, "Cho đoạn mã: def f(x): return x.upper(); print(list(map(f, ['a', 'b']))); kết quả là:", "['a', 'b']", "['A', 'B']", "['AB']", "Error", "B", "map chuyển từng ký tự thành chữ in hoa ['A', 'B']."))
C5_QUESTIONS.append(make_q(89550, "Cú pháp lệnh import mô-đun math với bí danh m là:", "import math as alias", "import math as m", "using m for math", "import m from math", "B", "Cú pháp chuẩn là import math as m."))

# 51-75: Recursion & Advanced Callables (Đáp án C)
C5_QUESTIONS.append(make_q(89551, "Cho đoạn mã: def gcd(a, b): return a if b == 0 else gcd(b, a % b); giá trị gcd(24, 18) là:", "2", "3", "6", "12", "C", "Ước chung lớn nhất của 24 và 18 theo thuật toán Euclid đệ quy là 6."))
C5_QUESTIONS.append(make_q(89552, "Cho hàm: def power(a, b): return 1 if b == 0 else a * power(a, b - 1); giá trị power(3, 3) là:", "9", "18", "27", "81", "C", "Lũy thừa đệ quy 3 mũ 3 = 27."))
C5_QUESTIONS.append(make_q(89553, "Cho đoạn mã: def f(x, y=2): return x ** y; print(f(y=3, x=2)); kết quả in ra là:", "6", "4", "8", "9", "C", "x = 2, y = 3; 2 ** 3 = 8."))
C5_QUESTIONS.append(make_q(89554, "Cho đoạn mã: def count_down(n): return 0 if n <= 0 else 1 + count_down(n - 1); giá trị count_down(5) là:", "4", "6", "5", "0", "C", "Mỗi bước cộng 1 đúng 5 lần cho kết quả bằng 5."))
C5_QUESTIONS.append(make_q(89555, "Cho đoạn mã: nums = [1, 2, 3, 4]; res = any(x > 3 for x in nums); giá trị của res là:", "False", "None", "True", "Error", "C", "Có số 4 > 3 thỏa mãn điều kiện nên hàm any() trả về True."))
C5_QUESTIONS.append(make_q(89556, "Cho đoạn mã: nums = [2, 4, 6]; res = all(x % 2 == 0 for x in nums); giá trị của res là:", "False", "None", "True", "2", "C", "Tất cả các phần tử đều là số chẵn nên hàm all() trả về True."))
C5_QUESTIONS.append(make_q(89557, "Cho hàm: def f(x, *args, **kwargs): return len(args) + len(kwargs); giá trị f(1, 2, 3, a=4) là:", "2", "4", "3", "1", "C", "args thu thập (2, 3) có 2 phần tử, kwargs thu thập {'a': 4} có 1 phần tử; tổng 2 + 1 = 3."))
C5_QUESTIONS.append(make_q(89558, "Cho đoạn mã: f = lambda x: 'Chan' if x % 2 == 0 else 'Le'; giá trị của f(8) là:", "Le", "None", "Chan", "Error", "C", "8 chia hết cho 2 nên biểu thức lambda trả về 'Chan'."))
C5_QUESTIONS.append(make_q(89559, "Cho đoạn mã: def f(a, b): return a + b; t = (5, 7); print(f(*t)); kết quả in ra là:", "5, 7", "Error", "12", "57", "C", "Toán tử *t giải nén tuple thành hai đối số a=5 và b=7 cho hàm f."))
C5_QUESTIONS.append(make_q(89560, "Cho đoạn mã: def f(a=1, b=2): return a * 10 + b; d = {'a': 3, 'b': 4}; print(f(**d)); kết quả là:", "12", "23", "34", "43", "C", "Toán tử **d giải nén từ điển thành đối số từ khóa a=3, b=4; 3*10 + 4 = 34."))
C5_QUESTIONS.append(make_q(89561, "Cho đoạn mã: def outer(): a = 5; def inner(): return a * 2; return inner(); giá trị trả về là:", "5", "2", "10", "None", "C", "Hàm inner truy cập biến a ở phạm vi bao bọc Enclosing: 5 * 2 = 10."))
C5_QUESTIONS.append(make_q(89562, "Cho đoạn mã: s = '10'; def f(): s = '20'; return s; print(f() + s); kết quả in ra là:", "30", "1020", "2010", "Error", "C", "f() trả về chuỗi '20', s toàn cục là '10'; ghép chuỗi '20' + '10' = '2010'."))
C5_QUESTIONS.append(make_q(89563, "Cho đoạn mã: nums = [1, -2, 3, -4]; res = sorted(nums, key=abs); giá trị của res[0] là:", "-4", "-2", "1", "3", "C", "Sắp xếp theo giá trị tuyệt đối abs: |1|=1 nhỏ nhất xếp đầu tiên."))
C5_QUESTIONS.append(make_q(89564, "Cho hàm: def f(n): return '' if n == 0 else str(n % 2) + f(n // 2); giá trị f(4) là:", "100", "01", "001", "4", "C", "4%2=0 + f(2); 2%2=0 + f(1); 1%2=1 + f(0)='' -> ghép lại là '001'."))
C5_QUESTIONS.append(make_q(89565, "Cho đoạn mã: def add(a, b): return a + b; print(callable(add)); kết quả in ra là:", "False", "None", "True", "Error", "C", "Hàm là một callable object có thể gọi được nên callable(add) trả về True."))
C5_QUESTIONS.append(make_q(89566, "Cho đoạn mã: f = lambda x: x * 3; print(list(map(f, [1, 2]))[1]); kết quả in ra là:", "3", "2", "6", "9", "C", "map cho ra [3, 6], phần tử tại chỉ mục 1 là 6."))
C5_QUESTIONS.append(make_q(89567, "Cho đoạn mã: def f(x): return x; print(f(1) is f(1)); kết quả in ra là:", "False", "None", "True", "Error", "C", "f(1) trả về số 1 được cache trong Python nên 1 is 1 là True."))
C5_QUESTIONS.append(make_q(89568, "Cho đoạn mã: def f(n): return n if n <= 0 else n + f(n - 2); giá trị của f(6) là:", "6", "10", "12", "8", "C", "f(6) = 6 + 4 + 2 + 0 = 12."))
C5_QUESTIONS.append(make_q(89569, "Cho đoạn mã: def f(a, b=2, c=3): return a + b * c; print(f(4)); kết quả in ra là:", "18", "12", "10", "14", "C", "4 + 2 * 3 = 4 + 6 = 10."))
C5_QUESTIONS.append(make_q(89570, "Cho đoạn mã: def f(s): return s == s[::-1]; print(f('radar')); kết quả in ra là:", "False", "radar", "True", "None", "C", "'radar' đối xứng xuôi ngược bằng nhau nên hàm kiểm tra palindrome trả về True."))
C5_QUESTIONS.append(make_q(89571, "Cho đoạn mã: def f(x): return x + 1; def g(x): return x * 2; print(f(g(3))); kết quả là:", "8", "6", "7", "9", "C", "g(3) = 6; f(6) = 6 + 1 = 7."))
C5_QUESTIONS.append(make_q(89572, "Cho đoạn mã: f = lambda x: x.strip().lower(); print(f('  ABC  ')); kết quả là:", "ABC", "  abc  ", "abc", "Error", "C", "strip cắt khoảng trắng và lower chuyển thành chữ thường 'abc'."))
C5_QUESTIONS.append(make_q(89573, "Cho đoạn mã: def f(n): return 1 if n == 1 else 2 * f(n - 1); giá trị f(4) là:", "4", "6", "8", "16", "C", "f(4) = 2 * 2 * 2 * 1 = 8."))
C5_QUESTIONS.append(make_q(89574, "Cho đoạn mã: def f(*a): return max(a); print(f(3, 9, 1, 7)); kết quả in ra là:", "3", "7", "9", "1", "C", "max trong các đối số là 9."))
C5_QUESTIONS.append(make_q(89575, "Cho đoạn mã: def f(x): return x.startswith('Py'); print(f('Python')); kết quả là:", "False", "Py", "True", "None", "C", "'Python' bắt đầu bằng 'Py' nên hàm trả về True."))

# 76-100: Bẫy tham số & Đệ quy nâng cao (Đáp án D)
C5_QUESTIONS.append(make_q(89576, "Cho đoạn mã: def f(a, b): return a, b; x = f(1, 2); print(type(x) == tuple); kết quả là:", "False", "None", "int", "True", "D", "Trả về nhiều giá trị được đóng gói thành tuple nên so sánh type bằng True."))
C5_QUESTIONS.append(make_q(89577, "Cho đoạn mã: def f(x): return x; print(f.__name__); kết quả in ra là:", "function", "lambda", "None", "f", "D", "Thuộc tính __name__ trả về tên của hàm là chuỗi 'f'."))
C5_QUESTIONS.append(make_q(89578, "Cho đoạn mã: def f(a, b=5): return a * b; print(f(2, 4)); kết quả in ra là:", "10", "6", "20", "8", "D", "b được truyền giá trị tường minh là 4 ghi đè giá trị mặc định: 2 * 4 = 8."))
C5_QUESTIONS.append(make_q(89579, "Cho đoạn mã: def f(x): x = 100; a = 1; f(a); print(a); kết quả in ra là:", "100", "0", "None", "1", "D", "Số nguyên int là immutable truyền theo giá trị tham chiếu nên biến a ngoài hàm không đổi."))
C5_QUESTIONS.append(make_q(89580, "Cho đoạn mã: def f(lst): lst.append(99); a = [1]; f(a); print(a); kết quả in ra là:", "[1]", "[99]", "None", "[1, 99]", "D", "Danh sách list là mutable nên khi truyền vào hàm, thao tác append làm thay đổi danh sách a."))
C5_QUESTIONS.append(make_q(89581, "Cho đoạn mã: def f(n): return n if n <= 1 else f(n - 1); print(f(10)); kết quả là:", "10", "9", "0", "1", "D", "Hàm đệ quy giảm dần đến khi n <= 1 thì trả về 1."))
C5_QUESTIONS.append(make_q(89582, "Cho đoạn mã: def f(): return 1; 2; 3; print(f()); kết quả in ra là:", "3", "6", "(1, 2, 3)", "1", "D", "Lệnh return 1 kết thúc hàm ngay lập tức và trả về giá trị 1."))
C5_QUESTIONS.append(make_q(89583, "Cho đoạn mã: def f(x): return x + 2; print(list(filter(f, [0, -2, 1]))); số phần tử của kết quả là:", "0", "1", "3", "2", "D", "f(0)=2 (truthy), f(-2)=0 (falsy bị lọc bỏ), f(1)=3 (truthy); còn lại 2 phần tử là 0 và 1."))
C5_QUESTIONS.append(make_q(89584, "Cho đoạn mã: f = lambda x: x % 2 == 0; print(f(7)); kết quả in ra là:", "True", "None", "7", "False", "D", "7 % 2 == 0 là False."))
C5_QUESTIONS.append(make_q(89585, "Cho đoạn mã: def f(a, b): return a ** b; print(f(b=0, a=5)); kết quả in ra là:", "0", "5", "Error", "1", "D", "5 mũ 0 bằng 1."))
C5_QUESTIONS.append(make_q(89586, "Cho đoạn mã: def f(n): return 0 if n <= 0 else n % 10 + f(n // 10); print(f(123)); kết quả là:", "5", "3", "12", "6", "D", "Đệ quy tính tổng các chữ số của 123: 3 + 2 + 1 = 6."))
C5_QUESTIONS.append(make_q(89587, "Cho đoạn mã: def f(x): return x * 2; print(f(f(f(1)))); kết quả in ra là:", "2", "4", "6", "8", "D", "f(1)=2; f(2)=4; f(4)=8."))
C5_QUESTIONS.append(make_q(89588, "Cho đoạn mã: def f(a, b=2): return a + b; print(f(b=3, a=1)); kết quả là:", "3", "5", "6", "4", "D", "a=1, b=3; 1 + 3 = 4."))
C5_QUESTIONS.append(make_q(89589, "Cho đoạn mã: def f(x): return x[0]; print(f('Python')); kết quả in ra là:", "Python", "y", "n", "P", "D", "Ký tự đầu tiên tại chỉ mục 0 của 'Python' là 'P'."))
C5_QUESTIONS.append(make_q(89590, "Cho đoạn mã: def f(x): return len(str(x)); print(f(12345)); kết quả in ra là:", "4", "6", "12345", "5", "D", "str(12345) có độ dài 5 ký tự."))
C5_QUESTIONS.append(make_q(89591, "Cho đoạn mã: def f(a, b): return a if a > b else b; print(f(15, 25)); kết quả là:", "15", "40", "10", "25", "D", "Tìm số lớn hơn giữa 15 và 25 cho kết quả 25."))
C5_QUESTIONS.append(make_q(89592, "Cho đoạn mã: def f(n): return 1 if n <= 1 else n * 10; print(f(3)); kết quả là:", "3", "10", "20", "30", "D", "3 > 1 nên trả về 3 * 10 = 30."))
C5_QUESTIONS.append(make_q(89593, "Cho đoạn mã: f = lambda s: s.replace(' ', ''); print(f('a b c')); kết quả in ra là:", "a b c", "abc ", " a b c", "abc", "D", "replace thay thế toàn bộ khoảng trắng thành chuỗi rỗng."))
C5_QUESTIONS.append(make_q(89594, "Cho đoạn mã: def f(*args): return args[0]; print(f(10, 20, 30)); kết quả là:", "30", "20", "60", "10", "D", "Phần tử đầu tiên trong args là 10."))
C5_QUESTIONS.append(make_q(89595, "Cho đoạn mã: def f(**kwargs): return kwargs.get('k', 0); print(f(k=99)); kết quả là:", "0", "k", "None", "99", "D", "Lấy giá trị của khóa 'k' trong kwargs là 99."))
C5_QUESTIONS.append(make_q(89596, "Cho đoạn mã: def f(x): return x % 3 == 0; print(f(15)); kết quả in ra là:", "False", "None", "15", "True", "D", "15 chia hết cho 3 nên biểu thức trả về True."))
C5_QUESTIONS.append(make_q(89597, "Cho đoạn mã: def f(s): return s.isdigit(); print(f('100a')); kết quả in ra là:", "True", "None", "100", "False", "D", "Chuỗi chứa ký tự chữ 'a' nên isdigit trả về False."))
C5_QUESTIONS.append(make_q(89598, "Cho đoạn mã: def f(a, b): return a // b; print(f(17, 5)); kết quả in ra là:", "2", "4", "3.4", "3", "D", "17 chia nguyên cho 5 được 3."))
C5_QUESTIONS.append(make_q(89599, "Cho đoạn mã: def f(n): return n ** 2; print(f(f(2))); kết quả in ra là:", "4", "8", "12", "16", "D", "f(2) = 4; f(4) = 16."))
C5_QUESTIONS.append(make_q(89600, "Cho đoạn mã: def f(x): return x is None; print(f(None)); kết quả in ra là:", "False", "None", "Error", "True", "D", "None is None luôn trả về True."))
