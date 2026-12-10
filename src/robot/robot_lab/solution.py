"""Lời giải hợp nhất cảm biến và dự đoán trong mô phỏng 2D.

Đơn vị: mét, giây, radian. Mỗi thân hàm trong khối TODO được thay bằng
``NotImplementedError`` khi tạo bản học viên; các hàm vẫn nhập được độc lập.
"""
from __future__ import annotations

import numpy as np

from .world import hungarian_numpy, odom_cov, wrap

__all__ = [
    "ekf_predict", "beacon_update", "nis_statistic", "nees_statistic", "fuse_gyro",
    "interpolate_pose", "estimate_time_offset", "gate_and_associate", "predict_cv",
    "estimate_turn_rate", "predict_ctrv", "predict_static", "prediction_metrics",
    "innovation_whiteness", "cusum", "diagnose", "ci_heading", "retrodict", "cusum_delay",
]


def ekf_predict(x, P, ds, dtheta, cov=None):
    """Dự đoán pose Euler: tịnh tiến theo hướng đầu bước, sau đó quay.

    ``cov`` là hiệp phương sai 2×2 của (Δs, Δθ); mặc định dùng mô hình
    phương sai tăng theo quãng đường và góc quay trong ``world.odom_cov``.
    Trả pose và hiệp phương sai mới, không thay đổi đầu vào.
    """
    # BEGIN TODO 1
    x, P = np.asarray(x, float), np.asarray(P, float)
    c, s = np.cos(x[2]), np.sin(x[2])
    F = np.array([[1., 0., -ds*s], [0., 1., ds*c], [0., 0., 1.]])
    G = np.array([[c, 0.], [s, 0.], [0., 1.]])
    Q = odom_cov(ds, dtheta) if cov is None else np.asarray(cov, float)
    result = x + np.array([ds*c, ds*s, dtheta])
    result[2] = wrap(result[2])
    covariance = F @ P @ F.T + G @ Q @ G.T
    return result, (covariance + covariance.T)/2
    # END TODO 1


def beacon_update(x, P, z, beacon, R):
    """Cập nhật range–bearing tới beacon, wrap innovation và dùng dạng Joseph.

    Trả ``(x_mới, P_mới, innovation, S)``; không thực hiện gating để NIS
    còn phản ánh cả các innovation lớn. Beacon trùng pose không có bearing.
    """
    # BEGIN TODO 2
    x, P, R = np.asarray(x, float), np.asarray(P, float), np.asarray(R, float)
    dx, dy = np.asarray(beacon, float) - x[:2]
    q = dx*dx + dy*dy
    if q <= 1e-20:
        raise ValueError("Beacon trùng pose: bearing không xác định")
    r = np.sqrt(q)
    H = np.array([[-dx/r, -dy/r, 0.], [dy/q, -dx/q, -1.]])
    innovation = np.asarray(z, float) - [r, wrap(np.arctan2(dy, dx)-x[2])]
    innovation[1] = wrap(innovation[1])
    S = H @ P @ H.T + R
    K = np.linalg.solve(S, H @ P).T
    result = x + K @ innovation
    result[2] = wrap(result[2])
    A = np.eye(3) - K @ H
    covariance = A @ P @ A.T + K @ R @ K.T
    return result, (covariance + covariance.T)/2, innovation, S
    # END TODO 2


def nis_statistic(nu, S):
    """Tính νᵀS⁻¹ν; bearing của innovation đã được wrap ở bước cập nhật."""
    # BEGIN TODO 2
    nu = np.asarray(nu, float)
    return float(nu @ np.linalg.solve(S, nu))
    # END TODO 2


def nees_statistic(error, P):
    """Tính NEES pose ba chiều sau khi đưa sai số hướng về [−π, π)."""
    # BEGIN TODO 2
    error = np.array(error, dtype=float, copy=True)
    error[2] = wrap(error[2])
    return float(error @ np.linalg.solve(P, error))
    # END TODO 2


