# Tái lập Phase 4

Dùng Python 3.10, NumPy 2.2.6 và scikit-learn 1.7.2. Các dependency trực tiếp khóa ở `tools/research/phase4/requirements.txt`. Manifest giữ code hash, model hash, archive SHA‑256, seed và các ngưỡng. Kèm theo gói còn có cấu hình máy thực nghiệm và thống kê timing. Dùng bản mã trong gói hoặc checkout với `core.autocrlf=false` nếu cần so checksum byte nguyên trạng giữa các máy Windows.

Cấu hình nguồn `$raw` trỏ archive EN‑54 gốc, `$index` trỏ registry Phase 3 đã xác minh (có trong `data/public` của gói), `$sourceFr` trỏ bốn workbook FR4019, `$hostTwin` trỏ binary host cùng firmware và `$out` là thư mục kết quả mới. Tệp pickle chỉ dùng từ bản kiểm checksum tin cậy. Dữ liệu production đã đổi mã trong gói dùng cho replay nghiên cứu.

```powershell
python -m pip install -r tools/research/phase4/requirements.txt
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
python -X utf8 -B -m unittest discover -s tools/research/phase4 -p test_phase4.py -v
python -X utf8 -B tools/research/phase4/evaluate.py freeze --dataset $raw --index $index --out "$out/evaluation"
python -X utf8 -B tools/research/phase4/evaluate.py evaluate --dataset $raw --index $index --out "$out/evaluation"
python -X utf8 -B tools/research/phase4/fr4019.py --input $sourceFr --out "$out/fr4019"
python -X utf8 -B tools/research/phase4/twin_phase4.py --host $hostTwin --out "$out/twin"
```

Để tái lập queue, đặt `$env:PYTHONPATH='tools/research/phase4'` và gọi `transport.sensitivity()`; các dict ghi bằng `evaluate.write_csv`. Dùng `plots.py --evaluation <evaluation> --queue <QUEUE_PRESSURE_METRICS.csv> --out <directory>` để vẽ. `real_quality.py` nhận NDJSON history/realtime riêng, xuất JSON tóm tắt và NDJSON cờ. Build host cách ly theo [Phase 3](../EXPERIMENT_REPRODUCIBILITY.md), hoặc dùng đúng binary host đã xác minh được nêu trong môi trường bằng chứng. Không cần kết nối ESP32 hay gọi production để tái lập từ gói.

Bản khóa gốc ở commit `808f30d`. Chạy tái lập với thư mục mới là kiểm tra tính lặp lại, không tạo một lần kiểm định độc lập mới. Mốc thời gian freeze, timing CPU/host và allocation có thể khác. Giữ gói kết quả gốc để đối chiếu quyết định, nhãn, trace và bảng độ bao phủ. Tệp EN‑54 đã chuẩn hóa là bản dẫn xuất CC BY 4.0, giữ attribution và mô tả biến đổi trong [hồ sơ dataset](EN54_DATASET_REPORT.md).
