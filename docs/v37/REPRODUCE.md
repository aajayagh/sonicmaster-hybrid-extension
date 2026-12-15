# Đọc và kiểm lại V37

**V37 giữ [M0-PCM24](CONFIG_CANDIDATE.md) làm ứng viên nghiên cứu. [C4 đóng](NO_C4_REPORT.md).** [Xác nhận độc lập](../../artifacts/10_extension/v5/post_c3b/r05/confirm/decision.json) trượt PQ và punch. [Bảng so sánh phương pháp](../../artifacts/10_extension/v5/post_c3b/r05/methods/comparison.md) tách kết quả đo trên Val, phép kiểm độ nhạy và các nhánh chưa mở.

## Kiểm tra bằng bản sao Git

Từ thư mục gốc nhánh `codex/v5-plan`, dùng Python 3.11 trở lên. Đoạn lệnh này chỉ cần thư viện chuẩn. Nó đọc các biên nhận đã công bố trong nhánh, không cần đăng nhập Kaggle, không đọc âm thanh hay trọng số và không tạo tệp.

```sh
python3 -B -S - <<'PYTHON'
from pathlib import Path
from scripts.v37.confirm_contract import digest, read, validate_lock
from scripts.v37.roster import fingerprint, registered, require
from scripts.v37.seed_contract import SEEDS, validate_training

r = Path("artifacts/10_extension/v5/post_c3b/r05")
c = validate_lock(r)
decision = read(r / "decision_v37.json")
require(digest(r / "candidate.json") == decision["candidate"]["sha256"], "Candidate changed")
require(decision["deployment"] is None and c["C4_authorized"] is False, "Unexpected scope")
a1 = read(r / "c3b_A1_selection.json")
guard = a1["guards"][c["arm"]]
require(a1["decision"]["selected"] is None and c["gate"] is False, "Unexpected Val decision")
require(sorted(guard["violations"]) == sorted(c["violations"]) == ["bright", "clip"], "Guard mismatch")
print(c["arm"], c["seed"], c["gamma_override"], c["F"], c["kappa"], c["export"])
summary = r / "confirm/decision.json"
require(digest(summary) == decision["independent"]["sha256"], "Confirmation record changed")
confirmation = read(summary)
for filename, expected_hash in confirmation["evidence"].items():
    require(digest(r / filename) == expected_hash, filename)
require(confirmation["t9_audit"]["gates"] == [False, False, None, None], "T9 outcome changed")
print(confirmation["outcome"], confirmation["candidate_minus_A0"]["pq"])
print(confirmation["failed_guard"]["attribute"], confirmation["failed_guard"]["guard"])
for tag in c["violations"]:
    row = guard["attributes"][tag]
    print(tag, row["guard"], row["ci95"])
medley = Path("artifacts/v36/medley/sample_manifest.json")
for name, expected in read(r / "roster_preflight.json")["cohorts"].items():
    rows = registered(name, r / "external", medley)
    require(fingerprint(rows) == expected["ordered_id_sha256"], name)
    print(name, len({v["source_id"] for v in rows}), len(rows))
split = read(r.parents[1] / "clean_retrain/clean_splits.json")
for part, seed in enumerate(SEEDS, start=11):
    path = r / f"seed{seed}/receipt.json"
    record = read(path)
    validate_training(record, seed, read(r / "protocol_A1.json"), split)
    route = read(r / f"seed_evaluation_{part}_package.json")
    require(route["trained"] == digest(path) and route["candidate"] == digest(r / "candidate.json"), "Seed link")
    print(seed, record["epoch"], record["checkpoint_sha256"])
tracks = read(r / "external/maestro_manifest.json")["rows"]
require(len(tracks) == len({v["member_sha256"] for v in tracks}) == 110, "Duplicate performance")
require(len({v["clip_sha256"] for v in tracks}) == 110, "Duplicate clean clip")
long = {v["source_id"]: v["long_sha256"] for v in tracks if "long_sha256" in v}
require(len(long) == 10 and long == read(r / "protocol_long.json")["long_sha256"], "Long cohort changed")
require(set(long) <= {v["source_id"] for v in tracks if v["role"] == "confirm"}, "Wrong long cohort")
irs = read(r / "external/ir_receipt.json")["files"]
room = [v for v in irs if v["path"].startswith(("real/", "c5/"))]
require(len(room) == len({v["sha256"] for v in room}) == len({v["original"] for v in room}) == 29, "IR overlap")
require({v["path"] for v in room if v["path"].startswith("c5/")} ==
        {f"c5/ir{i:02d}.wav" for i in range(12, 29)}, "C5 IR list")
for protocol in ("protocol_C5_report.json", "protocol_long_report.json"):
    for name, expected in read(r / protocol)["inputs"].items():
        require(digest(r / name) == expected, name)
print("T10", len(long), len(room))
PYTHON
```

