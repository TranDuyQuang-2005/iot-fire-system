# Tái lập Phase 5

Chạy trong checkout của checkpoint bàn giao, Python 3.10, thư viện khóa ở `tools/research/phase5/requirements.txt`. Gói giữ bản manifest đã đăng ký và file model SHA‑256. Dùng manifest gốc để đối chiếu tái lập. Bản pickle chỉ đọc từ bản bàn giao có checksum khớp. Ghi filesystem mới để không ghi đè evidence khóa.

```powershell
python -m pip install -r tools/research/phase5/requirements.txt
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
python -X utf8 -B -m unittest discover -s tools/research/phase5 -p test_phase5.py -v
python -X utf8 -B tools/research/phase5/timebase.py --source $en54Archive --index $en54Index --out "$result/timebase"
python -X utf8 -B tools/research/phase5/evaluate.py freeze --nist $nistArchive --external $workbooks --out "$result/evaluation"
python -X utf8 -B tools/research/phase5/evaluate.py score --nist $nistArchive --external $workbooks --out "$result/evaluation"
python -X utf8 -B tools/research/phase5/queue_phase5.py --out "$result/queue"
python -X utf8 -B tools/research/phase5/twin_safety.py --host $twinHost --out "$result/twin"
python -X utf8 -B tools/research/phase5/plots.py --evaluation "$result/evaluation" --queue "$result/queue/QUEUE_POLICY_PARETO_ANALYSIS.csv" --out "$result/figures"
```

`$en54Index` là registry Phase 3 giữ trong gói, `$workbooks` chứa đúng tám workbook tên trong manifest, `$twinHost` là C++ host không kết nối phần cứng. Build host nếu cần theo [hướng dẫn Phase 4](../phase-4/REPRODUCIBILITY_GUIDE.md). Nguồn static và checksum ở `DATASET_MANIFEST.json` trong gói. Không cần kết nối production khi tái lập.

Đối chiếu dự báo theo run, bảng metric, checksum trace và SHA‑256 các file. Timestamp freeze, thời gian CPU và phân bổ bộ nhớ có thể đổi. Chạy lại trên cohort này sau khi đã mở chỉ để xác minh tái lập, không tạo test độc lập mới. Báo cáo nguồn gốc phân biệt phát triển, kiểm định, mô phỏng và sản phẩm.
