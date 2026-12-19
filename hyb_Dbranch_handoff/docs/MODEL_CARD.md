# Model card — D028 EQ_M2 và checkpoint bàn giao

**Tình trạng:** nghiên cứu, chưa certified production. Snapshot 19/12/2026. EQ_M2 là pipeline 2 EQ nhỏ và learned mastering, chưa phải một unified generative model. Không xử lý prompt ở adapter độc lập. Input: stereo 44,1 kHz, >=1s. Output: cùng shape, waveform float. Không đảm bảo phục hồi waveform gốc khi tín hiệu đã mất thông tin.

## Nguồn gốc

| Artifact | Nguồn | Vai trò |
|---|---|---|
| eq_models.pt | D025EQ1 | EQ32, EQ_TF32 |
| master_controller.pt | D025M1 | Learned controls 99 features/7 outputs |
| R3_WAVE.pt | D028A WRP required | Residual adapter |
| KVAE_ONLY_ADAPTER.pt | D028A WRP required | Codec residual adapter |
| RESIDUAL_FLOW.pt | D013C_v2 | Flow residual adapter |
| R9_ONLY_MULTI.pt | D013C2 | Residual adapter |
| wrp_frozen.json | D028 fixed WRP | Hệ số cấu hình, không phải weights |

Hash chính xác: [manifest](../weights/manifest.json). Không có D025CL1/R1 expert_weights.pt; metadata không thay thế binary. Không có upstream SonicMaster/KVAE checkpoint hoặc đầy đủ IFM/TRACE.

## Evidence và giới hạn

Short validation D028: EQ_M2 gain macro mean 17,05%, median 13,35%; 13/19 tốt hơn Input, 10/19 tốt hơn SM Generic. Longform D028E: FULLTRACK NMSE .4095, MR-STFT .5680, LSD 5.9958, Mel-SSIM .8107, PQ 7.5007 và FAD-CLAP .1301 (perceptual 10s giữa bài).
Các giá trị không phải bảo đảm chung. 19 metrics là proxy. Clipping mạnh, phục hồi stereo đã mất, reverb khó, mixed/severity cao, prompt khác, longform transient/phase là vùng cần kiểm chứng. Không diễn giải clip mono thành stereo thực bị mất. Tham chiếu report chính để biết điều kiện và case harm.

## Sử dụng có trách nhiệm

Ứng dụng hỗ trợ thí nghiệm restoration/mastering có dữ liệu được phép. Không xuất PCM gây clipping; đo true peak và loudness khi giao bản master. Không dùng output như bằng chứng nội dung audio nguyên gốc (model có thể tạo sai khác). Xem xét quyền âm nhạc/dataset/model upstream trước publish public.

## QA bàn giao

Manifest xác nhận đúng bytes; wrapper chưa được chạy end-to-end hoặc parity. Không có benchmark mới. Công bố cần test độc lập, listening, ablation và provenance đầy đủ.