Kết quả cần khớp [ứng viên](../../artifacts/10_extension/v5/post_c3b/r05/candidate.json) và [ba danh sách](../../artifacts/10_extension/v5/post_c3b/r05/roster_preflight.json). Tập độc lập có 60 nguồn và 420 clip, C5 có 50 nguồn và 50 clip, MedleyDB có 2 nguồn và 16 clip. Hai lượt huấn luyện lặp chọn epoch 19 và 20. Tệp biên nhận ghi SHA của checkpoint riêng tư. Phép kiểm trên Git xác minh liên kết giữa các biên nhận. Mã trên Kaggle mới đọc và kiểm trọng số. Mười bài đầy đủ thuộc nhóm xác nhận. Hai nhóm dùng 12 và 17 đáp ứng phòng Detmold khác nhau. Điểm và CI in ra đã được tính trên Kaggle.

Khi tải nhánh về Windows, giữ nguyên byte của các tệp JSON để kiểm SHA. Chuyển đổi tự động LF sang CRLF có thể làm đổi SHA dù nội dung đọc được trông giống nhau.

## Bằng chứng

- [Đối soát](RECONCILE.md) phân biệt số của nhóm và phân tích mới. [Báo cáo](REPORT_V37.md) dùng dấu hiệu arm trước trừ arm sau. [Cấu hình](CONFIG_CANDIDATE.md) ghi mã nguồn và SHA.
- Trong [r05](../../artifacts/10_extension/v5/post_c3b/r05), c3b và b6/summary.json là điểm lịch sử. baseline.json, r01_replay và b6/b6_paired.json là phân tích lại bằng 10.000 mẫu ghép theo nguồn. Mỗi phép lấy mẫu mang theo mọi biến thể thuộc nguồn. BCa tính trên hiệu. Giữ phương án jackknife của W2 cho đuôi FAD. Không đo FAD riêng từng clip.
- C3d.4 dùng [thư mục riêng trong r04](../../artifacts/10_extension/v5/post_c3b/r04/c3d_controls). control_summary.json chứa cả CI cho từng đối chứng và ánh xạ nguồn hoán vị. controls.csv có một hàng mỗi clip và đối chứng.
- [Kết quả kiểm tra mã](../../artifacts/10_extension/v5/post_c3b/r05/selfcheck.json) phân biệt kiểm tra mô phỏng, tổng hợp lại điểm gốc và đánh giá trên audio mới. Kết quả mô phỏng không được dùng để cho qua gate.
- Dữ liệu nghiên cứu ở Kaggle Private. Git chỉ có mã, chứng từ, tham số, ID và điểm. Mã băm của các script Kaggle đã gửi ở [LEASE](LEASE.md). Không đưa key, URL ký số hay audio vào Git.

## Đường chạy

Máy điều phối chỉ kiểm hash, biên nhận, trạng thái, đóng gói và nhập các tệp nhẹ. Tính toán, chấm, bootstrap và train đều trên Kaggle. Phiên bản công khai của Thảo Anh ở 4e46d77. Gói có code_base hoặc commit_base ghi phiên bản nền. Dùng thêm SHA của từng file trong build và SHA kernel ở LEASE để phân biệt code mới chưa commit tại thời điểm đóng gói.

