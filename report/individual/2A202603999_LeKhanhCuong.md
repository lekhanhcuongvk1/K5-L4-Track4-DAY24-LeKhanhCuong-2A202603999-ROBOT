# Báo cáo Day 24 · Robot

- Họ tên: **Lê Khánh Cường**
- MSSV: **2A202603999** · Lớp: **K5 L4 Track 4**
- Môi trường: Python 3.11.4, NumPy 2.1.3. Đơn vị sử dụng: mét, giây, radian.
- Lời giải: [robot_lab/solution.py](../../src/robot/robot_lab/solution.py).
- Kết quả: [results.json](../../src/robot/results.json), [A.csv](../../src/robot/results/A.csv), [B.csv](../../src/robot/results/B.csv), [C.csv](../../src/robot/results/C.csv), [runs.csv](../../src/robot/results/runs.csv).
- Commit chẩn đoán trước reveal: `c158d9ccef758a83c4dc919366ea0ace4a4103aa`. Hash lời giải: `ef6fb7380bed`.

Tôi thực hiện nhánh Robot với 4 seed tuning và 4 seed eval sinh từ MSSV. Các cấu hình được chọn trên tuning rồi giữ cố định khi chạy eval. Tôi có sử dụng Codex hỗ trợ đọc yêu cầu, viết TODO và bonus, chạy kiểm tra, tổng hợp số liệu và biên tập báo cáo.

## A · Offset thời gian

### Dự đoán ban đầu

Dự đoán A được lưu lúc **11:28:06.950121 ngày 10/12/2026 (UTC+7)**, trước lần chạy A đầu tiên. Tôi dự đoán bù offset LiDAR sẽ giảm ATE và cải thiện tỷ lệ NIS/NEES trong dải, nhất là khi robot quay. Gyro có thể giảm nhiễu hướng nhưng sẽ kém hiệu quả nếu bị trôi. Nội dung gốc và dấu thời gian được giữ trong JSON và nhật ký.

### Cách thực hiện và kết quả

Tôi dùng EKF dự báo pose từ odometry, cập nhật beacon bằng dạng Joseph và đưa sai số góc về [−π, π). Với gyro, tôi tích phân hình thang và cộng trọng số của các mẫu dùng chung trước khi tính phương sai. Offset được quét từ 0 đến 200 ms, bước 10 ms. Tiêu chí là NIS trung bình nhỏ nhất trên số đo trước giây 18, chỉ sử dụng dữ liệu cảm biến và vị trí beacon đã biết.

Cấu hình được chọn là **compensated, không dùng gyro**, theo ATE trung bình trên tuning. Bảng dưới lấy trung bình đều theo các hàng seed × offset; hai cột cuối là tỷ lệ mẫu nằm trong dải nhất quán.

| Split | Mode | Gyro | n hàng | ATE (m) | NIS trong dải | NEES trong dải |
| --- | --- | --- | --- | --- | --- | --- |
| eval | compensated | False | 20 | 0.03970 | 0.94052 | 0.63399 |
| tuning | compensated | False | 20 | 0.03003 | 0.94532 | 0.77376 |
| tuning | compensated | True | 20 | 0.03631 | 0.86580 | 0.60911 |
| tuning | interpolated | False | 20 | 0.06276 | 0.93416 | 0.32864 |
| tuning | interpolated | True | 20 | 0.06973 | 0.81896 | 0.22947 |
| tuning | nearest | False | 20 | 0.06202 | 0.93286 | 0.33392 |
| tuning | nearest | True | 20 | 0.06895 | 0.81902 | 0.23259 |

Ở cùng cấu hình không dùng gyro, ATE tuning của nearest, interpolated và compensated lần lượt là **0,06202; 0,06276; 0,03003 m**. Bù offset giảm ATE khoảng **51,6%** so với nearest. Tỷ lệ NIS trong dải tăng từ 0,93286 lên 0,94532; NEES tăng từ 0,33392 lên 0,77376. Kết quả này phù hợp với dự đoán ban đầu.

