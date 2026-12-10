# Báo cáo Day 24 · Robot

- Họ tên: **Lê Khánh Cường**; MSSV: **2A202603999**; lớp **K5 L4 Track 4**.
- Môi trường: Python 3.11.4, NumPy 2.1.3; mô phỏng NumPy 2D, đơn vị m/s/rad.
- Commit chứa lời giải và chẩn đoán trước reveal: `c158d9ccef758a83c4dc919366ea0ace4a4103aa`. Fingerprint solution: `ef6fb7380bed`.
- Hiện vật: [JSON](../../src/robot/results.json), [A.csv](../../src/robot/results/A.csv), [B.csv](../../src/robot/results/B.csv), [C.csv](../../src/robot/results/C.csv), [runs.csv](../../src/robot/results/runs.csv).
- Dùng 4 seed tuning và 4 seed eval sinh từ MSSV; cấu hình được runner chọn trên tuning. Không dùng nhãn eval để điều chỉnh code sau reveal.
- Có dùng Codex để đọc yêu cầu, hỗ trợ viết TODO/bonus, chạy kiểm tra và tổng hợp báo cáo. Người nộp cần tự kiểm tra, hiểu lời giải và tuân thủ phạm vi dùng AI do Key Coach công bố.
- Các lượt mô phỏng ghi HEAD nền `4a4051f` trong nhật ký khi code còn ở working tree; fingerprint của lượt cuối là `ef6fb7380bed`. Commit trước reveal ở trên lưu chính xác code này và diagnose; verifier đối chiếu nội dung commit, không chỉ tên commit.

## A · Offset thời gian

Dự đoán ghi lúc **2026-12-10T11:28:06.950121+07:00** (UTC+7), trước lần chạy đầu trong `runs.csv`:

> Khi offset LiDAR tăng từ 0 đến 200 ms, bù thời gian bằng NIS sẽ giảm ATE và cải thiện tỷ lệ NIS/NEES trong dải so với nearest hoặc nội suy không bù, đặc biệt ở đoạn robot quay; gyro giảm nhiễu hướng nhưng nhạy với drift.

EKF dự báo Euler với Jacobian trạng thái và nhiễu gia số; beacon range–bearing cập nhật Joseph, wrap innovation góc. Gyro được tích phân hình thang; trọng số của các mẫu dùng chung được cộng trước khi bình phương để truyền phương sai. Offset được quét 0–200 ms, bước 10 ms, tối thiểu hóa NIS trung bình trên số đo và odometry trước 18 s, không đọc truth.

Runner chọn `{'mode': 'compensated', 'use_gyro': False}` theo **ATE trung bình tuning**. Bảng sau là trung bình đều theo hàng seed × offset của từng cấu hình và split; các tỷ lệ không phải NIS/NEES trung bình.

| Split | Mode | Gyro | n hàng | ATE (m) | NIS trong dải | NEES trong dải |
| --- | --- | --- | --- | --- | --- | --- |
| eval | compensated | False | 20 | 0.03970 | 0.94052 | 0.63399 |
| tuning | compensated | False | 20 | 0.03003 | 0.94532 | 0.77376 |
| tuning | compensated | True | 20 | 0.03631 | 0.86580 | 0.60911 |
| tuning | interpolated | False | 20 | 0.06276 | 0.93416 | 0.32864 |
| tuning | interpolated | True | 20 | 0.06973 | 0.81896 | 0.22947 |
| tuning | nearest | False | 20 | 0.06202 | 0.93286 | 0.33392 |
| tuning | nearest | True | 20 | 0.06895 | 0.81902 | 0.23259 |

| Eval offset (s) | n seed | ATE trung bình (m) | ATE lớn nhất (m) | Offset ước lượng TB (s) |
| --- | --- | --- | --- | --- |
| 0.0 | 4 | 0.03837 | 0.06324 | 0.00750 |
| 0.05 | 4 | 0.04085 | 0.07519 | 0.04750 |
| 0.1 | 4 | 0.04085 | 0.07519 | 0.09750 |
| 0.15 | 4 | 0.04085 | 0.07519 | 0.14750 |
| 0.2 | 4 | 0.03760 | 0.07519 | 0.18750 |

Minh họa từ hàng eval seed `777788707434177379`, offset Δt = 0.10 s trong A.csv: ATE = 0.02534 m, offset ước lượng = 0.090 s. Giả sử v = 0,5 m/s, ω = 0,4 rad/s, r = 3 m: **vΔt = 0,05 m**, **ωΔt·r = 0,12 m**. Đây là phép xấp xỉ hình học, không phải hai metric đo được. Thành phần quay lớn hơn trong ví dụ này; CSV tổng hợp cả lượt chạy nên không chứng minh riêng sai số ở đoạn quay.