| Phần | Mã điều phối, chạy trong ngữ cảnh riêng của SC203 | Kiểm tra |
|---|---|---|
| Dựng lại | inputs, assets, build_recovery, recover | Registry, split, toàn bộ checkpoint, scorer, 560 ID và 40 nguồn B6 |
| A1 | build_val, render, worker, export, summary | Hai cặp float và PCM16, đủ bốn parity trước khi cho phép PCM24 |
| EnvA0 và đối chứng | export, mix, summary, blind | Smoke, κ=0, cả hai đầu dải r, đường Pareto trong miền khớp |
| C3e | build_fold, fold, build_risk, risk | Hash 336 nguồn ngoài fold gồm 288 fit và 48 chọn nội bộ, 84 nguồn giữ lại cho mỗi lượt. Mô hình không dùng tag |
| T6 và C5 | external, ir_stage, degrade, source_audit, teacher, confirm | Manifest tách biệt, hash từng tệp, đúng một luồng đánh giá độc lập |
| Chẩn đoán | oracle, codec, long, listening_job | Giữ kết quả riêng. Không dùng oracle làm cấu hình suy luận |

Khi review, xem trạng thái job trước và không chạy lại kernel đã xong. Các gói đã tạo nhưng chưa gửi chỉ là mã đã chuẩn bị. Không có công cụ nào trong V37 tự mở C4. Bốn điều kiện cần được kiểm tra và ghi khóa riêng nếu đủ bằng chứng.

## Phiên bản đã dùng và thứ tự kiểm

Các tên r1, r2, r3 là phiên bản của từng gói Kaggle trong cùng giao thức r05. [Lịch sử gửi](LEASE.md) ghi phiên thực tế. [Trạng thái bàn giao](NEXT_ACTIONS.md) liệt kê các phần đã kết thúc và giới hạn còn lại. Gói có trên đĩa chưa chắc đã được gửi.

| Phần | Dấu vết cần đối chiếu |
|---|---|
| M1 | GPU `mix0-r3` ghi [manifest](../../artifacts/10_extension/v5/post_c3b/r05/mix0/m1_manifest.json). Bốn CPU `arm-score0-r2` đến `arm-score3-r2` chấm riêng từng mức r. `summary1-r3` dùng các tệp điểm và embedding đã kiểm để [ghép theo nguồn](../../artifacts/10_extension/v5/post_c3b/r05/env_result.json). |
| Prompt chung | [A0 gốc của phép so này](../../artifacts/10_extension/v5/post_c3b/r05/blindref0/receipt.json) là PCM16. [Gói r3](../../artifacts/10_extension/v5/post_c3b/r05/blind_packages_r3.json) theo thứ tự `blind0-r3`, `arm-score4-r3`, `summary2-r3`. Vì κ=0, chỉ M0 được render thêm. |
| M3 | [Chính sách](../../artifacts/10_extension/v5/post_c3b/r05/protocol_M3.json) dùng một lượt ghi đặc trưng `m3route0-r1`. Hai [báo cáo](../../artifacts/10_extension/v5/post_c3b/r05/protocol_M3_report.json) PCM16 và PCM24 dùng cùng quyết định khi đã qua parity. |
| Đa seed | [Lộ trình r2](../../artifacts/10_extension/v5/post_c3b/r05/protocol_seed_execution.json) giữ seed gốc 20261201. Với mỗi seed lặp, đối chiếu biên nhận huấn luyện, manifest 560 clip và SHA tệp điểm. Chỉ chuyển điểm, embedding và biên nhận để gộp cùng seed gốc. [Bảng độ ổn định](../../artifacts/10_extension/v5/post_c3b/r05/seeds_stability.csv) giữ SD mẫu riêng. |
| Xác nhận độc lập | [Kiểm đầu vào](../../artifacts/10_extension/v5/post_c3b/r05/cohortcheck0/cohortcheck.json) không chấm clip nào. [Gói render duy nhất](../../artifacts/10_extension/v5/post_c3b/r05/independent_render_package.json) cung cấp Base-CTF và ứng viên. Bốn CPU chấm input, A0, Base-CTF và ứng viên, mỗi cột đủ 420 clip. Kiểm hash mã và biên nhận trước khi gộp. |
| Dữ liệu ngoài | [MedleyDB](../../artifacts/10_extension/v5/post_c3b/r05/medley_route.json), [C5](../../artifacts/10_extension/v5/post_c3b/r05/protocol_C5_report.json) và [bài dài](../../artifacts/10_extension/v5/post_c3b/r05/protocol_long.json) có phạm vi riêng. Không cộng các nguồn này vào mẫu xác nhận. |