Gyro chưa cải thiện kết quả tổng hợp: ATE tuning của compensated tăng từ 0,03003 lên 0,03631 m khi dùng gyro. Bộ tuning có cả lỗi gyro drift nên thêm cảm biến không đồng nghĩa kết quả luôn tốt hơn. Nội suy không bù cũng chưa tốt hơn nearest trong phép so sánh này; chu kỳ odometry 20 ms nhỏ hơn nhiều so với offset LiDAR đang xét.

Trên eval, tôi chỉ báo cấu hình đã chọn:

| Eval offset (s) | n seed | ATE trung bình (m) | ATE lớn nhất (m) | Offset ước lượng TB (s) |
| --- | --- | --- | --- | --- |
| 0.0 | 4 | 0.03837 | 0.06324 | 0.00750 |
| 0.05 | 4 | 0.04085 | 0.07519 | 0.04750 |
| 0.1 | 4 | 0.04085 | 0.07519 | 0.09750 |
| 0.15 | 4 | 0.04085 | 0.07519 | 0.14750 |
| 0.2 | 4 | 0.03760 | 0.07519 | 0.18750 |

### Phép tính minh họa

Tôi chọn hàng eval seed `777788707434177379`, Δt = **0,10 s** trong A.csv. Hàng này có offset ước lượng 0,090 s và ATE 0,02534 m.

Với giả định **v = 0,5 m/s**, **ω = 0,4 rad/s**, beacon cách robot **r = 3 m**:

- Sai lệch do tịnh tiến: vΔt = 0,5 × 0,10 = **0,05 m**.
- Sai lệch do quay, xấp xỉ góc nhỏ: ωΔt·r = 0,4 × 0,10 × 3 = **0,12 m**.

Trong ví dụ này, thành phần do quay lớn hơn thành phần tịnh tiến. Điều đó giải thích vì sao offset đáng chú ý ở đoạn robot rẽ. Hai giá trị trên là phép tính minh họa, còn ATE trong CSV được tổng hợp cả lượt chạy, chưa tách riêng đoạn quay.

## B · Quỹ đạo và quyết định

### Dự đoán ban đầu

Dự đoán B được lưu lúc **11:28:07.197272 ngày 10/12/2026 (UTC+7)**. Tôi dự đoán CV phù hợp người đi đều ở horizon ngắn; CTRV có lợi khi quay đều ở 2–3 s; static có lợi khi người đứng lại. Với luật dừng, tôi dự đoán predictive giảm dừng thừa nhưng có thể tăng dừng sót; tăng C từ 0,1 lên 1,2 m sẽ làm robot dừng nhiều hơn.

### So sánh mô hình dự đoán

Runner chọn **σₐ = 2,0 m/s²** theo FDE trung bình của CV trên tuning. Cấu hình này được giữ nguyên trên eval. Tôi dùng ba mô hình: CV ngoại suy vận tốc hiện tại, CTRV ước lượng tốc độ quay từ 1 s lịch sử gần nhất, static giữ nguyên vị trí. Khi ước lượng tốc độ quay, các mẫu gần đứng yên được loại vì hướng vận tốc không ổn định.

Bảng dưới gộp eval theo số quỹ đạo hợp lệ **n**. ADE và FDE có đơn vị mét; miss là tỷ lệ FDE > 0,5 m. Mẫu thiếu track không được đưa vào sai số quỹ đạo.