def fuse_gyro(odom, gyro, use_gyro=True):
    """Giữ Δs bánh xe, tích phân gyro nội suy trên mỗi khoảng [t−dt, t].

    Tích phân hình thang dùng các mẫu ở trong khoảng và hai đầu nội suy.
    Phương sai được truyền qua trọng số của chính các mẫu gyro độc lập,
    kể cả khi hai đầu dùng chung một mẫu. ``use_gyro=False`` sao chép odometry.
    """
    # BEGIN TODO 3
    output = [{**o, 'cov': np.array(o['cov'], float, copy=True)} for o in odom]
    if not use_gyro:
        return output
    times, rates = np.asarray(gyro['t']), np.asarray(gyro['rate'])
    variances = np.broadcast_to(np.asarray(gyro['variance'], float), rates.shape)
    for o in output:
        start, end = o['t']-o['dt'], o['t']
        knots = np.r_[start, times[(times > start) & (times < end)], end]
        widths = np.diff(knots)
        trapezoid = np.r_[widths[0]/2, (widths[:-1]+widths[1:])/2, widths[-1]/2]
        # Aggregate interpolation weights before squaring: shared samples correlate.
        right = np.clip(np.searchsorted(times, knots, side='right'), 1, len(times)-1)
        left = right-1
        alpha = np.clip((knots-times[left])/(times[right]-times[left]), 0., 1.)
        weights = np.zeros(len(times))
        np.add.at(weights, left, trapezoid*(1-alpha))
        np.add.at(weights, right, trapezoid*alpha)
        o['dtheta'] = float(weights @ rates)
        o['cov'][0, 1] = o['cov'][1, 0] = 0.
        o['cov'][1, 1] = float(weights**2 @ variances)
    return output
    # END TODO 3


def interpolate_pose(times, poses, t, nearest=False):
    """Nội suy vị trí tuyến tính, hướng theo cung ngắn; kẹp ngoài miền.

    ``nearest=True`` chọn mẫu gần nhất; khi bằng nhau chọn mẫu trước.
    """
    # BEGIN TODO 4
    times, poses = np.asarray(times, float), np.asarray(poses, float)
    if t <= times[0]:
        return poses[0].copy()
    if t >= times[-1]:
        return poses[-1].copy()
    j = int(np.searchsorted(times, t))
    a = (t-times[j-1])/(times[j]-times[j-1])
    if nearest:
        return poses[j-1 if a <= .5 else j].copy()
    result = (1-a)*poses[j-1] + a*poses[j]
    result[2] = wrap(poses[j-1, 2]+a*wrap(poses[j, 2]-poses[j-1, 2]))
    return result
    # END TODO 4


def estimate_time_offset(data, taus=None):
    """Quét τ từ 0 đến 200 ms, trừ τ khỏi timestamp LiDAR và chấm NIS.

    Chỉ dùng odometry, beacon đã biết và số đo trước giây 18 của lượt 60 s,
    trước cửa sổ lỗi giữa lượt chạy và gồm lượt rẽ đầu để nhận dạng offset.
    Mỗi ứng viên chạy lại EKF tại thời điểm scan,
    chọn NIS trung bình nhỏ nhất (không gating). NIS/dof gần 1 dùng để
    kiểm nhất quán; chọn theo khoảng cách tới 1 có thể chọn sai offset khi
    nhiễu hữu hạn làm mọi ứng viên có NIS/dof dưới 1. Khác cách chọn
    «bản đồ sắc nét nhất» của ``time_offset.py`` đếm ô bị chiếm, cách này
    cần beacon và mô hình hiệp phương sai nhưng không cần dựng bản đồ.
    Không đọc ground truth, nhãn lỗi hoặc offset ẩn.
    """
    # BEGIN TODO 4
    taus = np.linspace(0., .2, 21) if taus is None else np.asarray(taus, float)
    odom = [o for o in data['odom'] if o['t'] <= 18.]
    if not len(taus) or not odom:
        raise ValueError("Thiếu ứng viên offset hoặc odometry")
    scores = []
    for tau in taus:
        scans = sorted([(s['t']-tau, s) for s in data['scans']
                        if 0. <= s['t']-tau <= min(18., odom[-1]['t'])], key=lambda p: p[0])
        x, P = data['initial_pose'].copy(), data['initial_cov'].copy()
        total, count, j = 0., 0, 0
        for o in odom:
            cursor = o['t']-o['dt']
            while j < len(scans) and scans[j][0] <= o['t']+1e-10:
                st, scan = scans[j]
                fraction = max(0., (st-cursor)/o['dt'])
                if fraction:
                    x, P = ekf_predict(x, P, o['ds']*fraction, o['dtheta']*fraction, o['cov']*fraction)
                cursor = st
                for bid, z in zip(scan['beacon_ids'], scan['z']):
                    x, P, nu, S = beacon_update(x, P, z, data['beacons'][int(bid)], scan['R'])
                    total += nis_statistic(nu, S)
                    count += 1
                j += 1
            fraction = max(0., (o['t']-cursor)/o['dt'])
            if fraction:
                x, P = ekf_predict(x, P, o['ds']*fraction, o['dtheta']*fraction, o['cov']*fraction)
        scores.append(total/count if count else float('inf'))
    return float(taus[int(np.argmin(scores))])
    # END TODO 4