Tổng thời gian của từng worker có thể chồng lấn. Xem thời gian thực thi ở biên nhận kết quả và mốc gửi ở LEASE. Không suy ra thời gian chờ bằng cách cộng các lượt chạy.

### Soát kết quả MedleyDB Sample

[Báo cáo chính](../../artifacts/10_extension/v5/post_c3b/r05/medley/result.json) có bốn hệ trong trường `systems`. [Bảng bổ sung](../../artifacts/10_extension/v5/post_c3b/r05/medley/medley_descriptive.json) giữ hai bài trong `songs` và hiệu M0 trừ A0 trong `pooled.paired_contrasts.candidate_minus_A0`. Tra theo thứ tự ID đã khóa trong [phụ lục](../../artifacts/10_extension/v5/post_c3b/r05/protocol_medley_report.json). Cả hai bảng dùng lại đúng 16 đầu ra từ cùng một lượt. FAD toàn mẫu tính trên toàn bộ embedding. Số nguồn độc lập chỉ là hai.

### Đối chiếu codec mà không chạy lại mô hình

Đọc [8 ID thử](../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec_parity.json) trước [560 dòng đo](../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec.csv). Trong [kết quả GPU](../../artifacts/10_extension/v5/post_c3b/r05/codec0/result.json), trường `reduction` là mức giảm tương đối của MR-STFT. Số âm nghĩa là T xấu hơn S. [Bản tổng hợp CPU](../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec_paired.json) giữ CI cũ trong `original_percentile` và CI BCa trong `relative_improvement.ci95`. Bảng codec.csv giữ nguyên kết thúc dòng CRLF của Kaggle. Đổi sang LF sẽ làm sai SHA. Có thể đối chiếu trực tiếp SHA của bảng và mã ở trường `inputs`. Xem [quy ước đo](../../artifacts/10_extension/v5/post_c3b/r05/protocol_codec_report.json) để phân biệt phép đo trước export và loss sau xuất PCM16.

### Bảng rà soát các phép xác nhận

[Tiện ích xuất bảng](../../scripts/v37/followup_tables.py) đọc trực tiếp JSON sau khi đã kiểm biên nhận. Các bảng `systems`, `contrasts` và `guards` mang tiền tố của từng nghiên cứu, kèm SHA của báo cáo gốc. Cột `jackknife_center` chỉ có giá trị khi khoảng FAD dùng tâm jackknife hiệu chỉnh. Cột `teacher` cho biết mốc dùng để tính từng guard, kể cả mốc A0 với prompt chung. Ô trống khi không có quan sát không mang nghĩa là đạt. Chẳng hạn, bộ piano độc lập không có clip mang nhãn vocal.

Với T6.1, lệnh `python -m scripts.v37.followup_tables seeds` chỉ đọc kết quả đã gộp và kiểm chứng. Bảng `seeds_stability.csv` đặt A0, ba lượt V5, trung bình và độ lệch chuẩn mẫu trên cùng một hàng cho từng chỉ số và nhóm. Cột trung bình và độ lệch chuẩn chỉ dùng ba lượt V5, theo đúng thứ tự seed 20261201, 20261202, 20261203. Đơn vị ở đây là lần huấn luyện. Bảng `seeds_contrasts.csv` dùng đơn vị nguồn nhạc để báo CI95 của từng hiệu trên cùng các bản thu. Không dùng độ lệch chuẩn của ba lần chạy để suy ra khoảng tin cậy theo nguồn. Không cộng số clip qua các lần lặp.

## Kiểm tra bổ sung trên máy điều phối SC203

Trong môi trường Python của dự án, `python -m scripts.v37.verify_local` kiểm các hash và biên nhận trong bộ nhớ đệm riêng. `python -m scripts.v37.readiness` đọc bốn điều kiện T9. Giá trị `null` nghĩa là chưa có bằng chứng. Hai điều kiện đầu đã trượt và hai phép kiểm notebook chưa thực hiện. Không mở C4. Tệp ứng viên đã được ghi một lần. Dùng `validate_lock` ở trên khi đối chiếu, không gọi lại `select.choose()`.

