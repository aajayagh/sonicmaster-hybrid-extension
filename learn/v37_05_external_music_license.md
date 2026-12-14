# T6 · Chọn nguồn độc lập

**Trước khi thử.** Cần stereo, quyền xử lý nghiên cứu, ít nhất 60 nguồn, bản dài và khả năng loại trùng. SonicMaster dùng Jamendo, do đó tránh lấy trực tiếp MTG-Jamendo để xác nhận độc lập.

| Kho | Khả năng dùng và giới hạn |
|---|---|
| [MAESTRO v3](https://magenta.tensorflow.org/datasets/maestro) | 1.276 bản piano, 198,7 giờ, stereo PCM 16 bit 44,1–48 kHz. [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) yêu cầu ghi công, phi thương mại và chia sẻ tương tự khi phân phối bản chuyển thể. Ưu tiên nghiên cứu nội bộ. Sai lệch thể loại lớn. |
| [MUSDB18](https://zenodo.org/records/1117372) | 150 bài stereo 44,1 kHz, quyền dùng giáo dục và điều kiện theo nguồn, có MedleyDB. Cần loại trùng với OOD. Bản gốc dùng mã hóa mất dữ liệu. |
| [Slakh2100](https://zenodo.org/records/4599666) | 2.100 bản phối tổng hợp mono 44,1 kHz 16 bit, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Mono không phù hợp cho đánh giá stereo. |

**Quyết định.** Ưu tiên MAESTRO cho đánh giá nội bộ phi thương mại. Ghi phiên bản, tác giả và ID, không phát hành audio. Kiểm trùng bản diễn, âm thanh và nguồn với tài liệu có sẵn mà không mở tập khóa. Độc lập về kho chưa chứng minh độc lập về audio. [Nguồn gốc SonicMaster](https://huggingface.co/datasets/amaai-lab/SonicMasterDataset)

**Sau khi kiểm kê kho IR.** [POLIPHONE, Salvi và cộng sự](https://zenodo.org/records/13903412) có đúng 20 tệp NPY. [Detmold, Amengual Gari và cộng sự](https://zenodo.org/records/4116247) có các phép đo DummyHead stereo. Cả hai ghi CC BY 4.0. Đã kiểm mục lục trên Kaggle và lưu [biên nhận](../artifacts/10_extension/v5/post_c3b/r05/external/ir_inventory.json). Không xác minh được danh sách 12 IR OpenAIR gốc. Giữ riêng các IR dành cho C5.