def gate_and_associate(cost, gate=9.21):
    """Ghép track–detection bằng chi bình phương rồi Hungarian.

    ``cost`` là NIS; chỉ giá trị hữu hạn, không âm và ≤ ``gate`` được ghép.
    Dummy riêng cho mỗi hàng giúp tối đa số cặp hợp lệ trước khi giảm chi phí.
    Trả danh sách cặp chỉ số và hai danh sách chưa ghép, kể cả ma trận rỗng.
    """
    # BEGIN TODO 5
    cost = np.asarray(cost, float)
    n, m = cost.shape
    valid = np.isfinite(cost) & (cost >= 0.) & (cost <= gate)
    penalty = (n+1)*(max(float(gate), 0.)+1.)
    augmented = np.full((n, m+n), penalty*(n+2))
    augmented[:, :m] = np.where(valid, cost, penalty*(n+2))
    if n:
        augmented[np.arange(n), m+np.arange(n)] = penalty
    rows, cols = hungarian_numpy(augmented)
    pairs = [(int(i), int(j)) for i, j in zip(rows, cols) if j < m and valid[i, j]]
    used_rows, used_cols = {i for i, _ in pairs}, {j for _, j in pairs}
    return pairs, [i for i in range(n) if i not in used_rows], [j for j in range(m) if j not in used_cols]
    # END TODO 5


def predict_cv(x4, times):
    """Dự đoán vị trí với trạng thái [x, y, vx, vy] và horizon tính bằng giây."""
    # BEGIN TODO 6
    x4 = np.asarray(x4, float)
    return x4[:2] + np.asarray(times, float)[:, None]*x4[2:]
    # END TODO 6


def estimate_turn_rate(history):
    """Ước lượng ω bằng hồi quy góc vận tốc đã unwrap của lịch sử track.

    Bỏ các mẫu đứng yên vì hướng của vận tốc gần không không xác định.
    """
    # BEGIN TODO 6
    if len(history) < 2:
        return 0.
    recent = [(t, x) for t, x in history if t >= history[-1][0]-1.]
    moving = [(t, x) for t, x in recent if np.linalg.norm(x[2:]) > .1]
    if len(moving) < 2:
        return 0.
    t = np.array([a for a, _ in moving], float)
    angle = np.unwrap([np.arctan2(x[3], x[2]) for _, x in moving])
    t -= t.mean()
    return float(t @ (angle-angle.mean())/(t @ t)) if t @ t > 0 else 0.
    # END TODO 6


def predict_ctrv(x4, times, omega=0.0):
    """Dự đoán quay đều; giới hạn ω→0 liên tục với mô hình CV."""
    # BEGIN TODO 6
    x = np.asarray(x4, float)
    t = np.asarray(times, float)
    # sinc keeps the small-turn limit continuous without cancellation.
    a = omega*t
    sine = t*np.sinc(a/np.pi)
    cosine = .5*omega*t*t*np.sinc(a/(2*np.pi))**2
    return x[:2] + np.column_stack((x[2]*sine-x[3]*cosine, x[2]*cosine+x[3]*sine))
    # END TODO 6


def predict_static(x4, times):
    """Baseline giữ nguyên vị trí hiện tại ở mọi horizon."""
    # BEGIN TODO 6
    return np.tile(np.asarray(x4, float)[:2], (len(times), 1))
    # END TODO 6


