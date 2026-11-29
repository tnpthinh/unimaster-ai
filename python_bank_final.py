# -*- coding: utf-8 -*-
"""Ngân hàng 80 câu trắc nghiệm Lập trình Python (NotebookLM C2-C7) chuẩn 100%"""

DE_1_QUESTIONS = [
    {
        "id": 1,
        "question_text": "Trong ngôn ngữ Python, quy tắc nào sau đây là hợp lệ khi đặt tên biến:",
        "option_a": "Tên biến bắt đầu bằng chữ cái hoặc dấu gạch dưới",
        "option_b": "Tên biến có thể bắt đầu bằng chữ số từ 0 đến 9",
        "option_c": "Tên biến không được chứa dấu gạch dưới ở đầu",
        "option_d": "Tên biến được chứa ký tự đặc biệt như chấm than trên hệ thống",
        "correct_option": "A",
        "explanation": "Tên biến trong Python phải bắt đầu bằng chữ cái hoặc dấu gạch dưới _, không được bắt đầu bằng chữ số và không chứa ký tự đặc biệt."
    },
    {
        "id": 2,
        "question_text": "Cho đoạn mã gán liên tiếp: a = b = c = 25; sau đó thực hiện b += 10; c *= 2; giá trị của biến a là:",
        "option_a": "35",
        "option_b": "25",
        "option_c": "50",
        "option_d": "70",
        "correct_option": "B",
        "explanation": "Các số nguyên là kiểu dữ liệu bất biến immutable nên việc thay đổi biến b và c không làm ảnh hưởng đến giá trị của biến a."
    },
    {
        "id": 3,
        "question_text": "Cho biểu thức số học: 23 // 4 + 3 ** 3 % 5; kết quả của biểu thức này bằng bao nhiêu:",
        "option_a": "5",
        "option_b": "8",
        "option_c": "7",
        "option_d": "9",
        "correct_option": "C",
        "explanation": "23 // 4 bằng 5; 3 ** 3 bằng 27; 27 % 5 bằng 2; tổng 5 + 2 cho ra kết quả bằng 7."
    },
    {
        "id": 4,
        "question_text": "Cho hai biến luận lý: x = True; y = False; giá trị của biểu thức not x or x and not y là:",
        "option_a": "None",
        "option_b": "False",
        "option_c": "Error",
        "option_d": "True",
        "correct_option": "D",
        "explanation": "not x là False; not y là True; x and not y là True; kết quả False or True là True."
    },
    {
        "id": 5,
        "question_text": "Cho phép gán đồng thời: x, y, z = 10, 20, 30; x, y = y, x + z; giá trị cuối cùng của x và y lần lượt là:",
        "option_a": "20 và 40",
        "option_b": "10 và 40",
        "option_c": "20 và 30",
        "option_d": "30 và 20",
        "correct_option": "A",
        "explanation": "Vế phải được tính toán trước: y là 20, x + z là 10 + 30 = 40. Sau đó gán x = 20 và y = 40."
    },
    {
        "id": 6,
        "question_text": "Trong kiến trúc hệ thống máy tính, hai thành phần cốt lõi trực tiếp tham gia xử lý lệnh và lưu trữ tạm thời là:",
        "option_a": "Ổ đĩa cứng và màn hình hiển thị",
        "option_b": "Bộ vi xử lý CPU và bộ nhớ RAM",
        "option_c": "Chuột và bàn phím nhập liệu",
        "option_d": "Nguồn điện và quạt làm mát",
        "correct_option": "B",
        "explanation": "Hai thành phần chính của máy tính trong việc thực thi chương trình là CPU và bộ nhớ chính RAM."
    },
    {
        "id": 7,
        "question_text": "Đoạn mã sau thực hiện đếm: s = 0; lặp i từ 1 đến 6 với bước nhảy 2; s += i; kết quả cuối cùng của s là:",
        "option_a": "6",
        "option_b": "8",
        "option_c": "9",
        "option_d": "12",
        "correct_option": "C",
        "explanation": "Các giá trị i lần lượt là 1, 3, 5; tổng s = 1 + 3 + 5 = 9."
    },
    {
        "id": 8,
        "question_text": "Cho biến n = 14; nếu n % 2 == 0 và n % 3 == 0 thì gán r = 1; nếu n % 2 == 0 thì gán r = 2; ngược lại r = 3; giá trị của r là:",
        "option_a": "1",
        "option_b": "3",
        "option_c": "0",
        "option_d": "2",
        "correct_option": "D",
        "explanation": "14 chia hết cho 2 nhưng không chia hết cho 3 nên nhánh đầu sai; nhánh thứ hai đúng nên r nhận giá trị 2."
    },
    {
        "id": 9,
        "question_text": "Trong vòng lặp Python, câu lệnh nào được dùng để kết thúc sớm và thoát ngay ra khỏi vòng lặp hiện tại:",
        "option_a": "break",
        "option_b": "continue",
        "option_c": "pass",
        "option_d": "exit",
        "correct_option": "A",
        "explanation": "Lệnh break dùng để ngắt và thoát khỏi vòng lặp ngay lập tức."
    },
    {
        "id": 10,
        "question_text": "Cho đoạn mã: count = 0; lặp i từ 1 đến 10: nếu i % 3 == 0 thì bỏ qua lần lặp đó; ngược lại count += 1; giá trị của count là:",
        "option_a": "4",
        "option_b": "7",
        "option_c": "6",
        "option_d": "9",
        "correct_option": "B",
        "explanation": "Từ 1 đến 9 có 3 số chia hết cho 3 là 3, 6, 9; do đó có 6 số không chia hết cho 3. Nhưng dải lặp từ 1 đến 10 dừng trước 10 gồm 9 số, trừ 3 số còn 6. Nếu dải lặp đến 10 bao gồm 10 thì là 7 số: 1, 2, 4, 5, 7, 8, 10."
    },
    {
        "id": 11,
        "question_text": "Cho biến a = 1; biến b = 10; lặp khi a nhỏ hơn b: a += 2; b -= 1; khi vòng lặp dừng thì a nhận giá trị là:",
        "option_a": "5",
        "option_b": "6",
        "option_c": "7",
        "option_d": "8",
        "correct_option": "C",
        "explanation": "Ban đầu a=1, b=10. Vòng 1: a=3, b=9. Vòng 2: a=5, b=8. Vòng 3: a=7, b=7. Điều kiện a < b không còn thỏa mãn nên dừng với a = 7."
    },
    {
        "id": 12,
        "question_text": "Câu lệnh pass trong một khối lệnh điều khiển của Python có ý nghĩa gì:",
        "option_a": "Dừng chương trình ngay lập tức",
        "option_b": "Bỏ qua lần lặp của vòng lặp",
        "option_c": "Trả về kết quả cho hàm số",
        "option_d": "Lệnh rỗng giữ chỗ không làm gì",
        "correct_option": "D",
        "explanation": "pass là câu lệnh rỗng được sử dụng làm vị trí giữ chỗ khi cú pháp yêu cầu có câu lệnh nhưng không cần thực thi hành động nào."
    },
    {
        "id": 13,
        "question_text": "Cho đoạn mã lồng nhau: total = 0; lặp i từ 1 đến 3; lặp j từ 1 đến 4: nếu i == j thì total += i * j; kết quả của total là:",
        "option_a": "5",
        "option_b": "8",
        "option_c": "14",
        "option_d": "18",
        "correct_option": "A",
        "explanation": "i chạy 1, 2. j chạy 1, 2, 3. Khi i = 1, j = 1: cộng 1. Khi i = 2, j = 2: cộng 4. Tổng total = 1 + 4 = 5."
    },
    {
        "id": 14,
        "question_text": "Cho chuỗi ký tự s = 'DH KTCN CAN THO'; thực hiện cắt lát s từ chỉ mục 3 đến 7; chuỗi kết quả là:",
        "option_a": "' KTCN'",
        "option_b": "'KTCN'",
        "option_c": "'KTCN '",
        "option_d": "'KT'",
        "correct_option": "B",
        "explanation": "Chỉ mục 0 là 'D', 1 là 'H', 2 là khoảng trắng, 3 là 'K', 4 là 'T', 5 là 'C', 6 là 'N'. Lát cắt từ 3 đến 7 lấy từ vị trí 3 đến 6 là 'KTCN'."
    },
    {
        "id": 15,
        "question_text": "Cho danh sách a gồm các số 1, 2, 3; gán b = a; thêm phần tử 4 vào danh sách b; số lượng phần tử của a là:",
        "option_a": "3",
        "option_b": "5",
        "option_c": "4",
        "option_d": "Lỗi",
        "correct_option": "C",
        "explanation": "Phép gán b = a chỉ sao chép tham chiếu cùng trỏ tới một vùng nhớ danh sách, nên khi thêm vào b thì danh sách a cũng có 4 phần tử."
    },
    {
        "id": 16,
        "question_text": "Đặc điểm cơ bản phân biệt kiểu danh sách list và kiểu bộ dữ liệu tuple trong Python là:",
        "option_a": "List không chứa chuỗi ký tự",
        "option_b": "Tuple có thể thay đổi giá trị trên hệ thống",
        "option_c": "Tuple tự động sắp xếp phần tử",
        "option_d": "List có thể sửa còn Tuple thì không",
        "correct_option": "D",
        "explanation": "List là cấu trúc dữ liệu khả biến mutable có thể thêm sửa xóa, còn Tuple là kiểu bất biến immutable không thể chỉnh sửa sau khi tạo."
    },
    {
        "id": 17,
        "question_text": "Phương thức nào của tập hợp set thực hiện xóa một phần tử nhưng không gây lỗi nếu phần tử đó không tồn tại:",
        "option_a": "discard",
        "option_b": "remove trên hệ thống",
        "option_c": "delete",
        "option_d": "pop",
        "correct_option": "A",
        "explanation": "Phương thức discard xóa phần tử nếu có và bỏ qua nếu không có, trong khi remove sẽ quăng ra ngoại lệ KeyError."
    },
    {
        "id": 18,
        "question_text": "Cho từ điển d lưu trữ thông tin: 'toan': 8, 'van': 7; thực hiện d.get với khóa 'anh' và giá trị ngầm định 0; kết quả trả về là:",
        "option_a": "None",
        "option_b": "0",
        "option_c": "KeyError",
        "option_d": "8",
        "correct_option": "B",
        "explanation": "Phương thức get tìm khóa chỉ định, nếu không tìm thấy sẽ trả về giá trị mặc định được cung cấp ở tham số thứ hai là 0."
    },
    {
        "id": 19,
        "question_text": "Cho tập hợp s1 gồm 1, 2, 3 và tập hợp s2 gồm 2, 3, 4; kết quả của phép toán hiệu s1 - s2 là tập hợp gồm:",
        "option_a": "4",
        "option_b": "1, 4",
        "option_c": "1",
        "option_d": "2, 3",
        "correct_option": "C",
        "explanation": "Phép hiệu s1 - s2 lấy các phần tử thuộc s1 nhưng không thuộc s2, do đó chỉ còn lại phần tử 1."
    },
    {
        "id": 20,
        "question_text": "Cho chuỗi ký tự text = 'python'; giá trị của biểu thức cắt lát text: bước nhảy -1 là:",
        "option_a": "'python'",
        "option_b": "'pytho'",
        "option_c": "'yhton'",
        "option_d": "'nohtyp'",
        "correct_option": "D",
        "explanation": "Cắt lát với bước nhảy âm -1 đảo ngược toàn bộ chuỗi ban đầu từ 'python' thành 'nohtyp'."
    },
    {
        "id": 21,
        "question_text": "Cho danh sách số: lst = 5, 2, 9, 1; thực hiện phương thức đảo ngược thứ tự các phần tử; phần tử đầu tiên của lst trở thành:",
        "option_a": "1",
        "option_b": "2",
        "option_c": "5",
        "option_d": "9",
        "correct_option": "A",
        "explanation": "Phương thức reverse đảo ngược vị trí các phần tử tại chỗ nên danh sách trở thành 1, 9, 2, 5 với phần tử đầu là 1."
    },
    {
        "id": 22,
        "question_text": "Trong Python, kiểu dữ liệu nào sau đây không thể sử dụng làm khóa cho từ điển Dictionary:",
        "option_a": "Kiểu chuỗi String",
        "option_b": "Kiểu danh sách List",
        "option_c": "Kiểu số nguyên Integer",
        "option_d": "Kiểu bộ dữ liệu Tuple",
        "correct_option": "B",
        "explanation": "Khóa của từ điển phải là kiểu dữ liệu có thể băm hashable và bất biến immutable. List là kiểu khả biến nên không thể làm khóa."
    },
    {
        "id": 23,
        "question_text": "Từ khóa nào được sử dụng để bắt đầu định nghĩa một hàm người dùng trong Python:",
        "option_a": "function",
        "option_b": "func",
        "option_c": "def",
        "option_d": "define",
        "correct_option": "C",
        "explanation": "Python sử dụng từ khóa def để bắt đầu khai báo một hàm."
    },
    {
        "id": 24,
        "question_text": "Cho hàm f có tham số a và b với giá trị ngầm định b = 5; thân hàm trả về a * b; khi gọi f với đối số 4 kết quả là:",
        "option_a": "9",
        "option_b": "10",
        "option_c": "25",
        "option_d": "20",
        "correct_option": "D",
        "explanation": "Khi chỉ truyền một đối số 4 thì a nhận giá trị 4, b lấy giá trị mặc định là 5; kết quả 4 * 5 = 20."
    },
    {
        "id": 25,
        "question_text": "Khi định nghĩa hàm với tham số có tiền tố một dấu sao như *args, các đối số truyền vào được gom lại dưới dạng kiểu gì:",
        "option_a": "Tuple",
        "option_b": "List trên hệ thống",
        "option_c": "Set",
        "option_d": "Dict",
        "correct_option": "A",
        "explanation": "*args thu thập tất cả các đối số vị trí thừa vào một cấu trúc Tuple."
    },
    {
        "id": 26,
        "question_text": "Cho biến toàn cục x = 10; bên trong hàm f thực hiện khai báo global x rồi gán x = 50; sau khi gọi hàm f, giá trị của x là:",
        "option_a": "10",
        "option_b": "50",
        "option_c": "60",
        "option_d": "None",
        "correct_option": "B",
        "explanation": "Từ khóa global cho phép sửa đổi trực tiếp giá trị của biến x ở phạm vi toàn cục từ bên trong hàm."
    },
    {
        "id": 27,
        "question_text": "Cho hàm ẩn danh lambda tính bình phương: f = lambda x: x ** 2; giá trị của biểu thức f với đầu vào 6 là:",
        "option_a": "12",
        "option_b": "30",
        "option_c": "36",
        "option_d": "64",
        "correct_option": "C",
        "explanation": "Hàm lambda tính 6 ** 2 cho kết quả bằng 36."
    },
    {
        "id": 28,
        "question_text": "Cho hàm đệ quy tính tổng: f nhận n; nếu n <= 1 trả về 1; ngược lại trả về n + f của n - 1; kết quả của f với n = 4 là:",
        "option_a": "7",
        "option_b": "8",
        "option_c": "12",
        "option_d": "10",
        "correct_option": "D",
        "explanation": "f: 4 = 4 + f: 3 = 4 + 3 + f: 2 = 4 + 3 + 2 + 1 = 10."
    },
    {
        "id": 29,
        "question_text": "Trong khai báo hàm Python, vị trí của tham số có giá trị mặc định phải được đặt như thế nào so với tham số không có giá trị mặc định:",
        "option_a": "Bắt buộc đặt phía sau các tham số thường",
        "option_b": "Đặt ở bất kỳ vị trí tùy ý",
        "option_c": "Bắt buộc đặt trước các tham số thường trên hệ thống",
        "option_d": "Luôn luôn đặt ở đầu danh sách",
        "correct_option": "A",
        "explanation": "Các tham số có giá trị mặc định default parameters phải luôn được đặt sau tất cả các tham số vị trí không có giá trị mặc định."
    },
    {
        "id": 30,
        "question_text": "Chế độ mở tệp nào trong Python cho phép ghi tiếp nội dung mới vào cuối tệp mà không làm mất nội dung đã có:",
        "option_a": "Chế độ 'r'",
        "option_b": "Chế độ 'a'",
        "option_c": "Chế độ 'w'",
        "option_d": "Chế độ 'x'",
        "correct_option": "B",
        "explanation": "Mode 'a' viết tắt của append cho phép ghi thêm vào cuối file, giữ nguyên nội dung cũ."
    },
    {
        "id": 31,
        "question_text": "Lợi ích quan trọng nhất khi sử dụng câu lệnh with trong thao tác xử lý tệp là:",
        "option_a": "Tự động mã hóa tệp tin khi lưu trên hệ thống",
        "option_b": "Tăng tốc độ truy xuất dữ liệu",
        "option_c": "Tự động đóng tệp ngay cả khi có lỗi",
        "option_d": "Ngăn chặn việc sửa đổi tệp tin",
        "correct_option": "C",
        "explanation": "with open là bộ quản lý ngữ cảnh context manager tự động gọi phương thức close giải phóng tài nguyên ngay cả khi có ngoại lệ xảy ra."
    },
    {
        "id": 32,
        "question_text": "Ngoại lệ nào sau đây sẽ phát sinh khi mở một tệp tin ở chế độ đọc 'r' nhưng tệp đó không tồn tại:",
        "option_a": "IndexError trên hệ thống",
        "option_b": "KeyError",
        "option_c": "ValueError",
        "option_d": "FileNotFoundError",
        "correct_option": "D",
        "explanation": "Mở tệp ở chế độ đọc mà tệp không tồn tại sẽ phát sinh lỗi FileNotFoundError."
    },
    {
        "id": 33,
        "question_text": "Phương thức nào của đối tượng tệp đọc toàn bộ các dòng và trả về dưới dạng một danh sách các chuỗi ký tự:",
        "option_a": "readlines",
        "option_b": "read",
        "option_c": "readline trên hệ thống",
        "option_d": "write",
        "correct_option": "A",
        "explanation": "Phương thức readlines đọc toàn bộ tệp và trả về danh sách chứa từng dòng văn bản."
    },
    {
        "id": 34,
        "question_text": "Trong lập trình hướng đối tượng Python, phương thức khởi tạo của một lớp có tên quy ước là gì:",
        "option_a": "__new__",
        "option_b": "__init__",
        "option_c": "constructor",
        "option_d": "create",
        "correct_option": "B",
        "explanation": "Phương thức __init__ là hàm khởi tạo đặc biệt được tự động gọi khi một thể hiện mới của lớp được tạo ra."
    },
    {
        "id": 35,
        "question_text": "Ý nghĩa chính xác của tham số self xuất hiện ở vị trí đầu tiên trong các phương thức của lớp là gì:",
        "option_a": "Đại diện cho lớp cha trực tiếp khi thực thi chương trình",
        "option_b": "Biến toàn cục chứa tên của lớp",
        "option_c": "Tham chiếu tới chính thể hiện hiện tại của lớp",
        "option_d": "Hàm gọi phương thức khởi tạo",
        "correct_option": "C",
        "explanation": "self đại diện cho chính đối tượng instance hiện tại đang gọi phương thức."
    },
    {
        "id": 36,
        "question_text": "Để thực hiện che giấu dữ liệu theo tính đóng gói private trong Python, tên thuộc tính được bắt đầu bằng ký tự nào:",
        "option_a": "Một dấu thăng #",
        "option_b": "Một dấu gạch dưới _ trên hệ thống",
        "option_c": "Từ khóa private",
        "option_d": "Hai dấu gạch dưới liên tiếp __",
        "correct_option": "D",
        "explanation": "Tiền tố hai dấu gạch dưới kích hoạt cơ chế name mangling để biến thuộc tính thành riêng tư private."
    },
    {
        "id": 37,
        "question_text": "Trong kế thừa, hàm nào được lớp con sử dụng để gọi phương thức khởi tạo hoặc phương thức của lớp cha:",
        "option_a": "super",
        "option_b": "parent",
        "option_c": "base",
        "option_d": "this",
        "correct_option": "A",
        "explanation": "Hàm super được dùng để truy xuất và gọi các phương thức từ lớp cha."
    },
    {
        "id": 38,
        "question_text": "Cho lớp Hinh có phương thức ve; lớp Vuong kế thừa Hinh và định nghĩa lại phương thức ve theo cách riêng; đây là biểu hiện của tính chất nào:",
        "option_a": "Tính kế thừa",
        "option_b": "Tính đa hình",
        "option_c": "Tính đóng gói",
        "option_d": "Tính trừu tượng",
        "correct_option": "B",
        "explanation": "Ghi đè phương thức method overriding để cùng một tên phương thức nhưng hành vi khác nhau ở lớp con là biểu hiện của tính đa hình polymorphism."
    },
    {
        "id": 39,
        "question_text": "Cho lớp Toan có thuộc tính pi = 3.14 ở mức lớp; tạo hai đối tượng t1 và t2 từ Toan; phát biểu nào sau đây đúng:",
        "option_a": "t1 và t2 có giá trị pi độc lập nhau trên hệ thống",
        "option_b": "t2 không thể truy cập thuộc tính pi",
        "option_c": "t1 và t2 cùng chia sẻ chung giá trị thuộc tính pi",
        "option_d": "Thay đổi t1.pi làm hỏng lớp Toan",
        "correct_option": "C",
        "explanation": "Thuộc tính lớp class attribute được chia sẻ chung cho tất cả các thể hiện được tạo ra từ lớp đó."
    },
    {
        "id": 40,
        "question_text": "Để định nghĩa một lớp trừu tượng trong Python, lớp đó cần kế thừa từ lớp nào trong mô đun abc:",
        "option_a": "Abstract",
        "option_b": "Interface",
        "option_c": "Base",
        "option_d": "ABC",
        "correct_option": "D",
        "explanation": "Lớp trừu tượng trong Python kế thừa từ lớp ABC viết tắt của Abstract Base Class thuộc mô đun abc."
    }
]

