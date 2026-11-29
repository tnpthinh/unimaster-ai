# -*- coding: utf-8 -*-
"""Ngân hàng Đề 3 và Đề 4 Python NotebookLM C2-C7 chuẩn 100%"""

DE_3_QUESTIONS = [
    {
        "id": 1,
        "question_text": "Cho biểu thức: 17 // 3 * 2 + 19 % 4 ** 2; kết quả của biểu thức này bằng bao nhiêu:",
        "option_a": "13",
        "option_b": "10",
        "option_c": "15",
        "option_d": "18",
        "correct_option": "A",
        "explanation": "4 ** 2 = 16; 19 % 16 = 3; 17 // 3 = 5; 5 * 2 = 10; tổng 10 + 3 = 13."
    },
    {
        "id": 2,
        "question_text": "Cho đoạn mã: a = 15; b = 4; a %= b; a **= 3; giá trị cuối cùng của biến a là:",
        "option_a": "8",
        "option_b": "27",
        "option_c": "64",
        "option_d": "1",
        "correct_option": "B",
        "explanation": "a %= 4 thì 15 % 4 dư 3; sau đó a **= 3 thì 3 lũy thừa 3 bằng 27."
    },
    {
        "id": 3,
        "question_text": "Từ khóa nào sau đây không thể dùng để đặt tên cho biến trong Python:",
        "option_a": "loop",
        "option_b": "count",
        "option_c": "while",
        "option_d": "total",
        "correct_option": "C",
        "explanation": "while là từ khóa dành riêng cho cấu trúc lặp trong Python nên không được dùng làm định danh biến."
    },
    {
        "id": 4,
        "question_text": "Cho chuỗi phép gán: p, q = 7, 12; p, q = q - p, p + q; giá trị của p và q sau phép gán là:",
        "option_a": "7 và 12",
        "option_b": "12 và 7",
        "option_c": "5 và 12",
        "option_d": "5 và 19",
        "correct_option": "D",
        "explanation": "Vế phải được tính toán trước: q - p = 12 - 7 = 5; p + q = 7 + 12 = 19. Gán p = 5 và q = 19."
    },
    {
        "id": 5,
        "question_text": "Kiểu dữ liệu nào trong Python được dùng để biểu diễn giá trị chân lý đúng hoặc sai:",
        "option_a": "bool",
        "option_b": "int",
        "option_c": "str",
        "option_d": "float",
        "correct_option": "A",
        "explanation": "Kiểu boolean viết tắt là bool trong Python chỉ nhận một trong hai giá trị True hoặc False."
    },
    {
        "id": 6,
        "question_text": "Cho biến số thực val = 9.99; biểu thức int val + 5 cho kết quả là:",
        "option_a": "15",
        "option_b": "14",
        "option_c": "14.99",
        "option_d": "15.0",
        "correct_option": "B",
        "explanation": "Hàm int ép kiểu số thực 9.99 về phần nguyên 9; sau đó 9 + 5 = 14."
    },
    {
        "id": 7,
        "question_text": "Cho đoạn mã lặp: s = 0; lặp x trong dải từ 2 đến 9 với bước 3: s += x; giá trị của s là:",
        "option_a": "12",
        "option_b": "18",
        "option_c": "15",
        "option_d": "24",
        "correct_option": "C",
        "explanation": "Dải range từ 2 đến 9 bước 3 sinh ra các số 2, 5, 8. Tổng s = 2 + 5 + 8 = 15."
    },
    {
        "id": 8,
        "question_text": "Cho biến x = 20; nếu x > 25 gán y = 1; nếu x > 15 gán y = 2; nếu x > 10 gán y = 3; ngược lại y = 4; giá trị y là:",
        "option_a": "1",
        "option_b": "3",
        "option_c": "4",
        "option_d": "2",
        "correct_option": "D",
        "explanation": "Điều kiện x > 25 sai; điều kiện kế tiếp x > 15 đúng vì 20 > 15 nên y được gán bằng 2."
    },
    {
        "id": 9,
        "question_text": "Cho đoạn mã: m = 1; lặp khi m < 15: m *= 2; sau khi vòng lặp while kết thúc giá trị của m là:",
        "option_a": "16",
        "option_b": "15",
        "option_c": "8",
        "option_d": "32",
        "correct_option": "A",
        "explanation": "m nhận lần lượt: 1, 2, 4, 8, 16. Khi m = 16 điều kiện m < 15 sai nên vòng lặp dừng với m = 16."
    },
    {
        "id": 10,
        "question_text": "Trong vòng lặp for có kèm khối lệnh else, khối lệnh else sẽ được thực thi khi nào:",
        "option_a": "Khi vòng lặp gặp câu lệnh break và dừng đột ngột khi thực thi chương trình",
        "option_b": "Khi vòng lặp kết thúc bình thường và không bị ngắt bởi lệnh break",
        "option_c": "Khi vòng lặp có lỗi cú pháp xảy ra bên trong",
        "option_d": "Không bao giờ được thực thi",
        "correct_option": "B",
        "explanation": "Khối else của vòng lặp chỉ thực thi khi vòng lặp duyệt hết dữ liệu bình thường mà không bị break."
    },
    {
        "id": 11,
        "question_text": "Cho đoạn mã: dem = 0; lặp i từ 1 đến 8: nếu i == 4 thì dừng hẳn vòng lặp; dem += i; giá trị của dem là:",
        "option_a": "10",
        "option_b": "15",
        "option_c": "6",
        "option_d": "28",
        "correct_option": "C",
        "explanation": "Vòng lặp cộng i = 1, 2, 3 tạo tổng 6. Khi i = 4 lệnh break thoát khỏi vòng lặp ngay nên dem = 6."
    },
    {
        "id": 12,
        "question_text": "Hàm range với một tham số nguyên dương n sinh ra dãy số bắt đầu từ số nào và kết thúc trước số nào:",
        "option_a": "Bắt đầu từ số 1 và kết thúc đúng số n",
        "option_b": "Bắt đầu từ số 0 và kết thúc đúng số n",
        "option_c": "Bắt đầu từ số 1 và kết thúc trước số n",
        "option_d": "Bắt đầu từ số 0 và kết thúc trước số n",
        "correct_option": "D",
        "explanation": "range: n sinh các số từ 0 đến n - 1 tức dừng trước n."
    },
    {
        "id": 13,
        "question_text": "Cho đoạn mã: res = 1; lặp i từ 1 đến 4: lặp j từ 1 đến 3: res += 1; giá trị cuối cùng của biến res là:",
        "option_a": "7",
        "option_b": "6",
        "option_c": "12",
        "option_d": "13",
        "correct_option": "A",
        "explanation": "i chạy 1, 2, 3 gồm 3 lần; j chạy 1, 2 gồm 2 lần; tổng số lần lặp là 3 * 2 = 6. res ban đầu bằng 1 nên kết quả 1 + 6 = 7."
    },
    {
        "id": 14,
        "question_text": "Cho chuỗi s = 'laptrinh'; biểu thức cắt lát s từ chỉ mục 2 đến 6 cho ra kết quả là:",
        "option_a": "'ptrih'",
        "option_b": "'ptri'",
        "option_c": "'aptri'",
        "option_d": "'tri'",
        "correct_option": "B",
        "explanation": "Chỉ mục: 0:'l', 1:'a', 2:'p', 3:'t', 4:'r', 5:'i', 6:'n'. Cắt lát 2:6 lấy từ chỉ mục 2 đến 5 là 'ptri'."
    },
    {
        "id": 15,
        "question_text": "Cho danh sách ds = 3, 7, 2, 9; thực hiện phương thức thêm số 5 vào cuối danh sách; danh sách sau khi thêm là:",
        "option_a": "5, 3, 7, 2, 9",
        "option_b": "3, 7, 5, 2, 9",
        "option_c": "3, 7, 2, 9, 5",
        "option_d": "3, 5, 7, 2, 9",
        "correct_option": "C",
        "explanation": "Phương thức append thêm phần tử mới vào vị trí cuối cùng của danh sách."
    },
    {
        "id": 16,
        "question_text": "Cho danh sách a = 1, 2, 3; gán b = a.copy; b thêm phần tử 4; số phần tử của danh sách a là:",
        "option_a": "4",
        "option_b": "5",
        "option_c": "0",
        "option_d": "3",
        "correct_option": "D",
        "explanation": "Phương thức copy tạo ra bản sao danh sách mới ở vùng nhớ độc lập, nên thay đổi trên b không ảnh hưởng đến a."
    },
    {
        "id": 17,
        "question_text": "Để lấy số lượng phần tử hiện có trong một chuỗi, danh sách hoặc từ điển ta sử dụng hàm tích hợp sẵn nào:",
        "option_a": "len",
        "option_b": "size",
        "option_c": "count",
        "option_d": "length",
        "correct_option": "A",
        "explanation": "Hàm tích hợp sẵn len được sử dụng để trả về độ dài hay số lượng phần tử của một cấu trúc dữ liệu."
    },
    {
        "id": 18,
        "question_text": "Cho từ điển diem = 'toan': 9, 'ly': 8; thêm môn 'hoa' đạt điểm 10 bằng cú pháp gán nào hợp lệ:",
        "option_a": "diem.add 'hoa', 10",
        "option_b": "diem 'hoa' = 10",
        "option_c": "diem.insert 'hoa', 10",
        "option_d": "diem.append 'hoa': 10",
        "correct_option": "B",
        "explanation": "Trong Python, gán dict key = value dùng để thêm cặp khóa - giá trị mới vào từ điển."
    },
    {
        "id": 19,
        "question_text": "Cho tập hợp tap = 4, 1, 6, 2; thực hiện thêm phần tử 1 vào tập hợp này; số lượng phần tử của tap trở thành:",
        "option_a": "5",
        "option_b": "3",
        "option_c": "4",
        "option_d": "1",
        "correct_option": "C",
        "explanation": "Tập hợp Set không cho phép phần tử trùng lặp; phần tử 1 đã tồn tại nên thao tác thêm không làm thay đổi số lượng phần tử."
    },
    {
        "id": 20,
        "question_text": "Cho chuỗi text = 'chao-mung-ban'; thực hiện phương thức tách chuỗi theo ký tự gạch nối; kết quả nhận được là:",
        "option_a": "Một chuỗi đơn không có gạch nối",
        "option_b": "Bộ dữ liệu Tuple gồm 3 phần tử",
        "option_c": "Tập hợp chứa các từ",
        "option_d": "Danh sách gồm 3 chuỗi ký tự",
        "correct_option": "D",
        "explanation": "Phương thức split với dấu gạch nối phân rã chuỗi thành một danh sách các chuỗi con: 'chao', 'mung', 'ban'."
    },
    {
        "id": 21,
        "question_text": "Cho bộ dữ liệu tup = 10, 20, 30; nếu thực hiện lệnh gán tup chỉ mục 0 bằng 99 thì hiện tượng gì xảy ra:",
        "option_a": "Phát sinh lỗi TypeError vì bộ dữ liệu Tuple không thể sửa đổi",
        "option_b": "Phần tử đầu tiên đổi thành 99 thành công khi thực thi chương trình",
        "option_c": "Bộ dữ liệu tự chuyển thành danh sách",
        "option_d": "Tạo ra một bộ dữ liệu mới",
        "correct_option": "A",
        "explanation": "Tuple là kiểu dữ liệu bất biến immutable nên không hỗ trợ gán giá trị theo chỉ mục và ném ngoại lệ TypeError."
    },
    {
        "id": 22,
        "question_text": "Phương thức nào của từ điển trả về toàn bộ danh sách các giá trị mà không bao gồm khóa:",
        "option_a": "keys",
        "option_b": "values",
        "option_c": "items",
        "option_d": "elements",
        "correct_option": "B",
        "explanation": "Phương thức values của Dictionary trả về đối tượng chứa tất cả các giá trị của từ điển."
    },
    {
        "id": 23,
        "question_text": "Cho hàm: def tinh a, b = 2: return a ** b; giá trị khi gọi hàm tinh 4 là:",
        "option_a": "8 trên hệ thống",
        "option_b": "2",
        "option_c": "16",
        "option_d": "4",
        "correct_option": "C",
        "explanation": "a nhận giá trị 4; b lấy giá trị mặc định là 2; kết quả 4 ** 2 = 16."
    },
    {
        "id": 24,
        "question_text": "Khi một hàm trả về nhiều giá trị được ngăn cách bởi dấu phẩy, Python ngầm định đóng gói các giá trị đó thành kiểu gì:",
        "option_a": "List",
        "option_b": "Set",
        "option_c": "Dictionary",
        "option_d": "Tuple",
        "correct_option": "D",
        "explanation": "Lệnh return a, b ngầm định đóng gói hai giá trị a và b vào trong một Tuple."
    },
    {
        "id": 25,
        "question_text": "Cho hàm: def tong *args: return sum args; khi gọi tong 1, 2, 3, 4 kết quả trả về là:",
        "option_a": "10",
        "option_b": "4",
        "option_c": "24",
        "option_d": "1",
        "correct_option": "A",
        "explanation": "*args gom các đối số thành một tuple 1, 2, 3, 4; hàm sum tính tổng các phần tử cho kết quả 10."
    },
    {
        "id": 26,
        "question_text": "Cho hàm ẩn danh f = lambda x, y: x * 2 + y; kết quả khi gọi f với hai đối số 3 và 5 là:",
        "option_a": "13",
        "option_b": "11",
        "option_c": "16",
        "option_d": "15",
        "correct_option": "B",
        "explanation": "f tính 3 * 2 + 5 = 6 + 5 = 11."
    },
    {
        "id": 27,
        "question_text": "Cho hàm đệ quy tính lũy thừa: def luy_thua a, n: nếu n == 0 trả về 1; ngược lại trả về a * luy_thua a, n - 1; kết quả với a = 2, n = 3 là:",
        "option_a": "6",
        "option_b": "4",
        "option_c": "8",
        "option_d": "16",
        "correct_option": "C",
        "explanation": "2 ** 3 = 2 * 2 * 2 = 8 thông qua các bước đệ quy."
    },
    {
        "id": 28,
        "question_text": "Từ khóa nào được dùng trong hàm để thông báo rằng biến đang thao tác là biến ở phạm vi toàn cục:",
        "option_a": "local",
        "option_b": "public",
        "option_c": "static",
        "option_d": "global",
        "correct_option": "D",
        "explanation": "Từ khóa global khai báo biến toàn cục bên trong thân hàm, cho phép thay đổi giá trị biến ở phạm vi bên ngoài."
    },
    {
        "id": 29,
        "question_text": "Nếu bên trong hàm gán giá trị cho một biến trùng tên biến toàn cục mà không dùng từ khóa global thì biến đó có tính chất gì:",
        "option_a": "Trở thành biến cục bộ độc lập và không ảnh hưởng biến toàn cục",
        "option_b": "Ghi đè giá trị của biến toàn cục khi thực thi chương trình chính xác",
        "option_c": "Gây lỗi biên dịch ngay lập tức",
        "option_d": "Biến thành hằng số",
        "correct_option": "A",
        "explanation": "Mặc định gán biến trong hàm sẽ tạo ra biến cục bộ local cùng tên, che khuất biến toàn cục bên ngoài."
    },
    {
        "id": 30,
        "question_text": "Phương thức nào của tệp tin đọc một số lượng ký tự tối đa chỉ định từ vị trí hiện tại:",
        "option_a": "readline",
        "option_b": "read n",
        "option_c": "readlines",
        "option_d": "seek n",
        "correct_option": "B",
        "explanation": "Phương thức read với tham số n đọc tối đa n ký tự hoặc byte tính từ vị trí con trỏ tệp."
    },
    {
        "id": 31,
        "question_text": "Để di chuyển con trỏ tệp tin về vị trí đầu tiên của tệp ta sử dụng phương thức nào:",
        "option_a": "tell 0",
        "option_b": "reset",
        "option_c": "seek 0",
        "option_d": "rewind",
        "correct_option": "C",
        "explanation": "Phương thức seek: 0 đặt lại vị trí con trỏ đọc/ghi về byte đầu tiên của tệp tin."
    },
    {
        "id": 32,
        "question_text": "Phương thức nào trả về vị trí hiện tại của con trỏ tệp tin tính theo số byte từ đầu tệp:",
        "option_a": "seek",
        "option_b": "index",
        "option_c": "pos",
        "option_d": "tell",
        "correct_option": "D",
        "explanation": "Phương thức tell trả về chỉ số byte hiện tại mà con trỏ tệp đang đứng."
    },
    {
        "id": 33,
        "question_text": "Khi mở tệp tin ở chế độ nhị phân để xử lý hình ảnh hoặc âm thanh, ký tự nào được bổ sung vào chuỗi chế độ mode:",
        "option_a": "Ký tự 'b'",
        "option_b": "Ký tự 't'",
        "option_c": "Ký tự 'x'",
        "option_d": "Ký tự 'd'",
        "correct_option": "A",
        "explanation": "Ký tự 'b' đại diện cho binary được gắn thêm vào chế độ như 'rb' hoặc 'wb' để xử lý dữ liệu nhị phân."
    },
    {
        "id": 34,
        "question_text": "Trong một lớp Python, biến được định nghĩa trực tiếp trong thân lớp bên ngoài mọi phương thức được gọi là gì:",
        "option_a": "Thuộc tính thực thể instance attribute",
        "option_b": "Thuộc tính lớp class attribute",
        "option_c": "Biến cục bộ của phương thức",
        "option_d": "Tham số ngầm định",
        "correct_option": "B",
        "explanation": "Biến khai báo trong thân lớp bên ngoài hàm là thuộc tính lớp, được dùng chung cho tất cả đối tượng."
    },
    {
        "id": 35,
        "question_text": "Phương thức chuyển đổi một đối tượng thành dạng chuỗi ký tự dễ đọc khi gọi hàm str hoặc in ra màn hình là:",
        "option_a": "__repr__",
        "option_b": "__format__",
        "option_c": "__str__",
        "option_d": "__print__",
        "correct_option": "C",
        "explanation": "Phương thức đặc biệt __str__ được gọi khi truyền đối tượng vào hàm str hoặc hàm print."
    },
    {
        "id": 36,
        "question_text": "Để kiểm tra xem một lớp A có phải là lớp con kế thừa từ lớp B hay không ta sử dụng hàm nào:",
        "option_a": "isinstance A, B",
        "option_b": "hasattr A, B",
        "option_c": "type A == B",
        "option_d": "issubclass A, B",
        "correct_option": "D",
        "explanation": "Hàm issubclass kiểm tra quan hệ kế thừa giữa hai lớp."
    },
    {
        "id": 37,
        "question_text": "Cơ chế biến đổi tên định danh name mangling áp dụng cho các thuộc tính bắt đầu bằng hai dấu gạch dưới nhằm mục đích gì:",
        "option_a": "Tránh xung đột tên thuộc tính khi các lớp con kế thừa lớp cha",
        "option_b": "Tăng tốc độ truy cập biến chính xác chính xác chính xác chính xác",
        "option_c": "Tự động mã hóa giá trị biến",
        "option_d": "Biến thuộc tính thành phương thức khi thực thi chương trình",
        "correct_option": "A",
        "explanation": "Python thêm tiền tố _TenLop vào trước __thuoc_tinh để tránh ghi đè ngẫu nhiên khi kế thừa."
    },
    {
        "id": 38,
        "question_text": "Cho lớp DongVat có phương thức keu; lớp Cho kế thừa DongVat và định nghĩa lại keu phát ra tiếng 'Gau gau'; đây là kỹ thuật gì:",
        "option_a": "Nạp chồng phương thức method overloading",
        "option_b": "Ghi đè phương thức method overriding",
        "option_c": "Đóng gói dữ liệu encapsulation",
        "option_d": "Trừu tượng hóa abstraction",
        "correct_option": "B",
        "explanation": "Lớp con viết lại phần thân của phương thức cùng tên từ lớp cha được gọi là ghi đè phương thức method overriding."
    },
    {
        "id": 39,
        "question_text": "Trong kế thừa bội multiple inheritance, Python xác định thứ tự ưu tiên gọi phương thức của các lớp theo thứ tự nào:",
        "option_a": "Thứ tự bảng chữ cái tên lớp",
        "option_b": "Thứ tự kích thước bộ nhớ lớp",
        "option_c": "Thứ tự phân giải phương thức MRO",
        "option_d": "Ngẫu nhiên khi chạy chương trình",
        "correct_option": "C",
        "explanation": "MRO Method Resolution Order là thứ tự quy định cách tìm kiếm phương thức khi có kế thừa bội."
    },
    {
        "id": 40,
        "question_text": "Điều gì sẽ xảy ra nếu ta cố gắng tạo một đối tượng trực tiếp từ một lớp trừu tượng có chứa phương thức trừu tượng chưa được triển khai:",
        "option_a": "Đối tượng vẫn được tạo nhưng các phương thức trả về None trên hệ thống",
        "option_b": "Phương thức trừu tượng tự sinh mã mặc định",
        "option_c": "Chương trình chạy bình thường",
        "option_d": "Chương trình sẽ báo lỗi TypeError và không cho phép tạo thực thể",
        "correct_option": "D",
        "explanation": "Lớp trừu tượng có abstractmethod chưa được triển khai không thể khởi tạo thực thể trực tiếp và quăng lỗi TypeError."
    }
]