| Kiểu | Horizon (s) | Mô hình | n | ADE (m) | FDE (m) | Miss |
| --- | --- | --- | --- | --- | --- | --- |
| ctrv | 1.0 | ctrv | 434 | 0.22128 | 0.35425 | 0.21198 |
| ctrv | 1.0 | cv | 434 | 0.30766 | 0.59550 | 0.64516 |
| ctrv | 1.0 | static | 434 | 0.64873 | 1.14371 | 1.00000 |
| ctrv | 2.0 | ctrv | 434 | 0.39043 | 0.74069 | 0.60369 |
| ctrv | 2.0 | cv | 434 | 0.75097 | 1.77285 | 1.00000 |
| ctrv | 2.0 | static | 434 | 1.17751 | 2.14029 | 1.00000 |
| ctrv | 3.0 | ctrv | 434 | 0.58852 | 1.19067 | 0.77189 |
| ctrv | 3.0 | cv | 434 | 1.38667 | 3.43939 | 1.00000 |
| ctrv | 3.0 | static | 434 | 1.64736 | 2.91189 | 1.00000 |
| cv | 1.0 | ctrv | 333 | 0.28582 | 0.50021 | 0.39940 |
| cv | 1.0 | cv | 333 | 0.25532 | 0.41655 | 0.25225 |
| cv | 1.0 | static | 333 | 0.65509 | 1.14839 | 1.00000 |
| cv | 2.0 | ctrv | 333 | 0.59696 | 1.28898 | 0.78679 |
| cv | 2.0 | cv | 333 | 0.47631 | 0.95662 | 0.60060 |
| cv | 2.0 | static | 333 | 1.19434 | 2.20339 | 1.00000 |
| cv | 3.0 | ctrv | 333 | 1.00823 | 2.29508 | 0.91291 |
| cv | 3.0 | cv | 333 | 0.76661 | 1.69302 | 0.80180 |
| cv | 3.0 | static | 333 | 1.71398 | 3.19247 | 1.00000 |
| random_walk | 1.0 | ctrv | 398 | 0.39907 | 0.74938 | 0.57538 |
| random_walk | 1.0 | cv | 398 | 0.45972 | 0.88900 | 0.73869 |
| random_walk | 1.0 | static | 398 | 0.70916 | 1.21720 | 0.99749 |
| random_walk | 2.0 | ctrv | 398 | 0.85594 | 1.79822 | 0.85930 |
| random_walk | 2.0 | cv | 398 | 1.02661 | 2.20351 | 0.93467 |
| random_walk | 2.0 | static | 398 | 1.21973 | 2.09991 | 0.99497 |
| random_walk | 3.0 | ctrv | 398 | 1.36576 | 2.83061 | 0.93970 |
| random_walk | 3.0 | cv | 398 | 1.67473 | 3.59960 | 0.97487 |
| random_walk | 3.0 | static | 398 | 1.62471 | 2.66355 | 0.99749 |
| walk_stop | 1.0 | ctrv | 343 | 0.29574 | 0.54755 | 0.44898 |
| walk_stop | 1.0 | cv | 343 | 0.27248 | 0.48131 | 0.37318 |
| walk_stop | 1.0 | static | 343 | 0.44181 | 0.76527 | 0.64431 |
| walk_stop | 2.0 | ctrv | 343 | 0.63343 | 1.34755 | 0.83382 |
| walk_stop | 2.0 | cv | 343 | 0.56004 | 1.18604 | 0.76385 |
| walk_stop | 2.0 | static | 343 | 0.79227 | 1.44542 | 0.76968 |
| walk_stop | 3.0 | ctrv | 343 | 1.04068 | 2.27251 | 0.97376 |
| walk_stop | 3.0 | cv | 343 | 0.93286 | 2.09989 | 0.95335 |
| walk_stop | 3.0 | static | 343 | 1.12870 | 2.08750 | 0.89213 |

Kết quả đáng chú ý:

- Với người đi đều, CV có FDE@1s **0,41655 m**, thấp hơn CTRV 0,50021 m và static 1,14839 m. CV cũng có FDE thấp nhất ở 2 và 3 s trong nhóm này.
- Với người quay đều, CTRV có FDE@2s **0,74069 m** và FDE@3s **1,19067 m**; CV tương ứng là 1,77285 và 3,43939 m. Dự đoán về lợi thế của CTRV được xác nhận trong điều kiện này.
- Với nhóm đi–dừng, CV tốt hơn ở 1–2 s. Static chỉ nhỉnh hơn CV ở 3 s: 2,08750 so với 2,09989 m. Do chưa tách pha đi và pha dừng, tôi chưa kết luận được static tốt nhất riêng lúc đứng yên.
- Với người đi ngẫu nhiên, CTRV tốt hơn ở 1–2 s nhưng static có FDE thấp hơn ở 3 s. Các mô hình chưa biết trước thời điểm người đổi hướng nên sai số tăng rõ ở horizon dài.