Đối chiếu dự đoán: dùng các hàng compensated so với nearest/interpolated trên tuning trong bảng trên để đánh giá tác dụng bù offset; gyro không được mặc định tốt hơn khi có drift. Chênh lệch giữa nội suy và nearest nhỏ khi chu kỳ odometry chỉ 20 ms; bù offset 100–200 ms có thể quan trọng hơn. Không ngoại suy kết luận từ một seed sang mọi loại lỗi.

Với cùng use_gyro=False trên tuning, ATE trung bình nearest/interpolated/compensated lần lượt 0.06202/0.06276/0.03003 m. Bù offset ủng hộ dự đoán giảm ATE trong điều kiện này.

## B · Quỹ đạo và quyết định

Dự đoán ghi lúc **2026-12-10T11:28:07.197272+07:00** (UTC+7), trước lần chạy đầu trong `runs.csv`:

> CV dự kiến có FDE thấp trên người đi đều ở horizon 1 s, CTRV có lợi khi quay đều ở 2–3 s, đứng yên có lợi lúc dừng. Luật predictive giảm dừng thừa nhưng có thể tăng dừng sót và độ phủ 3 sigma giảm khi CV sai; tăng C từ 0.1 lên 1.2 m sẽ tăng can thiệp.

Runner chọn sigma_a = **2.0 m/s²** theo trung bình FDE của CV trên tuning. Cấu hình này cố định khi chạy eval. Bảng ADE/FDE dưới đây gộp eval theo **số quỹ đạo hợp lệ n**, miss là tỷ lệ FDE > 0,5 m; không đưa mẫu thiếu track vào sai số quỹ đạo.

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

CV chỉ ngoại suy vận tốc hiện tại; CTRV dùng hồi quy góc vận tốc đã unwrap trên 1 s gần nhất, loại mẫu gần đứng yên; static giữ nguyên vị trí. Vì người đi đều vẫn rẽ gần tường, nhãn `cv` không đồng nghĩa vận tốc bất biến trên mọi horizon. Với người đi–dừng và ngẫu nhiên, không mô hình nào biết trước thời điểm đổi ý.

| Kiểu eval | Horizon (s) | FDE thấp nhất | FDE (m) | CV trừ tốt nhất (m) |
| --- | --- | --- | --- | --- |
| cv | 1.0 | cv | 0.41655 | 0.00000 |
| cv | 2.0 | cv | 0.95662 | 0.00000 |
| cv | 3.0 | cv | 1.69302 | 0.00000 |
| ctrv | 1.0 | ctrv | 0.35425 | 0.24126 |
| ctrv | 2.0 | ctrv | 0.74069 | 1.03216 |
| ctrv | 3.0 | ctrv | 1.19067 | 2.24872 |
| walk_stop | 1.0 | cv | 0.48131 | 0.00000 |
| walk_stop | 2.0 | cv | 1.18604 | 0.00000 |
| walk_stop | 3.0 | static | 2.08750 | 0.01239 |
| random_walk | 1.0 | ctrv | 0.74938 | 0.13962 |
| random_walk | 2.0 | ctrv | 1.79822 | 0.40528 |
| random_walk | 3.0 | static | 2.66355 | 0.93604 |

Bảng mô hình thắng theo FDE là đánh giá sau khi chốt cấu hình, không dùng để thay predictor trên eval. Nó kiểm tra cụ thể dự đoán ban đầu: nếu static thắng ở nhóm walk_stop, điều đó chỉ đúng cho trung bình nhóm có cả pha đi lẫn dừng, không chứng minh static tốt nhất ở mọi pha.

Cụ thể, dự đoán CV phù hợp người đi đều được ủng hộ: FDE@1s 0,41655 m, thấp hơn CTRV 0,50021 m và static 1,14839 m. Với người quay đều, CTRV thắng ở 2/3 s (0,74069/1,19067 m so với CV 1,77285/3,43939 m). Static chỉ nhỉnh hơn CV ở walk_stop@3s (2,08750 so với 2,09989 m); chưa tách pha đứng yên nên không đủ bằng chứng xác nhận giả thuyết riêng lúc dừng.