DE_4_QUESTIONS = [
    {
        "id": 1,
        "question_text": "Cho đoạn mã: x = 2; y = 3; z = x ** y ** 2; giá trị của z là bao nhiêu:",
        "option_a": "512",
        "option_b": "64",
        "option_c": "128",
        "option_d": "256",
        "correct_option": "A",
        "explanation": "Toán tử lũy thừa ** kết hợp từ phải qua trái: 3 ** 2 = 9; sau đó 2 ** 9 = 512."
    },
    {
        "id": 2,
        "question_text": "Cho biểu thức logic: a = 8; b = 15; c = 20; giá trị của biểu thức a < b and not c > b or b == 15 là:",
        "option_a": "False",
        "option_b": "True",
        "option_c": "None",
        "option_d": "Error",
        "correct_option": "B",
        "explanation": "Vế phải b == 15 là True; phép toán kết thúc bằng or True luôn cho kết quả True."
    },
    {
        "id": 3,
        "question_text": "Hàm nào sau đây được dùng để xác định kiểu dữ liệu của một đối tượng trong Python:",
        "option_a": "typeof",
        "option_b": "gettype",
        "option_c": "type",
        "option_d": "datatype",
        "correct_option": "C",
        "explanation": "Hàm type trả về kiểu dữ liệu đối tượng trong Python."
    },
    {
        "id": 4,
        "question_text": "Cho đoạn mã: a = 10; b = a; a += 5; giá trị của a và b lần lượt là:",
        "option_a": "15 và 15",
        "option_b": "10 và 15",
        "option_c": "10 và 10",
        "option_d": "15 và 10",
        "correct_option": "D",
        "explanation": "Số nguyên là kiểu dữ liệu bất biến; thay đổi a thành 15 tạo số mới nên b vẫn giữ nguyên giá trị 10."
    },
    {
        "id": 5,
        "question_text": "Kết quả của phép chia số học 15 / 3 trong Python có kiểu dữ liệu là gì:",
        "option_a": "float",
        "option_b": "int",
        "option_c": "double",
        "option_d": "str",
        "correct_option": "A",
        "explanation": "Trong Python 3, toán tử chia / luôn luôn trả về một số thực kiểu float ví dụ 15 / 3 = 5.0."
    },
    {
        "id": 6,
        "question_text": "Biểu thức chuỗi số học '5' * 3 trong Python trả về kết quả là:",
        "option_a": "15",
        "option_b": "'555'",
        "option_c": "'15'",
        "option_d": "Error",
        "correct_option": "B",
        "explanation": "Toán tử nhân giữa chuỗi và số nguyên thực hiện lặp lại chuỗi số lần tương ứng tạo thành '555'."
    },
    {
        "id": 7,
        "question_text": "Cho đoạn mã: tong = 0; lặp i từ 1 đến 6: nếu i % 2 != 0 thì tiếp tục lần lặp kế tiếp; tong += i; giá trị tong là:",
        "option_a": "9",
        "option_b": "12",
        "option_c": "6",
        "option_d": "15",
        "correct_option": "C",
        "explanation": "i chạy 1, 2, 3, 4, 5. Các số lẻ bị lệnh continue bỏ qua; chỉ các số chẵn 2, 4 được cộng: 2 + 4 = 6."
    },
    {
        "id": 8,
        "question_text": "Cho đoạn mã: val = 100; lặp khi val > 10: val //= 2; sau khi dừng vòng lặp thì val nhận giá trị là:",
        "option_a": "12",
        "option_b": "5",
        "option_c": "10",
        "option_d": "6",
        "correct_option": "D",
        "explanation": "100 // 2 = 50; 50 // 2 = 25; 25 // 2 = 12; 12 // 2 = 6. Khi val = 6 thì điều kiện val > 10 sai nên dừng."
    },
    {
        "id": 9,
        "question_text": "Cú pháp vòng lặp for trong Python duyệt qua các phần tử của một đối tượng được gọi là gì:",
        "option_a": "Đối tượng có thể lặp iterable",
        "option_b": "Biến số nguyên tĩnh trên hệ thống",
        "option_c": "Hàm toán học",
        "option_d": "Mô đun nhị phân",
        "correct_option": "A",
        "explanation": "Vòng lặp for trong Python duyệt qua các phần tử của bất kỳ đối tượng có thể lặp iterable nào như list, tuple, chuỗi."
    },
    {
        "id": 10,
        "question_text": "Cho đoạn mã: flag = False; lặp i từ 1 đến 4: nếu i == 2: flag = True; break; giá trị của flag là:",
        "option_a": "False",
        "option_b": "True",
        "option_c": "None",
        "option_d": "2",
        "correct_option": "B",
        "explanation": "Khi i = 2, nhánh if thỏa mãn gán flag = True và thoát ngay khỏi vòng lặp."
    },
    {
        "id": 11,
        "question_text": "Cho hàm range 10, 2, -2; dãy số được tạo ra gồm những số nào:",
        "option_a": "10, 8, 6, 4, 2",
        "option_b": "8, 6, 4, 2",
        "option_c": "10, 8, 6, 4",
        "option_d": "10, 7, 4",
        "correct_option": "C",
        "explanation": "Dãy số lùi từ 10 với bước -2 và dừng trước cận 2 nên gồm các số 10, 8, 6, 4."
    },
    {
        "id": 12,
        "question_text": "Cho đoạn mã: s = 0; lặp a từ 1 đến 3: lặp b từ 1 đến 3: nếu a != b: s += 1; giá trị của s là:",
        "option_a": "4",
        "option_b": "6",
        "option_c": "8",
        "option_d": "2",
        "correct_option": "D",
        "explanation": "a chạy 1, 2; b chạy 1, 2. Các cặp: 1,1; 1,2; 2,1; 2,2. Các cặp có a != b là 1,2 và 2,1 tổng cộng 2 cặp nên s = 2."
    },
    {
        "id": 13,
        "question_text": "Trong cấu trúc điều khiển rẽ nhánh if của Python, khối elif có thể xuất hiện bao nhiêu lần:",
        "option_a": "Không giới hạn số lần",
        "option_b": "Tối đa một lần",
        "option_c": "Bắt buộc hai lần trên hệ thống",
        "option_d": "Tối đa ba lần",
        "correct_option": "A",
        "explanation": "Một câu lệnh if có thể có tùy ý nhiều khối elif để kiểm tra các điều kiện bổ sung liên tiếp."
    },
    {
        "id": 14,
        "question_text": "Cho chuỗi st = 'PythonProgramming'; biểu thức st lấy chỉ mục -1 trả về ký tự nào:",
        "option_a": "'P'",
        "option_b": "'g'",
        "option_c": "'n'",
        "option_d": "'m'",
        "correct_option": "B",
        "explanation": "Chỉ mục âm -1 trong Python luôn chỉ đến ký tự cuối cùng của chuỗi, tức ký tự 'g'."
    },
    {
        "id": 15,
        "question_text": "Cho danh sách arr = 1, 2, 3, 2, 1; phương thức đếm số lần xuất hiện của số 2 trong arr trả về:",
        "option_a": "1",
        "option_b": "3",
        "option_c": "2",
        "option_d": "0",
        "correct_option": "C",
        "explanation": "Phương thức count đếm số lần phần tử 2 xuất hiện trong danh sách arr, kết quả là 2 lần."
    },
    {
        "id": 16,
        "question_text": "Phương thức nào của danh sách xóa và trả về phần tử tại vị trí chỉ định hoặc phần tử cuối cùng nếu không chỉ định:",
        "option_a": "remove",
        "option_b": "clear",
        "option_c": "delete",
        "option_d": "pop",
        "correct_option": "D",
        "explanation": "Phương thức pop loại bỏ phần tử ở vị trí chỉ định và trả về chính phần tử đó."
    },
    {
        "id": 17,
        "question_text": "Cho hai tập hợp X = 1, 2 và Y = 2, 3; kết quả của phép hợp hai tập hợp X và Y chứa các phần tử:",
        "option_a": "1, 2, 3",
        "option_b": "2",
        "option_c": "1, 3",
        "option_d": "1, 2, 2, 3",
        "correct_option": "A",
        "explanation": "Phép hợp union lấy tất cả các phần tử duy nhất xuất hiện ở ít nhất một trong hai tập hợp là 1, 2, 3."
    },
    {
        "id": 18,
        "question_text": "Cho từ điển d = 'a': 1, 'b': 2; biểu thức 'a' in d kiểm tra điều gì trong từ điển:",
        "option_a": "Kiểm tra xem 'a' có phải là giá trị trong từ điển hay không trên hệ thống",
        "option_b": "Kiểm tra xem 'a' có phải là một khóa tồn tại trong từ điển hay không",
        "option_c": "Kiểm tra xem từ điển có rỗng không",
        "option_d": "Đếm số phần tử 'a'",
        "correct_option": "B",
        "explanation": "Toán tử in khi áp dụng trực tiếp lên từ điển sẽ kiểm tra sự hiện diện của khóa keys trong từ điển đó."
    },
    {
        "id": 19,
        "question_text": "Cho chuỗi word = '  xin chao  '; phương thức loại bỏ các khoảng trắng thừa ở hai đầu chuỗi là:",
        "option_a": "split",
        "option_b": "replace",
        "option_c": "strip",
        "option_d": "clean",
        "correct_option": "C",
        "explanation": "Phương thức strip loại bỏ toàn bộ khoảng trắng ở cả hai đầu của chuỗi ký tự."
    },
    {
        "id": 20,
        "question_text": "Cho danh sách số: my_list = 8, 3, 5; thực hiện phương thức my_list.sort; danh sách my_list trở thành:",
        "option_a": "8, 5, 3",
        "option_b": "5, 3, 8",
        "option_c": "3, 8, 5",
        "option_d": "3, 5, 8",
        "correct_option": "D",
        "explanation": "Phương thức sort sắp xếp các phần tử của danh sách theo thứ tự tăng dần tại chỗ: 3, 5, 8."
    },
    {
        "id": 21,
        "question_text": "Phép gán giải nén tuple: x, y, z = 100, 200, 300; giá trị của biến y là:",
        "option_a": "200",
        "option_b": "100",
        "option_c": "300",
        "option_d": "Error",
        "correct_option": "A",
        "explanation": "Cơ chế giải nén tuple unpacking gán theo đúng thứ tự tương ứng: x nhận 100, y nhận 200, z nhận 300."
    },
    {
        "id": 22,
        "question_text": "Phương thức nào của từ điển xóa sạch toàn bộ các cặp khóa giá trị bên trong từ điển:",
        "option_a": "empty",
        "option_b": "clear",
        "option_c": "reset",
        "option_d": "remove_all",
        "correct_option": "B",
        "explanation": "Phương thức clear làm rỗng từ điển và xóa bỏ tất cả các phần tử hiện có."
    },
    {
        "id": 23,
        "question_text": "Cho hàm: def tinh_tong a, b: return a + b; nếu gọi tinh_tong b = 20, a = 15 thì kết quả là:",
        "option_a": "20",
        "option_b": "15",
        "option_c": "35",
        "option_d": "Lỗi",
        "correct_option": "C",
        "explanation": "Truyền đối số theo tên tham số keyword arguments cho phép đảo thứ tự: a nhận 15, b nhận 20; tổng là 35."
    },
    {
        "id": 24,
        "question_text": "Cho hàm: def dem_so **kwargs: return len kwargs; khi gọi dem_so x = 1, y = 2, z = 3 thì hàm trả về:",
        "option_a": "1",
        "option_b": "2",
        "option_c": "6",
        "option_d": "3",
        "correct_option": "D",
        "explanation": "**kwargs gom 3 tham số từ khóa vào một từ điển gồm 3 cặp khóa giá trị, độ dài len là 3."
    },
    {
        "id": 25,
        "question_text": "Hàm ẩn danh lambda trong Python có đặc điểm nào sau đây:",
        "option_a": "Chỉ chứa một biểu thức duy nhất và tự động trả về giá trị biểu thức đó",
        "option_b": "Chứa được nhiều khối lệnh phức tạp và vòng lặp khi thực thi chương trình",
        "option_c": "Bắt buộc phải có câu lệnh return tường minh",
        "option_d": "Không thể nhận tham số đầu vào",
        "correct_option": "A",
        "explanation": "Hàm lambda là hàm vô danh rút gọn, chỉ chứa một biểu thức logic/toán học và tự trả về giá trị tính được."
    },
    {
        "id": 26,
        "question_text": "Cho hàm đệ quy: def fibo n: nếu n <= 1 trả về n; ngược lại trả về fibo n - 1 + fibo n - 2; giá trị của fibo 4 là:",
        "option_a": "2",
        "option_b": "3",
        "option_c": "5",
        "option_d": "4",
        "correct_option": "B",
        "explanation": "fibo: 0 = 0, fibo: 1 = 1, fibo: 2 = 1, fibo: 3 = 2, fibo: 4 = 3."
    },
    {
        "id": 27,
        "question_text": "Một hàm không có câu lệnh return hoặc chỉ viết return không kèm giá trị sẽ trả về đối tượng nào:",
        "option_a": "False",
        "option_b": "0",
        "option_c": "None",
        "option_d": "Chuỗi rỗng",
        "correct_option": "C",
        "explanation": "Trong Python, đối tượng None biểu thị sự vắng mặt của một giá trị trả về."
    },
    {
        "id": 28,
        "question_text": "Trong Python, các hàm có thể được gán cho biến hoặc truyền vào như một đối số cho hàm khác vì hàm là:",
        "option_a": "Một biến kiểu nguyên thủy trên hệ thống",
        "option_b": "Lớp con của mô đun toán",
        "option_c": "Một con trỏ tệp tin",
        "option_d": "Đối tượng hạng nhất first class citizen",
        "correct_option": "D",
        "explanation": "Hàm trong Python là đối tượng hạng nhất first-class object, có thể gán, truyền làm tham số hoặc trả về từ hàm khác."
    },
    {
        "id": 29,
        "question_text": "Cho hàm f có tham số ngầm định: def f lst = None: nếu lst is None: lst = tạo list mới; lst thêm 1; return lst; khi gọi f hai lần:",
        "option_a": "Mỗi lần gọi đều trả về danh sách chỉ chứa một phần tử 1",
        "option_b": "Lần thứ hai trả về danh sách chứa hai phần tử 1 trên hệ thống",
        "option_c": "Lần thứ hai bị báo lỗi bộ nhớ",
        "option_d": "Danh sách luôn rỗng",
        "correct_option": "A",
        "explanation": "Sử dụng None làm giá trị mặc định cho tham số khả biến giúp tránh lỗi tích lũy dữ liệu qua nhiều lần gọi hàm."
    },
    {
        "id": 30,
        "question_text": "Phát biểu nào sau đây đúng về chế độ mở tệp 'r+' trong Python:",
        "option_a": "Tự động tạo tệp mới nếu tệp chưa có chính xác chính xác chính xác chính xác",
        "option_b": "Mở tệp để vừa đọc vừa ghi nhưng tệp bắt buộc phải tồn tại từ trước",
        "option_c": "Chỉ cho phép đọc mà không được phép ghi khi thực thi chương trình",
        "option_d": "Xóa sạch toàn bộ nội dung cũ của tệp",
        "correct_option": "B",
        "explanation": "Chế độ 'r+' cho phép cả đọc và ghi, nếu tệp không tồn tại sẽ phát sinh lỗi FileNotFoundError."
    },
    {
        "id": 31,
        "question_text": "Phương thức nào sau đây của đối tượng tệp dùng để ghi một danh sách các chuỗi vào tệp cùng lúc:",
        "option_a": "write_all",
        "option_b": "writelist",
        "option_c": "writelines",
        "option_d": "write_array",
        "correct_option": "C",
        "explanation": "Phương thức writelines nhận một danh sách chuỗi và ghi nối tiếp vào tệp văn bản."
    },
    {
        "id": 32,
        "question_text": "Sau khi hoàn thành thao tác đọc hoặc ghi tệp tin, hành động nào sau đây là bắt buộc nếu không dùng khối lệnh with:",
        "option_a": "Khởi động lại toàn bộ máy tính khi thực thi chương trình",
        "option_b": "Xóa tệp tin khỏi ổ đĩa cứng",
        "option_c": "Đổi tên tệp tin",
        "option_d": "Gọi phương thức close để giải phóng tài nguyên hệ thống",
        "correct_option": "D",
        "explanation": "Phải gọi f.close để đảm bảo toàn bộ dữ liệu trong bộ đệm được đẩy vào đĩa và giải phóng bộ nhớ hệ thống."
    },
    {
        "id": 33,
        "question_text": "Thuộc tính nào của đối tượng tệp trong Python trả về giá trị True nếu tệp đó đã được đóng an toàn:",
        "option_a": "closed",
        "option_b": "is_closed",
        "option_c": "status",
        "option_d": "state",
        "correct_option": "A",
        "explanation": "Thuộc tính closed trả về True nếu tệp đã được đóng và False nếu tệp vẫn đang mở."
    },
    {
        "id": 34,
        "question_text": "Trong phương thức khởi tạo __init__, câu lệnh self.ten = ten có ý nghĩa là gì:",
        "option_a": "Gán biến toàn cục ten cho lớp chính xác chính xác chính xác chính xác chính xác",
        "option_b": "Gán giá trị của tham số ten cho thuộc tính thực thể ten của đối tượng hiện tại",
        "option_c": "Xóa thuộc tính ten của đối tượng khi thực thi chương trình",
        "option_d": "Đổi tên của phương thức khởi tạo",
        "correct_option": "B",
        "explanation": "self.ten tạo và thiết lập thuộc tính thực thể gắn riêng với đối tượng đang được khởi tạo."
    },
    {
        "id": 35,
        "question_text": "Phương thức nào trong một lớp được sử dụng để định nghĩa thao tác xóa và giải phóng tài nguyên khi đối tượng bị hủy:",
        "option_a": "__destructor__",
        "option_b": "__free__",
        "option_c": "__del__",
        "option_d": "__close__",
        "correct_option": "C",
        "explanation": "Phương thức __del__ là hàm hủy destructor được gọi tự động khi đối tượng bị thu gom bộ nhớ rác."
    },
    {
        "id": 36,
        "question_text": "Để truy cập một thuộc tính riêng tư private __ma_so của đối tượng obj thuộc lớp HocSinh qua cơ chế name mangling:",
        "option_a": "obj.__ma_so",
        "option_b": "obj.HocSinh_ma_so trên hệ thống",
        "option_c": "obj.ma_so",
        "option_d": "obj._HocSinh__ma_so",
        "correct_option": "D",
        "explanation": "Quy tắc name mangling trong Python tự động đổi tên thuộc tính __x thành _TenLop__x."
    },
    {
        "id": 37,
        "question_text": "Cho lớp Xe; lớp XeMay và Oto cùng kế thừa từ Xe; nếu cả hai cùng có phương thức chay với hành vi khác nhau thì đó là:",
        "option_a": "Tính đa hình polymorphism",
        "option_b": "Tính đóng gói encapsulation",
        "option_c": "Tính trừu tượng abstraction",
        "option_d": "Tính tái sử dụng mã nguồn",
        "correct_option": "A",
        "explanation": "Cùng một tên phương thức nhưng có cách thức thực thi khác nhau tùy theo đối tượng cụ thể thể hiện tính đa hình."
    },
    {
        "id": 38,
        "question_text": "Trong Python, thuộc tính đặc biệt __bases__ của một lớp trả về thông tin gì:",
        "option_a": "Danh sách các phương thức của lớp khi thực thi chương trình",
        "option_b": "Bộ dữ liệu Tuple chứa các lớp cha trực tiếp của lớp đó",
        "option_c": "Tên của mô đun chứa lớp",
        "option_d": "Số lượng đối tượng đã tạo từ lớp",
        "correct_option": "B",
        "explanation": "__bases__ là thuộc tính đặc biệt trả về tuple chứa các lớp cha trực tiếp của một lớp."
    },
    {
        "id": 39,
        "question_text": "Decorator @classmethod được áp dụng cho phương thức lớp thì tham số đầu tiên của phương thức đó thường quy ước đặt tên là gì:",
        "option_a": "self",
        "option_b": "base",
        "option_c": "cls",
        "option_d": "type",
        "correct_option": "C",
        "explanation": "Phương thức lớp class method nhận tham số đầu tiên đại diện cho chính lớp đó, quy ước đặt tên là cls."
    },
    {
        "id": 40,
        "question_text": "Nguyên lý đóng gói encapsulation trong lập trình hướng đối tượng giúp đem lại lợi ích quan trọng nào sau đây:",
        "option_a": "Tăng dung lượng tệp tin mã nguồn chính xác chính xác chính xác chính xác chính xác chính xác",
        "option_b": "Cho phép truy cập tự do từ mọi nơi mà không cần kiểm tra khi thực thi chương trình",
        "option_c": "Loại bỏ hoàn toàn các phương thức của lớp",
        "option_d": "Che giấu chi tiết cài đặt nội bộ và bảo vệ trạng thái của đối tượng khỏi can thiệp trực tiếp",
        "correct_option": "D",
        "explanation": "Tính đóng gói bảo vệ dữ liệu nội bộ bằng cách ngăn chặn sự truy cập trái phép trực tiếp và cung cấp các phương thức giao tiếp có kiểm soát."
    }
]