def prediction_metrics(pred, gt, miss_threshold=0.5):
    """Trả ADE, FDE và miss theo sai số cuối quỹ đạo vượt ngưỡng mét.

    Chấp nhận một quỹ đạo N×2 hoặc một lô B×N×2; kết quả lấy trung bình lô.
    """
    # BEGIN TODO 6
    distance = np.linalg.norm(np.asarray(pred, float)-np.asarray(gt, float), axis=-1)
    return {'ade': float(distance.mean()), 'fde': float(np.mean(distance[..., -1])),
            'miss': float(np.mean(distance[..., -1] > miss_threshold))}
    # END TODO 6


def innovation_whiteness(nu, max_lag=20):
    """Tự tương quan chuẩn hoá sau trừ trung bình, không gồm lag 0.

    Với vector innovation, mỗi kênh được chuẩn hoá riêng rồi lấy trung bình
    tương quan. Dải tham chiếu ±1,96/√N; FAIL khi ít nhất 4/20 lag vượt dải.
    Chuỗi hằng có tương quan bằng 0. Đây là kiểm tra mô phỏng, không là chứng
    minh độc lập thống kê cho dữ liệu đã qua gating.
    """
    # BEGIN TODO 7
    values = np.asarray(nu, float)
    if values.ndim == 1:
        values = values[:, None]
    n = len(values)
    centered = values-values.mean(axis=0) if n else values
    denominator = np.sum(centered**2, axis=0)
    correlations = []
    for lag in range(1, min(max_lag, max(0, n-1))+1):
        numerator = np.sum(centered[:-lag]*centered[lag:], axis=0)
        correlations.append(float(np.mean(np.divide(numerator, denominator,
                             out=np.zeros_like(numerator), where=denominator > 0))))
    bound = 1.96/np.sqrt(max(1, n))
    outside = int(np.sum(np.abs(correlations) > bound))
    return {'autocorrelation': np.asarray(correlations), 'bound': bound, 'outside': outside,
            'fraction_outside': outside/max(1, len(correlations)), 'fail': outside >= 4}
    # END TODO 7


def cusum(scores, nu=0.5, h=4.5):
    """CUSUM một phía g←max(0,g+s−ν); báo động tại mọi mẫu g>h."""
    # BEGIN TODO 7
    values = np.asarray(scores, float)
    trace = np.empty(len(values))
    g = 0.
    for i, score in enumerate(values):
        g = max(0., g+score-nu)
        trace[i] = g
    return {'g': trace, 'alarms': trace > h}
    # END TODO 7


def diagnose(diag, method="cusum", h=4.5, window=20, return_trace=False):
    """Phân loại lỗi từ residual quan sát, không đọc nhãn hoặc ground truth.

    Ước lượng mức nền bằng median/MAD trong 10 giây đầu (tối đa 1/3 lượt).
    NIS cửa sổ dùng NIS beacon hai bậc tự do để báo động, rồi dùng residual
    chuẩn hoá để định vị cảm biến. CUSUM tích luỹ từng kênh residual.
    Onset là thời điểm báo động, không phải thời điểm lỗi thật.
    ``return_trace=True`` thêm các lần chuyển từ không báo sang báo của
    từng kênh, phục vụ đếm sự kiện báo giả thay vì chỉ đếm báo đầu tiên.
    """
    # BEGIN TODO 7
    t = np.asarray(diag['t'], float)
    if method not in ('cusum', 'nis', 'window'):
        raise ValueError("Phương pháp chẩn đoán không hợp lệ")
    faults = ('wheel_slip', 'gyro_drift', 'lidar_jump')
    keys = ('wheel_residual', 'gyro_residual', 'time_residual')
    events = []
    if len(t):
        baseline = t < t[0]+min(10., (t[-1]-t[0])/3)
        standardized = []
        # Physical noise floors prevent nearly constant channels from amplifying
        # floating-point noise; short causal averaging reduces correlated jitter.
        for key, floor in zip(keys, (.02, .006, .002)):
            residual = np.asarray(diag[key], float)
            median = np.median(residual[baseline])
            scale = max(1.4826*np.median(np.abs(residual[baseline]-median)), floor)
            centered = residual-median
            if key != 'time_residual':
                cumulative = np.r_[0., np.cumsum(centered)]
                indices = np.arange(len(t))+1
                centered = (cumulative[indices]-cumulative[np.maximum(0, indices-5)])/np.minimum(indices, 5)
            standardized.append(np.abs(centered)/scale)
        z = np.asarray(standardized)
        if method == 'cusum':
            alarms = np.array([cusum(channel, nu=1.5, h=h)['alarms'] for channel in z])
        else:
            nis = np.asarray(diag['nis'], float)/2.
            lengths = np.minimum(np.arange(len(t))+1, window)
            cumulative = np.r_[0., np.cumsum(nis)]
            average = (cumulative[1:]-cumulative[np.maximum(0, np.arange(len(t))+1-window)])/lengths
            # NIS raises the alarm; residual magnitude localizes its source.
            evidence = np.array([[np.max(channel[max(0, i-window+1):i+1])
                                  for i in range(len(t))] for channel in z])
            winners = np.argmax(evidence, axis=0)
            alarms = np.array([(average > h) & (winners == k) for k in range(3)])
        alarms[:, baseline] = False
        for k, fault in enumerate(faults):
            rising = alarms[k] & ~np.r_[False, alarms[k, :-1]]
            events.extend({'fault': fault, 'onset': float(t[i])} for i in np.flatnonzero(rising))
    events.sort(key=lambda event: (event['onset'], faults.index(event['fault'])))
    result = dict(events[0]) if events else {'fault': 'none', 'onset': None}
    if return_trace:
        result['events'] = events
    return result
    # END TODO 7