Người thuộc nhóm `cv` trong world vẫn rẽ khi gần tường, vì vậy nhãn này không có nghĩa vận tốc giữ nguyên suốt mọi quỹ đạo. Kết quả cũng phù hợp với việc xem CV là một baseline cần so sánh nghiêm túc. Bài đọc [Schöller và cộng sự](https://arxiv.org/abs/1903.07933) cho thấy CV có thể cạnh tranh với các mô hình phức tạp trong điều kiện đánh giá của bài. Tôi chỉ đối chiếu nhận định này, không so trực tiếp số liệu giữa hai bộ dữ liệu khác nhau.

### Hai luật dừng

Tôi so worst_case và predictive ở cả hai mức C. Worst_case dùng tốc độ người 1,6 m/s, cho khoảng cách bảo vệ 1,59 m khi C=0,1 và 2,69 m khi C=1,2. Predictive thay phần người tiến lại gần bằng dự đoán CV và bất định 3σ theo hướng người–robot.

| C (m) | Luật | n | Nguy hiểm | Dừng sót | Dừng thừa | Thiếu track |
| --- | --- | --- | --- | --- | --- | --- |
| 0.1 | predictive | 1792 | 52 | 23 | 321 | 284 |
| 0.1 | worst_case | 1792 | 52 | 22 | 341 | 284 |
| 1.2 | predictive | 1792 | 52 | 7 | 445 | 284 |
| 1.2 | worst_case | 1792 | 52 | 6 | 497 | 284 |

Mẫu số **n=1792** là số cặp người–thời điểm quan sát trên eval. Có **52 mẫu nguy hiểm**, được xác định bằng khoảng cách ground truth nhỏ hơn 0,5 m trong 2 s tiếp theo. Khi thiếu track, runner dừng bảo thủ và vẫn giữ mẫu trong thống kê. Cả hai luật có **284/1792 mẫu thiếu track, tương đương 15,85%**.

Predictive giảm dừng thừa từ **341 xuống 321** ở C=0,1 và từ **497 xuống 445** ở C=1,2. Tuy nhiên, số dừng sót tăng một mẫu ở mỗi mức C: **22→23** và **6→7**. Khi tăng C, predictive giảm dừng sót **23→7** nhưng tăng dừng thừa **321→445**. Như vậy, dự đoán về đánh đổi giữa dừng sót và dừng thừa được xác nhận; ít lần dừng hơn chưa có nghĩa an toàn hơn.

### Độ phủ một phía 3σ

| Nhóm eval | n hợp lệ | Độ phủ một phía | Độ phủ (%) | Lệch 99,87% (điểm %) |
| --- | --- | --- | --- | --- |
| cv_right | 333 | 0.97898 | 97.89790 | -1.97210 |
| cv_wrong | 1175 | 0.97191 | 97.19149 | -2.67851 |

Độ phủ được đo ở horizon **0,65 s**, theo hướng nối người–robot và chỉ trên mẫu có track. `cv_right` là người đi đều; `cv_wrong` gộp ba kiểu còn lại. Hai nhóm có độ phủ **97,89790%** và **97,19149%**, đều thấp hơn mốc Gaussian một phía **99,87%**. Nhóm sai mô hình CV còn thấp hơn nhóm đi đều khoảng 0,71 điểm phần trăm.

Kết quả này cho thấy covariance CV chưa mô tả hết sai số thực tế. Các mẫu còn tương quan theo thời gian nên tôi chỉ dùng 99,87% làm mốc tham chiếu. Độ phủ trên mẫu có track cũng chưa phản ánh toàn bộ rủi ro của các mẫu mất track.

## C · Chẩn đoán

### Dự đoán ban đầu

Dự đoán C được lưu lúc **11:28:07.459257 ngày 10/12/2026 (UTC+7)**. Tôi dự đoán CUSUM phát hiện gyro drift sớm hơn NIS cửa sổ ở cùng seed và h, nhưng có thể báo giả nhiều hơn. Tôi cũng dự đoán lidar jump dễ nhận biết qua residual thời gian. Các tiêu chí so sánh là delay, delay_censored và số báo giả mỗi phút.

### Phương pháp và kết quả tuning

Tôi sử dụng ba residual: beacon–bánh xe, gyro–bánh xe và khoảng cách timestamp LiDAR. Mức nền được tính bằng median/MAD trong 10 s đầu, tối đa 1/3 lượt chạy. Ba sàn độ phân tán được đặt lần lượt là **0,02 m/s; 0,006 rad/s; 0,002 s** để tránh chia cho giá trị quá nhỏ. Hai kênh chuyển động được lấy trung bình nhân quả 5 mẫu; đây vẫn là các lựa chọn cố định có giới hạn, chưa phải mô hình nhiễu thay đổi theo chuyển động.

CUSUM tích lũy độ lớn residual chuẩn hóa với ν=1,5. NIS cửa sổ lấy trung bình NIS/2 trên 20 mẫu để báo động, rồi dùng residual chuẩn hóa để xác định kênh lỗi. Bảng sau giữ nguyên từng cặp seed và h để so sánh:

| Seed tuning | Phương pháp | h | Chẩn đoán | Onset báo (s) | Delay (s) | Censored | Báo giả/phút | Đúng |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 8590566515130414241 | window | 4.0 | none | — | 0.00000 | False | 0.00000 | True |
| 8590566515130414241 | window | 5.0 | none | — | 0.00000 | False | 0.00000 | True |
| 8590566515130414241 | cusum | 4.0 | gyro_drift | 25.50538 | 0.00000 | False | 4.00000 | False |
| 8590566515130414241 | cusum | 5.0 | gyro_drift | 25.60538 | 0.00000 | False | 3.00000 | False |
| 17505018536201752806 | window | 4.0 | none | — | 35.00000 | True | 0.00000 | False |
| 17505018536201752806 | window | 5.0 | none | — | 35.00000 | True | 0.00000 | False |
| 17505018536201752806 | cusum | 4.0 | gyro_drift | 16.39619 | 5.19619 | False | 2.40000 | False |
| 17505018536201752806 | cusum | 5.0 | gyro_drift | 16.39619 | 5.29619 | False | 2.40000 | False |
| 8769848249221280425 | window | 4.0 | gyro_drift | 40.73241 | 15.73241 | False | 0.00000 | True |
| 8769848249221280425 | window | 5.0 | gyro_drift | 42.83241 | 17.83241 | False | 0.00000 | True |
| 8769848249221280425 | cusum | 4.0 | gyro_drift | 16.33241 | 2.93241 | False | 2.40000 | False |
| 8769848249221280425 | cusum | 5.0 | gyro_drift | 16.43241 | 3.03241 | False | 2.40000 | False |
| 7389482110584979 | window | 4.0 | gyro_drift | 27.77151 | 35.00000 | True | 0.00000 | False |
| 7389482110584979 | window | 5.0 | gyro_drift | 27.77151 | 35.00000 | True | 0.00000 | False |
| 7389482110584979 | cusum | 4.0 | gyro_drift | 13.82151 | 0.17151 | False | 4.80000 | False |
| 7389482110584979 | cusum | 5.0 | gyro_drift | 13.92151 | 0.17151 | False | 4.80000 | False |

Tóm tắt trên tuning:

| Tuning phương pháp | h | Số censored/3 lượt lỗi | Đúng/4 | Báo giả/phút TB | Loss TB |
| --- | --- | --- | --- | --- | --- |
| window | 4.0 | 2 | 2 | 0.00000 | 36.43310 |
| window | 5.0 | 2 | 2 | 0.00000 | 36.95810 |
| cusum | 4.0 | 0 | 0 | 3.40000 | 52.07503 |
| cusum | 5.0 | 0 | 0 | 3.15000 | 49.62503 |

Runner chọn **window, h=4** theo loss trung bình nhỏ nhất: **36,43310**. Công thức loss là delay + 30×(chẩn đoán sai) + 10×(số sự kiện báo giả), tính theo từng lượt. Lượt sạch có delay=0 chỉ là quy ước chấm, không phải phát hiện tức thì. Với lượt có lỗi nhưng chưa phát hiện, delay_censored=True và delay bằng thời gian còn lại đến cuối mô phỏng.

Ở seed gyro_drift tuning và h=4, CUSUM có sự kiện đúng loại sau onset với độ trễ **2,93241 s**, sớm hơn window **15,73241 s**. Tuy nhiên, chẩn đoán đầu tiên của CUSUM đã báo quá sớm lúc **16,33241 s**, nên vẫn bị chấm sai. CUSUM còn báo giả trên lượt sạch. Dự đoán báo sớm được xác nhận về sự kiện sau onset, nhưng chưa đồng nghĩa chẩn đoán đầu tiên chính xác hơn.

Với lidar jump, CUSUM có sự kiện đúng loại sau onset **0,17151 s** nhưng chẩn đoán đầu tiên vẫn sai. Window nhận nhầm thành gyro_drift. Vì vậy, dự đoán lidar jump dễ nhận diện chưa được xác nhận ở mức chẩn đoán cuối cùng của bài.

### Chẩn đoán trước reveal và kết quả eval

Tôi lưu diagnose lúc **11:35:32.846571**, commit **c158d9c**, rồi mới reveal lúc **11:35:57.972440**, cùng ngày 10/12/2026, UTC+7. Commit này chứa đúng lời giải và chẩn đoán khi chưa mở nhãn. Các lượt chạy trước đó ghi HEAD nền `4a4051f` vì code còn ở working tree; hash lời giải của lượt cuối vẫn là `ef6fb7380bed`, khớp nội dung đã commit trước reveal.

Trên eval, tôi giữ nguyên cấu hình window, h=4:

| Seed eval | Lỗi thật | Onset thật (s) | Chẩn đoán | Onset báo (s) | Đúng | Delay (s) | Censored | Báo giả/phút |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 777788707434177379 | wheel_slip | 19.53702 | none | — | False | 40.46298 | True | 0.00000 |
| 16413126701385729939 | wheel_slip | 23.11273 | none | — | False | 36.88727 | True | 0.00000 |
| 4511778106596206255 | wheel_slip | 24.73226 | none | — | False | 35.26774 | True | 0.00000 |
| 5983675640414496342 | lidar_jump | 19.72628 | gyro_drift | 27.75130 | False | 40.27372 | True | 0.00000 |

Kết quả C chưa đạt: **0/4 chẩn đoán đúng**, cả **4/4 lượt đều censored**. Ba lỗi wheel_slip bị bỏ sót; lidar_jump bị nhận nhầm thành gyro_drift. Giá trị delay lớn nhất **40,46298 s** là thời gian theo dõi còn lại của một lượt chưa phát hiện, không phải độ trễ của một lần phát hiện thành công.

NIS cửa sổ ít báo giả trên tuning nên được chọn, nhưng khả năng phát hiện wheel_slip và lidar_jump chưa tốt. Một khả năng là EKF hấp thụ một phần sai lệch hoặc NIS tăng chưa đủ lâu để vượt ngưỡng trung bình cửa sổ. Đây là giải thích về cơ chế, chưa phải kết luận đã kiểm chứng bằng thí nghiệm riêng. Tôi giữ nguyên lời giải sau reveal. Nếu cải tiến tiếp, cần kiểm tra nhiễu theo trạng thái chuyển động và đánh giá trên bộ eval mới chưa mở nhãn.

## Giới hạn và tái lập

### Giới hạn

- Bài chạy trong world 2D với beacon cố định, chưa bao gồm đầy đủ sai hiệu chuẩn, nhiễu thực tế và động lực học robot thật. Hai luật dừng là mô hình rút gọn phục vụ lab.
- Chỉ có 4 seed eval; các cửa sổ chồng lấn và mẫu tương quan theo thời gian. Tỷ lệ nhất quán và độ phủ chưa phải bảo đảm cho các môi trường khác.
- Offset được xem là hằng trong 18 s đầu. Các lỗi trôi hoặc nhảy thời gian xuất hiện về sau có thể làm chẩn đoán nhầm kênh.
- Sai số quỹ đạo B chỉ tính trên mẫu có track. Tôi báo thêm mẫu thiếu track trong bảng luật dừng để tránh bỏ qua phần dữ liệu này.

### Các chỉ số tổng hợp

Bảng dưới dùng đúng cách tổng hợp của verifier: lấy sai số, delay và báo giả lớn nhất trên eval; lấy các tỷ lệ nhất quán, HOTA và IDF1 thấp nhất; độ đúng chẩn đoán tính trên cả 4 seed. Riêng FDE là giá trị lớn nhất giữa các seed của FDE CV đã được trung bình đều theo nhóm chuyển động × horizon trong từng seed. Cách gộp này khác bảng B ở trên, vốn tính theo số quỹ đạo n.

| Metric tổng hợp eval | Giá trị |
| --- | --- |
| ate | 0.07519 |
| nees_in_band | 0.30923 |
| nis_in_band | 0.93099 |
| fde | 1.77123 |
| HOTA | 0.26591 |
| IDF1 | 0.32916 |
| diagnosis_accuracy | 0.00000 |
| detection_delay | 40.46298 |
| false_alarms_per_min | 0.00000 |

ATE và FDE có đơn vị mét, detection_delay có đơn vị giây, false_alarms_per_min là số sự kiện/phút; các chỉ số còn lại là tỷ lệ hoặc điểm không có đơn vị. Kết quả A và B đạt các ngưỡng tự kiểm của lab. C còn hai WARN về độ đúng và thời gian phát hiện.

### Bonus

Tôi hoàn thành ba hàm bonus và kiểm tra độc lập với pipeline A–C:

- **ci_heading:** hai heading 179° và −179°, cùng phương sai 0,04 rad², cho heading −π rad và phương sai vẫn là 0,04 rad². CI giữ mức bất định khi tương quan chéo chưa biết.
- **retrodict:** với x_cũ=[0,1], P_cũ=diag(0.5,0.2), F=[[1,1],[0,1]], Q=0.01I, z=0.2, H=[1,0], R=0.1, kết quả hiện tại là x=[1.166667,1.000000], P=[[0.293333,0.200000],[0.200000,0.210000]]. Test đối chiếu với cập nhật ở quá khứ rồi replay, dung sai 1e-10. Điều kiện áp dụng là F khả nghịch và P−Q xác định không âm.
- **cusum_delay:** cùng nhiễu Gaussian chuẩn, seed=4, lỗi bắt đầu ở 10 s, lấy mẫu 10 Hz trong 120 s. Các dốc 0.01/0.03/0.1 cho delay **2,8/2,8/2,4 s**. Ví dụ này tái lập được và dốc mạnh nhất báo sớm hơn dốc nhỏ nhất. Đây chỉ là một seed; hàm lấy mẫu báo động đầu tiên từ onset trở đi, chưa loại ảnh hưởng của trạng thái CUSUM tích lũy trước onset.

CI và retrodiction chưa được tích hợp vào A–C, nên tôi không dùng kết quả bonus để giải thích mức cải thiện của pipeline chính. Bài này không thực hiện nhánh AV và Data-VF.

### Lệnh và kết quả kiểm tra

Từ thư mục `src/robot/`, tôi sử dụng:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest -q tests
.\.venv\Scripts\python.exe -X utf8 verify.py --mssv 2A202603999 --rerun
```

Lượt `all` tạo A–C và diagnose, sau đó tôi commit rồi mới reveal. Nhật ký giữ cả lượt lỗi mã hóa đầu ra Windows xảy ra sau khi A đã ghi thành công. Tôi chạy lại `all` bằng `-X utf8`, giữ nguyên runner và toàn bộ lịch sử chạy.

Kết quả kiểm tra: **56 test PASS, 1 SKIP**. Test bị bỏ qua cần nguồn metric Track 4 bên ngoài qua biến TRACK4_SIM; cả ba test bonus đều đã chạy. Verifier kiểm tra **54/54 mục PASS**, gồm chạy lại A–C với dung sai 1e-4 và chạy lại diagnose. Hai cảnh báo hiệu năng còn lại:

```text
[WARN] Ngưỡng diagnosis_accuracy — 0.00000 / ≥ 0.4
[WARN] Ngưỡng detection_delay — 40.46298 / ≤ 19.477
```

Như vậy, bài tái lập được và đúng quy trình lưu chẩn đoán, nhưng phần phát hiện lỗi C còn hạn chế như đã phân tích ở trên.