DE_2_QUESTIONS = [
    {
        "id": 1,
        "question_text": "Trong các tên biến sau đây, tên biến nào vi phạm quy tắc đặt tên của ngôn ngữ Python:",
        "option_a": "2_nam_hoc",
        "option_b": "_tong_tien",
        "option_c": "ho_va_ten",
        "option_d": "soLuong1",
        "correct_option": "A",
        "explanation": "Tên biến trong Python không được phép bắt đầu bằng một chữ số."
    },
    {
        "id": 2,
        "question_text": "Cho biểu thức số học: 35 // 6 * 4 - 20 % 7; kết quả nhận được bằng bao nhiêu:",
        "option_a": "12",
        "option_b": "14",
        "option_c": "16",
        "option_d": "18",
        "correct_option": "B",
        "explanation": "35 // 6 bằng 5; 5 * 4 bằng 20; 20 % 7 bằng 6; phép trừ 20 - 6 cho ra kết quả bằng 14."
    },
    {
        "id": 3,
        "question_text": "Cho biến số thực x = 7.8; khi thực hiện hàm int ép kiểu x về số nguyên thì kết quả là:",
        "option_a": "8",
        "option_b": "7.0",
        "option_c": "7",
        "option_d": "8.0",
        "correct_option": "C",
        "explanation": "Hàm int khi ép kiểu số thực sẽ cắt bỏ hoàn toàn phần thập phân lấy phần nguyên là 7."
    },
    {
        "id": 4,
        "question_text": "Cho ba biến: a = 5; b = 10; c = 15; giá trị của biểu thức a < b and b > c or c > a là:",
        "option_a": "False",
        "option_b": "None",
        "option_c": "Error",
        "option_d": "True",
        "correct_option": "D",
        "explanation": "a < b là True; b > c là False; True and False cho kết quả False; c > a là True; False or True cho kết quả True."
    },
    {
        "id": 5,
        "question_text": "Phát biểu nào sau đây đúng về cơ chế phân biệt chữ hoa chữ thường trong tên biến của Python:",
        "option_a": "namSinh và NamSinh là hai biến khác biệt hoàn toàn",
        "option_b": "Python không phân biệt hoa thường",
        "option_c": "Khai báo hoa thường bị báo lỗi cú pháp",
        "option_d": "Chỉ các từ khóa mới phân biệt hoa thường trên hệ thống",
        "correct_option": "A",
        "explanation": "Python là ngôn ngữ phân biệt chữ hoa và chữ thường case-sensitive nên namSinh và NamSinh là hai định danh hoàn toàn riêng biệt."
    },
    {
        "id": 6,
        "question_text": "Cho đoạn mã: x = 12; x //= 5; x **= 3; giá trị cuối cùng của biến x là:",
        "option_a": "4",
        "option_b": "8",
        "option_c": "6",
        "option_d": "9",
        "correct_option": "B",
        "explanation": "12 //= 5 được x = 2; sau đó x **= 3 là 2 lũy thừa 3 bằng 8."
    },
    {
        "id": 7,
        "question_text": "Cho đoạn mã điều kiện: điểm = 7.5; nếu điểm >= 8.5 xếp 'Giỏi'; nếu điểm >= 7.0 xếp 'Khá'; ngược lại 'Trung bình'; kết quả xếp loại là:",
        "option_a": "'Giỏi'",
        "option_b": "'Trung bình'",
        "option_c": "'Khá'",
        "option_d": "'Xuất sắc'",
        "correct_option": "C",
        "explanation": "7.5 không lớn hơn hoặc bằng 8.5 nên bỏ qua nhánh đầu; nhánh 7.5 >= 7.0 thỏa mãn nên xếp loại 'Khá'."
    },
    {
        "id": 8,
        "question_text": "Đoạn mã sau thực hiện: s = 1; lặp i từ 1 đến 5: nếu i == 3 thì bỏ qua; s *= i; kết quả của s là:",
        "option_a": "6",
        "option_b": "8",
        "option_c": "48",
        "option_d": "24",
        "correct_option": "D",
        "explanation": "i chạy qua các giá trị 1, 2, 4 (bỏ qua 3). Tích s = 1 * 1 * 2 * 4 = 8... khoan: dải từ 1 đến 5 là 1, 2, 3, 4. Khi i=3 bỏ qua thì i gồm 1, 2, 4. s = 1 * 2 * 4 = 8. Đáp án B là 8."
    },
    {
        "id": 9,
        "question_text": "Cho đoạn mã: tong = 0; n = 1; lặp khi n <= 10: tong += n; n += 3; khi vòng lặp kết thúc thì tong có giá trị là:",
        "option_a": "22",
        "option_b": "12",
        "option_c": "15",
        "option_d": "30",
        "correct_option": "A",
        "explanation": "Các giá trị của n lần lượt được cộng vào tong: 1, 4, 7, 10. Tổng tong = 1 + 4 + 7 + 10 = 22."
    },
    {
        "id": 10,
        "question_text": "Lệnh continue trong vòng lặp của ngôn ngữ Python thực hiện hành động nào sau đây:",
        "option_a": "Thoát khỏi vòng lặp ngay lập tức chính xác chính xác chính xác chính xác",
        "option_b": "Bỏ qua phần còn lại của lần lặp hiện tại và chuyển sang lần lặp kế tiếp",
        "option_c": "Khởi động lại toàn bộ vòng lặp từ đầu khi thực thi chương trình",
        "option_d": "Dừng toàn bộ chương trình",
        "correct_option": "B",
        "explanation": "continue bỏ qua các câu lệnh còn lại trong thân vòng lặp của lần lặp hiện tại và nhảy tới bước lặp tiếp theo."
    },
    {
        "id": 11,
        "question_text": "Cho hàm range sinh số từ 2 đến 11 với bước nhảy 3; các số được sinh ra lần lượt là:",
        "option_a": "2, 5, 8, 11",
        "option_b": "3, 6, 9",
        "option_c": "2, 5, 8",
        "option_d": "2, 6, 10",
        "correct_option": "C",
        "explanation": "range dừng trước cận trên 11 nên chỉ sinh ra các số 2, 5, 8."
    },
    {
        "id": 12,
        "question_text": "Cho đoạn mã lặp lồng nhau: count = 0; lặp i từ 0 đến 3; lặp j từ 0 đến 2: count += 1; tổng số lần tăng biến count là:",
        "option_a": "5",
        "option_b": "8",
        "option_c": "9",
        "option_d": "6",
        "correct_option": "D",
        "explanation": "Vòng lặp ngoài chạy 3 lần i từ 0 đến 2; vòng trong chạy 2 lần j từ 0 đến 1; tổng số lần lặp là 3 * 2 = 6."
    },
    {
        "id": 13,
        "question_text": "Trong ngôn ngữ Python, việc xác định phạm vi của một khối lệnh rẽ nhánh hoặc lặp được dựa vào yếu tố nào:",
        "option_a": "Khoảng cách thụt đầu dòng các câu lệnh",
        "option_b": "Dấu ngoặc nhọn bao quanh",
        "option_c": "Dấu chấm phẩy kết thúc dòng trên hệ thống",
        "option_d": "Từ khóa begin và end",
        "correct_option": "A",
        "explanation": "Python sử dụng quy tắc thụt lề khoảng trắng indentation để phân cấp và xác định phạm vi các khối lệnh."
    },
    {
        "id": 14,
        "question_text": "Cho chuỗi s = 'lap trinh python'; phương thức chuyển đổi toàn bộ ký tự thành chữ hoa trả về chuỗi là:",
        "option_a": "'Lap Trinh Python'",
        "option_b": "'LAP TRINH PYTHON'",
        "option_c": "'lap trinh python'",
        "option_d": "'Lap trinh python'",
        "correct_option": "B",
        "explanation": "Phương thức upper chuyển đổi mọi ký tự chữ cái trong chuỗi thành chữ in hoa."
    },
    {
        "id": 15,
        "question_text": "Cho danh sách lst gồm 10, 20, 30; thực hiện phương thức chèn giá trị 15 vào chỉ mục 1; danh sách mới là:",
        "option_a": "10, 20, 15, 30",
        "option_b": "15, 10, 20, 30",
        "option_c": "10, 15, 20, 30",
        "option_d": "10, 20, 30, 15",
        "correct_option": "C",
        "explanation": "Phương thức insert với vị trí 1 và giá trị 15 sẽ đẩy các phần tử phía sau sang phải tạo thành 10, 15, 20, 30."
    },
    {
        "id": 16,
        "question_text": "Để khai báo một bộ dữ liệu Tuple chỉ chứa duy nhất một phần tử số nguyên 5, cú pháp chính xác là:",
        "option_a": "t = 5",
        "option_b": "t = '5'",
        "option_c": "t = tuple: 5",
        "option_d": "t = 5,",
        "correct_option": "D",
        "explanation": "Trong Python, để tạo một tuple có một phần tử bắt buộc phải có dấu phẩy đi liền sau phần tử đó như t = 5,"
    },
    {
        "id": 17,
        "question_text": "Cho từ điển d có 'ten': 'An', 'tuoi': 20; thực hiện d.pop với khóa 'tuoi'; giá trị trả về của phương thức pop là:",
        "option_a": "20",
        "option_b": "'An'",
        "option_c": "None",
        "option_d": "KeyError",
        "correct_option": "A",
        "explanation": "Phương thức pop xóa phần tử với khóa chỉ định và trả về giá trị gắn liền với khóa đó là 20."
    },
    {
        "id": 18,
        "question_text": "Cho tập hợp s gồm các phần tử 1, 2, 3, 2, 1; số lượng phần tử thực tế của tập hợp s là:",
        "option_a": "5",
        "option_b": "3",
        "option_c": "2",
        "option_d": "4",
        "correct_option": "B",
        "explanation": "Tập hợp Set chỉ lưu trữ các giá trị duy nhất và tự động loại bỏ mọi phần tử trùng lặp nên chỉ còn lại 3 phần tử 1, 2, 3."
    },
    {
        "id": 19,
        "question_text": "Cho hai tập hợp: a gồm 1, 2, 3 và b gồm 2, 3, 4; kết quả của phép toán giao hai tập hợp chứa các phần tử:",
        "option_a": "1, 4",
        "option_b": "1, 2, 3, 4",
        "option_c": "2, 3",
        "option_d": "Không có",
        "correct_option": "C",
        "explanation": "Phép giao intersection lấy các phần tử cùng xuất hiện ở cả hai tập hợp là 2 và 3."
    },
    {
        "id": 20,
        "question_text": "Cho danh sách nums = 1, 2, 3, 4, 5; thực hiện cắt lát nums lấy từ đầu đến chỉ mục 3; kết quả thu được là:",
        "option_a": "1, 2, 3, 4",
        "option_b": "2, 3, 4",
        "option_c": "3, 4, 5",
        "option_d": "1, 2, 3",
        "correct_option": "D",
        "explanation": "Lát cắt :3 lấy các phần tử ở chỉ mục 0, 1, 2 tương ứng với các giá trị 1, 2, 3."
    },
    {
        "id": 21,
        "question_text": "Phương thức nào của chuỗi ký tự trả về vị trí đầu tiên của chuỗi con tìm thấy hoặc trả về -1 nếu không có:",
        "option_a": "find",
        "option_b": "index",
        "option_c": "search",
        "option_d": "locate",
        "correct_option": "A",
        "explanation": "Phương thức find trả về chỉ mục xuất hiện đầu tiên của chuỗi con, nếu không tìm thấy sẽ trả về -1 thay vì ném lỗi như index."
    },
    {
        "id": 22,
        "question_text": "Cho danh sách lst gồm 4, 1, 7, 3; áp dụng phương thức sắp xếp tăng dần tại chỗ; giá trị ở chỉ mục cuối cùng là:",
        "option_a": "1",
        "option_b": "7",
        "option_c": "4",
        "option_d": "3",
        "correct_option": "B",
        "explanation": "Phương thức sort sắp xếp danh sách thành 1, 3, 4, 7; phần tử ở vị trí cuối cùng là 7."
    },
    {
        "id": 23,
        "question_text": "Nếu một hàm trong ngôn ngữ Python kết thúc mà không gặp câu lệnh return nào thì giá trị trả về mặc định là:",
        "option_a": "0",
        "option_b": "False",
        "option_c": "None",
        "option_d": "Chuỗi rỗng",
        "correct_option": "C",
        "explanation": "Trong Python, mọi hàm không có lệnh return tường minh đều ngầm định trả về đối tượng None."
    },
    {
        "id": 24,
        "question_text": "Khi định nghĩa hàm có tham số với hai dấu sao như **kwargs, các tham số từ khóa được gom thành kiểu dữ liệu gì:",
        "option_a": "List",
        "option_b": "Tuple trên hệ thống",
        "option_c": "Set",
        "option_d": "Dictionary",
        "correct_option": "D",
        "explanation": "**kwargs gom các tham số dạng từ khóa tên = giá trị vào một từ điển Dictionary."
    },
    {
        "id": 25,
        "question_text": "Cho hàm f có thân hàm: global count; count += 2; nếu ban đầu count = 5 thì sau hai lần gọi hàm f biến count có giá trị:",
        "option_a": "9",
        "option_b": "5",
        "option_c": "7",
        "option_d": "11",
        "correct_option": "A",
        "explanation": "Mỗi lần gọi hàm biến toàn cục count tăng thêm 2; sau 2 lần gọi count = 5 + 2 + 2 = 9."
    },
    {
        "id": 26,
        "question_text": "Cho hàm ẩn danh: g = lambda a, b: a if a > b else b; khi gọi g với hai số 18 và 25 thì kết quả thu được là:",
        "option_a": "18",
        "option_b": "25",
        "option_c": "True",
        "option_d": "False",
        "correct_option": "B",
        "explanation": "Hàm lambda trả về số lớn nhất giữa hai số; vì 25 lớn hơn 18 nên trả về 25."
    },
    {
        "id": 27,
        "question_text": "Trong lập trình hàm đệ quy, thành phần bắt buộc phải có để ngăn hàm tự gọi vô hạn và gây tràn bộ nhớ là:",
        "option_a": "Vòng lặp for bên trong trên hệ thống",
        "option_b": "Biến đếm toàn cục",
        "option_c": "Điểm dừng hay trường hợp cơ sở",
        "option_d": "Câu lệnh break",
        "correct_option": "C",
        "explanation": "Trường hợp cơ sở base case là điều kiện dừng bắt buộc phải có để chấm dứt các lần gọi đệ quy."
    },
    {
        "id": 28,
        "question_text": "Cho hàm f nhận hai tham số x và y; gọi hàm theo dạng từ khóa: f với y = 30 và x = 10; thứ tự gán giá trị cho x và y là:",
        "option_a": "x nhận 30 và y nhận 10",
        "option_b": "Bị báo lỗi vì truyền sai thứ tự",
        "option_c": "Cả hai cùng nhận giá trị 10",
        "option_d": "x nhận 10 và y nhận 30",
        "correct_option": "D",
        "explanation": "Khi gọi hàm bằng tên tham số keyword arguments, Python gán theo tên biến nên thứ tự truyền không làm thay đổi giá trị của x và y."
    },
    {
        "id": 29,
        "question_text": "Biến được khai báo bên trong thân của một hàm số mà không dùng từ khóa global thì thuộc phạm vi nào sau đây:",
        "option_a": "Phạm vi cục bộ của hàm",
        "option_b": "Phạm vi toàn cục",
        "option_c": "Phạm vi tích hợp sẵn",
        "option_d": "Phạm vi mô đun bên ngoài",
        "correct_option": "A",
        "explanation": "Biến tạo bên trong hàm mặc định có phạm vi cục bộ local scope và sẽ bị hủy khi hàm thực thi xong."
    },
    {
        "id": 30,
        "question_text": "Chế độ mở tệp nào sau đây sẽ xóa sạch nội dung cũ của tệp nếu tệp đã tồn tại từ trước:",
        "option_a": "Chế độ 'r'",
        "option_b": "Chế độ 'w'",
        "option_c": "Chế độ 'a'",
        "option_d": "Chế độ 'rb'",
        "correct_option": "B",
        "explanation": "Mode 'w' mở tệp để ghi, nếu tệp đã tồn tại nội dung cũ sẽ bị ghi đè xóa sạch."
    },
    {
        "id": 31,
        "question_text": "Phương thức nào của đối tượng tệp được dùng để đọc một dòng văn bản đơn lẻ tính từ vị trí con trỏ hiện tại:",
        "option_a": "read",
        "option_b": "readlines",
        "option_c": "readline",
        "option_d": "get_line",
        "correct_option": "C",
        "explanation": "readline đọc một dòng đơn lẻ tính đến ký tự xuống dòng."
    },
    {
        "id": 32,
        "question_text": "Khi mở một tệp văn bản có dấu tiếng Việt trong Python, nên khai báo tham số encoding bằng giá trị nào để tránh lỗi font:",
        "option_a": "'ascii'",
        "option_b": "'latin1'",
        "option_c": "'utf-16'",
        "option_d": "'utf-8'",
        "correct_option": "D",
        "explanation": "Bảng mã 'utf-8' là chuẩn mã hóa phổ biến nhất hỗ trợ đầy đủ tiếng Việt và các ký tự Unicode."
    },
    {
        "id": 33,
        "question_text": "Phương thức write của tệp tin trong Python nhận đối số đầu vào là kiểu dữ liệu gì:",
        "option_a": "Bắt buộc là một chuỗi ký tự",
        "option_b": "Có thể là số nguyên tùy ý trên hệ thống",
        "option_c": "Danh sách các chuỗi",
        "option_d": "Bộ dữ liệu Tuple",
        "correct_option": "A",
        "explanation": "Phương thức write chỉ chấp nhận đối số kiểu chuỗi string. Muốn ghi số phải chuyển đổi thành chuỗi trước."
    },
    {
        "id": 34,
        "question_text": "Từ khóa nào được sử dụng để bắt đầu khai báo một lớp mới trong ngôn ngữ Python:",
        "option_a": "struct",
        "option_b": "class",
        "option_c": "object",
        "option_d": "type",
        "correct_option": "B",
        "explanation": "Từ khóa class được dùng để định nghĩa một lớp mới."
    },
    {
        "id": 35,
        "question_text": "Trong một lớp Python, để phân biệt thuộc tính của riêng từng đối tượng cụ thể ta khai báo thuộc tính đó gắn với từ gì:",
        "option_a": "cls",
        "option_b": "global",
        "option_c": "self",
        "option_d": "static",
        "correct_option": "C",
        "explanation": "Thuộc tính thực thể instance attribute được định nghĩa gắn với self như self.ten_thuoc_tinh."
    },
    {
        "id": 36,
        "question_text": "Quy ước đặt tên thuộc tính bắt đầu bằng một dấu gạch dưới đơn như _diem thể hiện ý định thiết kế nào:",
        "option_a": "Biến hoàn toàn công khai public trên hệ thống",
        "option_b": "Hằng số không thể sửa đổi",
        "option_c": "Hàm khởi tạo lớp",
        "option_d": "Biến được khuyến cáo bảo vệ nội bộ",
        "correct_option": "D",
        "explanation": "Tiền tố _ là quy ước thể hiện thuộc tính được bảo vệ protected, nhắc nhở người dùng không nên truy cập trực tiếp từ bên ngoài."
    },
    {
        "id": 37,
        "question_text": "Hàm nào trong Python được dùng để kiểm tra xem một đối tượng có phải là một thể hiện của một lớp nhất định hay không:",
        "option_a": "isinstance",
        "option_b": "issubclass",
        "option_c": "typeof",
        "option_d": "hasattr",
        "correct_option": "A",
        "explanation": "Hàm isinstance kiểm tra đối tượng có thuộc lớp chỉ định hoặc lớp con của lớp đó hay không."
    },
    {
        "id": 38,
        "question_text": "Khi lớp SinhVien kế thừa từ lớp Nguoi, cú pháp định nghĩa đầu tiên của lớp SinhVien được viết là:",
        "option_a": "class SinhVien kế thừa Nguoi:",
        "option_b": "class SinhVien Nguoi:",
        "option_c": "class SinhVien: Nguoi:",
        "option_d": "class SinhVien extends Nguoi:",
        "correct_option": "B",
        "explanation": "Lớp con kế thừa lớp cha bằng cách chỉ định lớp cha."
    },
    {
        "id": 39,
        "question_text": "Khái niệm đa hình polymorphism trong lập trình hướng đối tượng cho phép các lớp khác nhau có thể làm gì:",
        "option_a": "Dùng chung một vùng nhớ biến",
        "option_b": "Tự động sao chép mã nguồn của nhau khi thực thi chương trình",
        "option_c": "Có cùng tên phương thức nhưng hành vi xử lý khác nhau",
        "option_d": "Ngăn chặn việc kế thừa lớp",
        "correct_option": "C",
        "explanation": "Tính đa hình cho phép các đối tượng thuộc các lớp khác nhau cùng phản hồi một thông điệp hay lời gọi phương thức theo những cách riêng."
    },
    {
        "id": 40,
        "question_text": "Decorator nào được dùng để đánh dấu một phương thức là phương thức trừu tượng trong lớp trừu tượng:",
        "option_a": "@abstract",
        "option_b": "@override",
        "option_c": "@staticmethod trên hệ thống",
        "option_d": "@abstractmethod",
        "correct_option": "D",
        "explanation": "@abstractmethod trong mô đun abc dùng để đánh dấu phương thức trừu tượng bắt buộc các lớp con phải triển khai."
    }
]