def ci_heading(theta_a, var_a, theta_b, var_b):
    """Covariance intersection hai heading có tương quan chưa biết.

    Tối thiểu phương sai CI vô hướng chọn nguồn chính xác hơn; khi phương
    sai bằng nhau chọn trọng số 1/2. Nội suy góc theo cung ngắn qua ±π.
    """
    # BEGIN BONUS
    if var_a <= 0 or var_b <= 0:
        raise ValueError("Phương sai heading phải dương")
    if np.isclose(var_a, var_b, rtol=1e-12, atol=0.):
        return float(wrap(theta_a+.5*wrap(theta_b-theta_a))), float(var_a)
    return (float(wrap(theta_a)), float(var_a)) if var_a < var_b else (float(wrap(theta_b)), float(var_b))
    # END BONUS


def retrodict(x, P, z, H, R, F, Q):
    """Cập nhật số đo trễ của mô hình tuyến tính x_hiện=F x_cũ+w.

    Khôi phục moment cũ từ F,Q; dùng hiệp phương sai chéo F P_cũ Hᵀ
    để cập nhật trực tiếp trạng thái hiện tại. Cần F khả nghịch và P−Q PSD.
    """
    # BEGIN BONUS
    x, P, F = np.asarray(x, float), np.asarray(P, float), np.asarray(F, float)
    H, R, Q = np.asarray(H, float), np.asarray(R, float), np.asarray(Q, float)
    old_x = np.linalg.solve(F, x)
    left = np.linalg.solve(F, P-Q)
    old_P = np.linalg.solve(F, left.T).T
    old_P = (old_P+old_P.T)/2
    if np.linalg.eigvalsh(old_P).min() < -1e-10:
        raise ValueError("P-Q không xác định không âm")
    cross = F @ old_P @ H.T
    S = H @ old_P @ H.T+R
    K = np.linalg.solve(S, cross.T).T
    result = x+K @ (np.asarray(z, float)-H @ old_x)
    covariance = P-K @ cross.T
    return result, (covariance+covariance.T)/2
    # END BONUS


def cusum_delay(slopes, seed=0):
    """Đo độ trễ CUSUM trên mô phỏng residual chuẩn hoá trôi tuyến tính.

    Lỗi bắt đầu ở 10 s, lấy mẫu 10 Hz trong 120 s; dùng chung nhiễu cho
    các dốc để so sánh công bằng. Không phát hiện trả độ trễ vô cực.
    """
    # BEGIN BONUS
    slopes = np.asarray(slopes, float)
    t = np.arange(1200)/10.
    noise = np.random.default_rng(seed).normal(size=len(t))
    delays = []
    for slope in slopes:
        scores = noise+slope*np.maximum(0., t-10.)
        alarm = cusum(scores)['alarms'] & (t >= 10.)
        hits = np.flatnonzero(alarm)
        delays.append(float(t[hits[0]]-10.) if len(hits) else float('inf'))
    return {'slopes': slopes.copy(), 'delay': np.asarray(delays)}
    # END BONUS
