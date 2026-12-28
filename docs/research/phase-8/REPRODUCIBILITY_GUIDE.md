# Tái lập Phase 8

Dùng Python 3.10 và tệp dependency của phase này. Gói bàn giao chứa mã Phase 8, báo cáo và mô hình. Dùng checkout repository cùng checkpoint cho imports Phase 4–7, host Digital Twin và simulator hàng đợi nếu chạy lại. Tệp Python của Phase 8 giữ LF để đối chiếu hash byte.

Tệp khóa LOCKED_EVALUATION_MANIFEST.json ghi SHA‑256 đầu vào, mã nguồn, split, mapping, seed và chính sách. MODEL_LOCK.json ghi SHA‑256 model và ngưỡng đã chọn. Tái lập vào thư mục trống, không ghi đè run đã có. Tái lập không tạo ra validation độc lập. Profile timing có thể thay đổi theo máy.

```powershell
python -m pip install -r tools/research/phase8/requirements.txt
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
python -B -m unittest discover -s tools/research/phase8 -v
python -B tools/research/phase8/robust.py freeze --dataset $dataset7 --artifacts $models7 --out $eval8
python -B tools/research/phase8/robust.py evaluate --dataset $dataset7 --artifacts $models7 --out $eval8
python -B tools/research/phase8/native.py --source $v4Frames --out $native8
python -B tools/research/phase8/integration.py --dataset $dataset7 --benchmark $eval8 --out $transport8
python -B tools/research/phase8/sensitivity.py --dataset $dataset7 --evaluation $eval8 --out $sensitivity8
python -B tools/research/phase8/twin_isolation.py --host $twinHost --prior $twin5 --out $twin8
python -B tools/research/phase8/plots.py --evaluation $eval8 --transport $transport8 --out $figures8
```

Dataset7 là hai CSV Mendeley cục bộ. Models7 là thư mục evaluation Phase 7 từ máy. V4Frames là gzip kế thừa trong AN_TAM_REAL_V4. TwinHost là binary C++ host Phase 6C đã xác minh và Twin5 là thư mục evidence có trace cutoff/RESET cũ. Source lớn và dữ liệu production chi tiết giữ ở máy. Nạp pickle chỉ từ gói kiểm hash và trong môi trường nghiên cứu tin cậy. [Giấy phép và nguồn Mendeley](../phase-7/DATASET_CARD.md)
