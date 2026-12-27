# Tái lập thí nghiệm

Chạy từ thư mục gốc repository tại commit ghi trong CHECKPOINT của gói. `data/` và `evidence/` bên dưới là đường dẫn bên trong gói đã giải nén; dùng đường dẫn thực trên máy. Python 3.10, gói trực tiếp được khóa trong `tools/research/requirements.txt` và môi trường thực tế ghi thêm trong `evidence/ENVIRONMENT.json`. Host cần MSVC, Windows SDK và ArduinoJson 7.4.3 theo firmware hiện tại.

```powershell
python -m pip install -r tools/research/requirements.txt
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$handover='E:/path/to/extracted-handover'
$results='outputs/research-replay'
$nistRoom='E:/path/to/nist-tn1947-room.zip'
$arduinoJsonSrc='E:/path/to/ArduinoJson/src'

python -X utf8 -B -m unittest discover -s tools/research -p test_research.py -v
python -X utf8 -B tools/research/hybrid.py --room $nistRoom --out "$results/hybrid"
python -X utf8 -B tools/research/faults.py --out "$results/fault"
python -X utf8 -B tools/research/quality.py --normalized "$handover/data/antam" --out "$results/quality"
pwsh -File tools/firmware-replay/run.ps1 -ArduinoJsonSrc $arduinoJsonSrc -OutputDir "$results/host" -HostSource twin_host.cpp -CompileOnly
python -X utf8 -B tools/research/twin_coverage.py --host "$results/host/twin_host.exe" --out "$results/twin"
python -X utf8 -B tools/research/integrate.py --history "$handover/data/antam/antam-production-history.ndjson" --trace "$results/twin/flame_over_hot_and_invalid_dht.json" --hybrid "$results/hybrid/MODEL_BENCHMARK.csv" --fault "$results/fault/FAULT_TOLERANCE_METRICS.csv" --out "$results/integrated"
```

Archive NIST gốc được chỉ ra trong [manifest](DATASET_MANIFEST.json) và [bản phát hành](https://doi.org/10.18434/T4530X). Giữ nguyên ZIP nguồn để kiểm SHA-256. Gói bàn giao chứa trích xuất các kênh đã dùng từ 72 lượt G1–G4 cùng predictions và file mô hình ở horizon 120 giây. Các timing host và biểu đồ có thể thay đổi theo môi trường. Dữ liệu thực cần dùng bản snapshot trong gói để lặp kết quả. Không cần truy cập production hay kết nối thiết bị khi tái lập.

Tái lập chỉ mục EN-54 bằng `python -X utf8 -B tools/research/public_datasets.py --en54 <archive> --out <index.csv>`. Công cụ xác minh MD5 do Zenodo công bố, SHA-256 từng lượt, schema và độ nhất quán nhãn. Giữ nguyên cột role khi chuẩn bị phép thử trên một campaign đánh giá riêng.

Xác minh từng file theo `MANIFEST.sha256` trước khi dùng. Pickle nội bộ chỉ mở từ gói tin cậy. Toàn bộ các bảng benchmark có khóa tổ hợp rõ ràng để đối chiếu replay.