### Thời gian và đường nối

[Phụ lục bài dài](../../artifacts/10_extension/v5/post_c3b/r05/protocol_long_report.json) và [kiểm thử CPU](../../artifacts/10_extension/v5/post_c3b/r05/longqa.json) khóa cách đọc kết quả. [Mã đo](../../scripts/v37/long.py) lưu dữ liệu từng bản ở `long/result.json`. [Mã gộp](../../scripts/v37/long_report.py) chạy sau khi dừng đồng hồ, ghi `long/paired.json` kèm SHA của tệp đầu. Mỗi khóa `lưới/đại lượng/phân vị` trong `seams` chứa kết quả tại điểm nối trừ vùng đối chiếu của từng tín hiệu. `output_minus_teacher` là hiệu V5 trừ A0 của hai mức chênh đó. Giá trị dương nghĩa là độ gián đoạn tăng tương đối so với A0. Cần đối chiếu cả tín hiệu vào vì nhạc có thể tự đổi biên độ hoặc pha tại đúng vị trí nối.

## Đối chiếu ba seed, C5 và bài dài từ bản Git

Đoạn sau dùng thư viện chuẩn, chạy từ gốc nhánh và không cần Kaggle. Nó đối chiếu mã băm các biên nhận, số dòng và liên kết tới JSON nguồn của chín bảng. Các ước lượng đã được tính trong các phiên Kaggle. Đoạn kiểm không huấn luyện, suy luận hoặc tính lại CI.

```sh
python3 -B -S - <<'PYTHON'
from pathlib import Path
import csv
from scripts.v37.confirm_contract import digest, read, validate_lock
from scripts.v37.roster import require

r = Path("artifacts/10_extension/v5/post_c3b/r05")
candidate = validate_lock(r)
seeds = read(r / "seedeval3/result.json")
pins = seeds["inputs"]
require(pins["candidate"] == digest(r / "candidate.json"), "Candidate changed")
require(pins["execution"] == digest(r / "protocol_seed_execution.json"), "Seed protocol changed")
require(pins["baseline"] == digest(r / "export0/receipt.json"), "A1 baseline changed")
require(seeds["systems"] == ["20261201", "20261202", "20261203"], "Unexpected repeats")
require(seeds["deployment_seed"] == candidate["seed"] == 20261201, "Seed changed")
for i, seed in enumerate(seeds["systems"][1:], 1):
    render = r / f"seedeval{10+i}/seeds_manifest.json"
    score = r / f"seedeval{i}/receipt.json"
    require(pins["trained"][seed] == digest(r / f"seed{seed}/receipt.json"), "Training receipt changed")
    require(pins["renders"][seed] == digest(render) == read(score)["render"], "Render link changed")
    require(pins["scores"][i-1] == digest(score), "CPU measurements changed")
    require(read(render)["ids"] == read(r / "c3b/pq.json")["ids"], "Order differs from C3b")
for seed in seeds["systems"]:
    print(seed, seeds["groups"]["all"]["systems"][seed]["pq"], seeds["guards"][seed]["violations"])
for name, protocol in [("c5", "protocol_C5_report.json"), ("long", "protocol_long_report.json")]:
    result = r / name / "result.json"
    paired = read(r / name / "paired.json")
    require(read(result)["candidate"] == candidate, name)
    require(digest(result) == paired["result"] and digest(r / protocol) == paired["protocol"], name)
    print(name, paired["result"])
tables = {"seeds": ("seedeval3/result.json", {"systems": 30, "contrasts": 125, "guards": 45, "stability": 25}),
          "c5": ("c5/paired.json", {"systems": 16, "contrasts": 48, "diagnostics": 16}),
          "long": ("long/paired.json", {"seams": 32, "timing": 10})}
for study, (filename, expected) in tables.items():
    for stem, count in expected.items():
        with (r / f"{study}_{stem}.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        key, ref = ("result_sha256", "long/result.json") if stem == "timing" else ("report_sha256", filename)
        require(len(rows) == count and all(x[key] == digest(r / ref) for x in rows), (study, stem))
print("Verified nine tables and their source hashes.")
PYTHON
```
