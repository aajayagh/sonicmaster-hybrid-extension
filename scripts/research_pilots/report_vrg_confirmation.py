"""Accessible confirmation observations, keeping prediction and listening distinct."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from datetime import datetime,timezone,timedelta
import json,hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path('D:/SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';A=O/'confirmation_analysis'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ci(values):return f'[{values[0]:+.6f}; {values[1]:+.6f}]'
def main():
    result=read(A/'confirmation_result.json');summary=read(A/'summary.json')
    assert read(A/'pq_verification.json')['status']=='complete_verified'
    pq=read(A/'pq_summary.json');guard=read(A/'target_guards.json')[0];audit=read(A/'cache_audit.json')
    val=read(O/'selection_analysis/validation_decision.json')['selected'][0]
    vsummary=read(O/'selection_analysis/grid_summary.json');vguard=read(O/'selection_analysis/target_guards.json')[0]
    vstat=next(r for r in vsummary if r['branch']=='blend' and r['coefficient']==.1)
    cstat=next(r for r in summary if r['branch']=='blend')
    now=datetime.now(timezone(timedelta(hours=7))).strftime('%d/%m/%Y %H:%M')
    outcomes={
        'consistent_with_locked_pilot_criteria':'Blend 0,1 lặp lại mức đánh đổi nằm trong các ngưỡng pilot đã chốt trên 20 nguồn xác nhận. Đây vẫn là kết quả thăm dò; chưa đủ để gọi chất lượng nghe tốt hơn.',
        'inconclusive_intervals':'Blend 0,1 qua các ngưỡng theo điểm trung bình, nhưng khoảng bất định còn chưa rõ. Kết luận confirmation chưa chắc chắn; không chỉnh hệ số để thử lại trên cùng tập.',
        'does_not_replicate_locked_criteria':'Blend 0,1 không lặp lại đầy đủ các tiêu chí pilot trên 20 nguồn xác nhận. Giữ nguyên kết quả này; không chọn lại hệ số hoặc đổi ngưỡng sau khi xem điểm.'}
    lines=['## Confirmation: 20 nguồn mới / 140 mẫu','',
        f'Cập nhật {now}, giờ Việt Nam. **{outcomes[result["status"]]}**','',
        'Vòng này chỉ kiểm một bản đã khóa: 90% SonicMaster + 10% input. Không chạy lại grid và không chọn hệ số theo kết quả confirmation. Residual VRG đã không qua validation, nên không được gọi là phương pháp đã cải thiện.',
        '',
        '| Nhánh | SSIM ↑ | KL ×1000 ↓ | PQ ↑ | Vượt biên trước clamp (%) |',
        '|---|---:|---:|---:|---:|']
    for r in summary:
        q=next(p for p in pq if (p['branch'],p['coefficient'])==(r['branch'],r['coefficient']))
        lines.append(f'| {r["branch"]} | {r["ssim"]:.6f} | {r["kl_x1000"]:.6f} | {q["PQ"]:.6f} | {100*r["out_of_range_fraction"]:.5f} |')
    lines+=['','### Mức thay đổi của blend so với SonicMaster','',
        '| Phép đo | Validation: 40 nguồn | Confirmation: 20 nguồn | Quy tắc đã chốt |',
        '|---|---:|---:|---|',
        f'| ΔSSIM | {vstat["delta_ssim"]:+.6f} | {cstat["delta_ssim"]:+.6f} | ≥ +0,01 |',
        f'| CI95% ΔSSIM | {ci(vstat["delta_ssim_CI95_source"])} | {ci(cstat["delta_ssim_CI95_source"])} | Báo bất định, không đổi ngưỡng |',
        f'| ΔPQ | {val["delta_PQ"]:+.6f} | {result["delta_PQ"]:+.6f} | ≥ −0,05 |',
        f'| CI95% ΔPQ | {ci(val["delta_PQ_CI95_source"])} | {ci(result["delta_PQ_CI95"])} | PQ là dự đoán, chưa phải nghe |',
        f'| Suy giảm target chuẩn hóa trung bình | {vguard["average_nonclip_deterioration"]:.6f} | {guard["average_nonclip_deterioration"]:.6f} | ≤ 0,02 |',
        f'| Tăng vượt biên (điểm phần trăm) | {100*vstat["delta_out_of_range_fraction"]:+.5f} | {100*cstat["delta_out_of_range_fraction"]:+.5f} | ≤ +0,1 |',
        '',
        'SSIM mô tả độ giống cấu trúc phổ với bản sạch. PQ dự đoán chất lượng âm thanh. Khi SSIM tăng nhưng PQ giảm hoặc FAD tăng, cần trình bày là sự đánh đổi; không gộp thành một kết luận “tốt hơn” chung. FAD càng thấp càng tốt.',
        '',
        'Quy tắc confirmation giữ nguyên: điểm trung bình phải qua mọi guard; CI95% của ΔSSIM phải nằm trên 0 và cận dưới CI95% của ΔPQ phải ≥ −0,05. Không yêu cầu toàn bộ CI của ΔSSIM nằm trên +0,01. Vì vậy việc qua tiêu chí pilot không chứng minh mức tăng tối thiểu +0,01 với độ tin cậy 95%.',
        '',
        'Mỗi nguồn được trung bình 7 biến thể trước khi gộp; CI95% dùng 2.000 lần bootstrap theo 20 nguồn, seed 20261108. Không coi 140 mẫu là 140 nguồn độc lập.',
        '',
        '### Khả năng giữ tác dụng sửa lỗi','',
        'Mẫu số chuẩn hóa giữ nguyên từ validation. Các giá trị dưới đây tính trên các mẫu mang nhãn thuộc tính đó; phần cải thiện ở thuộc tính này không bù phần xấu đi của thuộc tính khác. Metric clipping chưa giải quyết được loại khỏi guard chính.',
        '',
        '| Thuộc tính | Mẫu/nguồn | Suy giảm chuẩn hóa | Đủ điều kiện guard riêng? |',
        '|---|---:|---:|---|']
    for attr in guard['attributes']:
        if attr['attribute']=='clip':continue
        if attr['n']==0:
            lines.append(f'| {attr["attribute"]} | 0/0 | Không có mẫu | Không |');continue
        deterioration=attr['normalized_deterioration']
        value='Chưa xác định mẫu số' if deterioration is None else f'{deterioration:.6f}'
        eligibility=('Đạt' if deterioration is not None and deterioration<=.05 else 'Không đạt') if attr['eligible'] else 'Không đủ mẫu'
        lines.append(f'| {attr["attribute"]} | {attr["n"]}/{attr["sources"]} | {value} | {eligibility} |')
    lines+=['',
        'Guard riêng chỉ áp dụng khi có ít nhất 10 mẫu và 5 nguồn. Các nhóm nhỏ/vắng mặt không chứng minh được khả năng giữ chất lượng của toàn bộ 19 thuộc tính.',
        '',
        f'Điều kiện CPU theo điểm trung bình: **{"đạt" if result["cpu_pass"] else "không đạt"}**. Điều kiện PQ: **{"đạt" if result["pq_pass"] else "không đạt"}**.',
        '',
        '### Kiểm dữ liệu và giới hạn','',
        f'- Đủ 140 cache; đã đối chiếu {audit["wav_hashes_verified"]} hash WAV và {audit["float_hashes_verified"]} hash float. 560 dòng CPU và 700 dòng PQ đã kiểm coverage/tính hữu hạn/hash PCM.',
        f'- Timing input–VAE: {audit["reliable_windows"]}/{audit["total_windows"]} cửa sổ đủ tương quan; lag đáng tin cậy {audit["reliable_lag_range_samples"]} sample. Mẫu không đạt coverage gốc: {", ".join(audit["uncovered_samples"]) or "không"}.',
        '- Giữ mọi mẫu và mọi gate gốc, không dịch thời gian hoặc cân gain theo clean. Bằng chứng clock không đồng nghĩa VAE giữ nguyên pha.',
        '- Không trùng source ID hoặc clean hash chính xác với validation/reproduction đã kiểm. Chưa kiểm hết bản nhạc gần trùng hoặc lịch sử tiếp xúc ngoài workspace, nên tính độc lập vẫn có điều kiện.',
        '- Cohort nhỏ, PQ là mô hình dự đoán và nghe còn chưa có điểm. Không coi kết quả này là tái lập thêm các baseline của paper.']
    small_alarms=[a for a in guard['attributes'] if a['attribute']!='clip' and not a['eligible']
                  and a['normalized_deterioration'] is not None and a['normalized_deterioration']>.05]
    for a in small_alarms:
        lines+=['',f'Quan sát cần giữ lại: nhóm {a["attribute"]} xấu đi chuẩn hóa {a["normalized_deterioration"]:.6f}, lớn hơn mức 0,05, nhưng chỉ có {a["n"]} mẫu/{a["sources"]} nguồn nên không đủ điều kiện guard riêng đã khóa. Không bỏ nhóm này khỏi báo cáo và không diễn giải kết quả tổng thể thành bảo đảm cho nhóm này.']
    if result['delta_PQ_CI95'][0]<=0<=result['delta_PQ_CI95'][1]:
        lines+=['','CI95% của ΔPQ chứa 0: chưa xác định chắc chiều thay đổi PQ trên tập xác nhận. Cận dưới vẫn cao hơn −0,05, nên qua ngưỡng giảm tối đa của pilot. Đây không phải bằng chứng PQ tăng hoặc hai bản nghe tương đương.']
    fadpath=O/'confirmation_fad/verification.json'
    if fadpath.exists():
        fad=read(fadpath);assert fad['status']=='complete_verified'
        lines+=['','### FAD confirmation sau khóa','',
            'Cùng recipe crop 10 giây có seed theo nguồn như validation; FAD tính toàn nhóm, không trung bình shard. Cohort nhỏ và số nguồn khác validation nên không dùng chênh FAD giữa hai tập làm mức cải thiện.',
            '',
            '| Nhóm | Input ↓ | VAE ↓ | SonicMaster ↓ | Blend 0,1 ↓ | Δ blend−SM |',
            '|---|---:|---:|---:|---:|---:|']
        for group in ['single','double_triple','all']:
            values={r['branch']:r['fad_clap'] for r in fad['results'] if r['group']==group}
            lines.append(f'| {group} | {values["input"]:.6f} | {values["vae"]:.6f} | {values["sonicmaster"]:.6f} | {values["blend"]:.6f} | {values["blend"]-values["sonicmaster"]:+.6f} |')
        lines+=['',
            'Ở cả validation và confirmation, blend có FAD thấp hơn SonicMaster trong nhóm một suy giảm, nhưng cao hơn trong nhóm hai/ba suy giảm. FAD gộp tất cả hơi tăng ở validation và hơi giảm ở confirmation. Đây là quan sát mô tả trên hai cohort nhỏ; chưa có CI FAD và không kết luận cải thiện FAD tổng quát.',
            '',
            f'Đã kiểm {fad["rows"]} hash PCM và {fad["embeddings"]} embedding; tái tính 12 FAD toàn nhóm bằng công thức SVD độc lập. Crop 10 giây không đánh giá hết đoạn 30 giây hoặc toàn bài.']
    else:lines+=['','FAD confirmation: chưa hoàn tất kiểm chứng; không dùng để chọn lại hệ số.']
    ready=(O/'listening_confirmation/verification.json').exists()
    qa_path=O/'listening_confirmation/file_qa.json'
    qa=read(qa_path) if qa_path.exists() else {}
    lines+=['','### Nghe và bước còn lại','',
        ('Bộ nghe 12 mẫu đã chọn trước, 60 WAV, đã sẵn sàng tại artifacts/10_vrg_pilot/listening_confirmation/LISTEN.html. A/B giấu danh tính; clean/input/VAE là tham chiếu. File nghe giữ đúng PCM đã chấm, không normalize riêng từng bản.'
         if ready else 'Bộ nghe 12 mẫu đã chọn trước đang được chuẩn bị.'),
        '',
        'Chưa có nhận xét nghe cho các mẫu này. Không chuyển nhận xét “chỉ khác âm lượng” từ pilot nối đoạn sang đây. Người nghe có thể trả lời không nhận ra khác biệt hoặc không đánh giá được.',
        '',
        ('Đã kiểm đủ 60 file/hash, thời lượng WAV và cú pháp JavaScript. Trình duyệt của công cụ chặn file://, nên chưa kiểm trực tiếp giao diện/phát âm thanh; người dùng cần mở LISTEN.html trên máy và nghe xác nhận.'
         if qa.get('status')=='files_and_javascript_verified_browser_preview_blocked' else 'Trạng thái kiểm file/giao diện được ghi riêng trong listening_confirmation/file_qa.json.'),
        '',
        'Không tự huấn luyện backbone/mask, không chạy SC203 hoặc mở rộng 7.000 mẫu. Nếu muốn một phương pháp mới, cần giả thuyết và thí nghiệm mới; không dùng confirmation đã mở để tinh chỉnh rồi tiếp tục gọi là test độc lập.',
        '',
        'Bằng chứng: confirmation_cache/confirmation_lock.json; confirmation_analysis/{cache_audit,scores,summary,target_guards,pq_verification,pq_summary,confirmation_result}.json; confirmation_fad/verification.json. Các đường dẫn này thuộc artifacts/10_vrg_pilot.']
    text='\n'.join(lines)+'\n';(A/'REPORT_VI.md').write_text(text,encoding='utf-8')
    fig,axes=plt.subplots(1,2,figsize=(10,3.8))
    for ax,label,values,intervals,threshold in [
        (axes[0],'SSIM change',[vstat['delta_ssim'],cstat['delta_ssim']],[vstat['delta_ssim_CI95_source'],cstat['delta_ssim_CI95_source']],.01),
        (axes[1],'PQ change',[val['delta_PQ'],result['delta_PQ']],[val['delta_PQ_CI95_source'],result['delta_PQ_CI95']],-.05)]:
        for i,(value,interval) in enumerate(zip(values,intervals)):
            ax.errorbar(value,i,xerr=[[value-interval[0]],[interval[1]-value]],fmt='o',capsize=5,color=['#2c7cb5','#dc7934'][i])
        ax.axvline(0,color='#888',linewidth=.8)
        ax.axvline(threshold,color='#333',linestyle='--',label='locked guard')
        ax.set(yticks=[0,1],yticklabels=['Validation (40)','Confirmation (20)'],xlabel=label,ylim=(-.5,1.5))
        ax.grid(axis='x',alpha=.2)
        ax.legend(loc='lower left',fontsize=8)
    axes[0].set_xticks([0,.005,.01,.015])
    axes[1].set_xticks([-.05,-.025,0])
    fig.suptitle('Fixed blend 0.1: source-paired effects and 95% bootstrap intervals')
    fig.tight_layout();fig.savefig(A/'confirmation_comparison.png',dpi=160);plt.close(fig)
    diary=R/'SONICMASTER_DIARY.md';old=diary.read_text(encoding='utf-8')
    marker='<!-- vrg-confirmation-result:'+sha(A/'confirmation_result.json')+' -->'
    if marker not in old:
        entry=(f'\n\n### Kết quả confirmation một lần — {now}\n\n{marker}\n\n'
            +outcomes[result['status']]+f' ΔSSIM={result["ssim_gain"]:+.6f}, CI95%{ci(result["ssim_gain_CI95"])}; '
            +f'ΔPQ={result["delta_PQ"]:+.6f}, CI95%{ci(result["delta_PQ_CI95"])}. '
            +f'Suy giảm target chuẩn hóa trung bình={result["mean_target_deterioration"]:.6f}; '
            +'thuộc tính đủ mẫu không đạt: '+(', '.join(result['failed_represented_attributes']) or 'không')+'.\n\n'
            +'Đã kiểm 140 mẫu/20 nguồn, 560 WAV + 140 float hash, 560 điểm CPU + 700 dòng PQ. Giữ nguyên hệ số/mẫu số/ngưỡng; không loại mẫu và không căn chỉnh theo clean. '
            +'Nghe còn pending; không khẳng định chất lượng cảm nhận tốt hơn. Chi tiết và giới hạn ở VRG_PILOT_REPORT.md.\n')
        diary.write_text(old+entry,encoding='utf-8')
    print('CONFIRMATION REPORT UPDATED',result['status'],now)
if __name__=='__main__':main()