Bài đọc [Schöller và cộng sự, What the Constant Velocity Model Can Teach Us About Pedestrian Motion Prediction](https://arxiv.org/abs/1903.07933) cho thấy CV là baseline mạnh trong các đánh giá của bài và cảnh báo vấn đề khái quát hóa. Điều đó không bảo đảm CV thắng trong world có quay đều và đi–dừng này. So sánh cần cùng horizon, tập mẫu và metric; không so trực tiếp con số của lab với benchmark khác.

| C (m) | Luật | n | Nguy hiểm | Dừng sót | Dừng thừa | Thiếu track |
| --- | --- | --- | --- | --- | --- | --- |
| 0.1 | predictive | 1792 | 52 | 23 | 321 | 284 |
| 0.1 | worst_case | 1792 | 52 | 22 | 341 | 284 |
| 1.2 | predictive | 1792 | 52 | 7 | 445 | 284 |
| 1.2 | worst_case | 1792 | 52 | 6 | 497 | 284 |

Mẫu số n là tổng cặp người–thời điểm quan sát; nguy hiểm là khoảng cách ground truth nhỏ hơn 0,5 m trong 2 s. Khi thiếu track, runner dừng bảo thủ và vẫn tính mẫu vào n, dừng thừa và nguy hiểm. Do đó không được giải thích dừng sót thấp là tracker luôn quan sát đủ. Luật worst_case dùng v_h = 1,6 m/s, cho khoảng bảo vệ 1,59 m ở C=0,1 và 2,69 m ở C=1,2; predictive thay phần người tiếp cận bằng CV và bất định theo hướng. Tăng C thêm 1,1 m mở rộng vùng dừng, thường đổi ít dừng sót lấy nhiều dừng thừa; 3σ từ covariance không bao hàm toàn bộ sai mô hình.

Trên eval cố định, predictive giảm dừng thừa 341→321 ở C=0,1 và 497→445 ở C=1,2, nhưng tăng dừng sót một mẫu ở mỗi mức C (22→23 và 6→7). Cả hai luật có 284/1792 mẫu thiếu track (15,85%). Khi tăng C, predictive giảm dừng sót 23→7 nhưng tăng dừng thừa 321→445. Đây là đánh đổi đo được, không nên kết luận predictive an toàn hơn chỉ vì ít can thiệp.

| Nhóm eval | n hợp lệ | Độ phủ một phía | Độ phủ (%) | Lệch 99,87% (điểm %) |
| --- | --- | --- | --- | --- |
| cv_right | 333 | 0.97898 | 97.89790 | -1.97210 |
| cv_wrong | 1175 | 0.97191 | 97.19149 | -2.67851 |

Độ phủ đo ở horizon 0,65 s theo hướng nối người–robot, chỉ trên mẫu có track. Nhóm cv_wrong gộp CTRV, walk_stop và random_walk. So với 99,87% chỉ có ý nghĩa tham chiếu Gaussian một phía; mẫu tương quan theo thời gian và sai mô hình khiến đây không phải bảo đảm xác suất an toàn. Đối chiếu dự đoán B bằng FDE từng nhóm và số dừng sót/thừa thực tế, không suy chất lượng quyết định chỉ từ ADE.

## C · Chẩn đoán

Dự đoán ghi lúc **2026-12-10T11:28:07.459257+07:00** (UTC+7), trước lần chạy đầu trong `runs.csv`:

> Trên cùng seed tuning và ngưỡng h, CUSUM dự kiến phát hiện gyro drift tích lũy sớm hơn NIS cửa sổ nhưng có nguy cơ báo giả; lidar jump là thay đổi đột ngột dễ nhận diện qua residual thời gian. So delay, delay_censored và false_alarms_per_min trước khi chốt phương pháp.

Residual gồm beacon–bánh xe, gyro–bánh xe và khoảng cách timestamp LiDAR. Chẩn đoán ước lượng nền bằng median/MAD trong 10 s đầu (không quá 1/3 lượt); có sàn nhiễu vật lý 0,02 m/s, 0,006 rad/s, 0,002 s và trung bình nhân quả 5 mẫu cho hai kênh chuyển động. CUSUM tích lũy độ lớn residual chuẩn hóa với ν=1,5; NIS cửa sổ lấy trung bình NIS/2 trên 20 mẫu và định vị lỗi qua residual. Các thay đổi này được kiểm tra trên tuning trước khi chốt, không dựa vào nhãn eval.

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

Runner chọn **{'method': 'window', 'h': 4.0}** theo loss tuning = delay + 30×(chẩn đoán sai) + 10×(số sự kiện báo giả). Khi cùng seed và h, đọc từng cặp window/cusum ở bảng trên. Delay của lượt censored là thời gian còn lại đến hết mô phỏng, không phải một lần phát hiện thành công. Lượt sạch có delay=0 không có nghĩa phát hiện tức thì.

Diagnose lúc **2026-12-10T11:35:32.846571+07:00**; commit **`c158d9ccef758a83c4dc919366ea0ace4a4103aa`** chứa đúng solution và diagnose chưa reveal; reveal lúc **2026-12-10T11:35:57.972440+07:00**. Bảng sau chỉ dùng cấu hình đã chốt trên eval:

| Seed eval | Lỗi thật | Onset thật (s) | Chẩn đoán | Onset báo (s) | Đúng | Delay (s) | Censored | Báo giả/phút |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 777788707434177379 | wheel_slip | 19.53702 | none | — | False | 40.46298 | True | 0.00000 |
| 16413126701385729939 | wheel_slip | 23.11273 | none | — | False | 36.88727 | True | 0.00000 |
| 4511778106596206255 | wheel_slip | 24.73226 | none | — | False | 35.26774 | True | 0.00000 |
| 5983675640414496342 | lidar_jump | 19.72628 | gyro_drift | 27.75130 | False | 40.27372 | True | 0.00000 |

Dự đoán về đánh đổi được kiểm tra bằng bảng tuning: CUSUM có thể bắt residual tích lũy sớm hơn nhưng nhạy với nhiễu và các đoạn quay; NIS cửa sổ có thể bỏ sót wheel slip hoặc lidar jump nếu EKF hấp thụ sai lệch hoặc NIS chỉ tăng ngắn. Một sự kiện cùng loại xuất hiện sau lỗi thật vẫn có thể cho detected=True trong khi chẩn đoán đầu tiên sai hoặc quá sớm; phải đọc correct cùng delay_censored, không chỉ delay. Không sửa code sau reveal để cải thiện bảng eval.

Kết luận thực nghiệm C: ở seed gyro_drift tuning và h=4, CUSUM có sự kiện đúng loại sau onset trễ 2,93241 s so với window 15,73241 s, nhưng chẩn đoán đầu của CUSUM đã báo quá sớm lúc 16,33241 s nên correct=False. CUSUM còn báo giả trên lượt sạch. Vì vậy dự đoán báo nhanh được ủng hộ về sự kiện hậu onset, không được hiểu là chẩn đoán đầu chính xác hơn. Nhận định lidar jump dễ nhận diện không thành công với cấu hình window đã chọn: seed tuning jump bị nhận là gyro_drift, dù CUSUM có sự kiện lidar_jump sau onset 0,17151 s. Trên eval, window bỏ sót cả 3 wheel_slip, nhận sai lidar_jump thành gyro_drift: **độ đúng 0/4; censored 4/4; delay lớn nhất 40,46298 s**. Không có báo giả trước onset không có nghĩa bộ chẩn đoán tốt. Hướng nghiên cứu tiếp theo là kiểm soát nhiễu phụ thuộc chuyển động và xác nhận tín hiệu liên tục, cần một tập eval mới chưa mở nhãn trước khi đánh giá cải tiến.

| Tuning phương pháp | h | Số censored/3 lượt lỗi | Đúng/4 | Báo giả/phút TB | Loss TB |
| --- | --- | --- | --- | --- | --- |
| window | 4.0 | 2 | 2 | 0.00000 | 36.43310 |
| window | 5.0 | 2 | 2 | 0.00000 | 36.95810 |
| cusum | 4.0 | 0 | 0 | 3.40000 | 52.07503 |
| cusum | 5.0 | 0 | 0 | 3.15000 | 49.62503 |

## Giới hạn và tái lập

1. World mô phỏng 2D với beacon cố định và Gaussian; chưa bao gồm nhiễu lệch phân bố, hiệu chuẩn không gian sai hay động lực học robot thật. Các luật dừng rút gọn không phải chứng nhận an toàn.
2. Chỉ 4 seed eval, các cửa sổ chồng lấn và mẫu tương quan; tỷ lệ nhất quán/độ phủ không phải kiểm định độc lập hay bảo đảm tổng quát. Sai mô hình chuyển động không được biểu diễn hết trong covariance CV.
3. Offset được coi là hằng trong 18 s đầu. Drift/jump về sau và nhiễu odometry khi rẽ có thể gây nhầm cảm biến; sàn MAD và lựa chọn cửa sổ không thích nghi mọi môi trường.
4. B đánh giá quỹ đạo trên mẫu có track; bảng luật dừng mới giữ mẫu thiếu track. Metric tổng hợp verifier dùng trường hợp xấu nhất trên eval, khác trung bình mô tả ở A/B.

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

### Bonus có bằng chứng

Lời giải nằm trong [robot_lab/solution.py](../../src/robot/robot_lab/solution.py). `nis_statistic`/`nees_statistic` dùng giải hệ tuyến tính với toàn bộ covariance; `gate_and_associate` thêm dummy riêng và chi phí đủ lớn để ưu tiên số cặp hợp lệ trước tổng chi phí. `innovation_whiteness` trừ trung bình từng kênh, chuẩn hóa tự tương quan và báo fail khi ít nhất 4 lag vượt ±1,96/√N. Các thân hàm nằm trọn trong khối TODO/BONUS; giữ nguyên mã chấm, mô phỏng và chữ ký hàm.

- `ci_heading`: hai heading 179° và −179°, cùng phương sai 0,04 rad², cho -3.14159265 rad và phương sai 0.04000 rad². CI giữ mức bất định khi tương quan chưa biết; không thu nhỏ như giả định độc lập.
- `retrodict`: với x_cũ=[0,1], P_cũ=diag(0,5;0,2), F=[[1,1],[0,1]], Q=0,01I, z=0,2, H=[1,0], R=0,1, trạng thái hiện tại sau cập nhật là [1.1666666666666667, 1.0], covariance [[0.2933333333333334, 0.2], [0.2, 0.21000000000000002]]. Unit test đối chiếu với cập nhật quá khứ rồi replay, dung sai 1e-10; cần F khả nghịch và P−Q PSD.
- `cusum_delay`: seed=4, cùng chuỗi nhiễu Gaussian chuẩn, lỗi bắt đầu 10 s, 10 Hz trong 120 s; slopes=[0.01, 0.03, 0.1] cho delay=[2.8000000000000007, 2.8000000000000007, 2.4000000000000004] s. Kết quả tái lập và dốc mạnh nhất báo sớm hơn dốc nhỏ nhất trong ví dụ. Đây là một seed minh họa; báo giả có thể xảy ra trước onset, không khẳng định delay giảm nghiêm ngặt ở mọi dốc hoặc seed.
- Các bonus chỉ được kiểm tra độc lập; runner A–C không tự động tích hợp CI hay retrodiction vào pipeline. Không làm nhánh AV hoặc Data-VF trong bài này.

### Lệnh tái lập

Chạy từ `src/robot/`, giữ nguyên lịch sử chẩn đoán và các dự đoán đã ghi:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest -q tests
.\.venv\Scripts\python.exe -X utf8 verify.py --mssv 2A202603999 --rerun
```

Lượt `all` trước reveal sinh lại A–C và diagnose; sau đó commit rồi mới reveal theo CHECKPOINTS.md. Không xóa nhật ký để chạy lại quy trình. Để kiểm tái lập trên hồ sơ đã nộp, dùng verifier ở trên; không cần và không được tạo lại chẩn đoán sau reveal.

Nhật ký giữ cả lượt `all` lỗi mã hóa đầu ra Windows sau khi A đã ghi thành công; đã khắc phục bằng `-X utf8` rồi chạy lại đúng lệnh. Không sửa runner hoặc xóa lượt lỗi. Trước chạy thí nghiệm đã có 56 test PASS, 1 SKIP; phần SKIP cần TRACK4_SIM bên ngoài để đối chiếu metric gốc, không phải bonus chưa làm.

### Kết quả verifier cuối

```text
[WARN] Ngưỡng diagnosis_accuracy — 0.00000 / ≥ 0.4
[WARN] Ngưỡng detection_delay — 40.46298 / ≤ 19.477
[PASS] pytest TODO; bonus được skip — 56 passed, 1 skipped in 7.09s
[PASS] Chạy lại TN A, dung sai 0.0001
[PASS] Chạy lại TN B, dung sai 0.0001
[PASS] Chạy lại TN C, dung sai 0.0001
[PASS] Chạy lại diagnose không dùng ground truth
54/54 mục PASS
```

WARN được giữ nguyên để báo giới hạn hiệu năng; không sửa JSON/CSV để làm đẹp số. Các tỷ lệ trong báo cáo mô tả dữ liệu thực tế, không cam kết điểm chấm thủ công.
