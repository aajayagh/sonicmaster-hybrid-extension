"""Vietnamese observation report from verified full-selection outputs."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import hashlib,json,shutil
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(r'D:\\SonicMaster_Reproducing')
O=R/'artifacts/10_vrg_pilot'
A=O/'selection_analysis'

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def main():
    assert read(A/'grid_status.json')['status']=='complete'
    summary=read(A/'grid_summary.json')
    guards=read(A/'target_guards.json')
    cpu=read(A/'cpu_shortlist.json')
    audit=read(A/'cache_audit.json')
    resolution=read(A/'timing_resolution.json')
    pq=read(A/'pq_summary.json') if (A/'pq_summary.json').exists() else []
    decision=read(A/'validation_decision.json') if (A/'validation_decision.json').exists() else None
    confirmation_path=O/'confirmation_analysis/confirmation_result.json'
    confirmed=read(confirmation_path) if confirmation_path.exists() else None
    base=next(r for r in summary if r['branch']=='sonicmaster')
    clock=datetime.now(timezone(timedelta(hours=7))).strftime('%d/%m/%Y %H:%M')
    lines=['# Pilot residual VRG và trộn input: validation và confirmation' if confirmed else '# VRG: kết quả pilot trên tập validation','',
        f'Cập nhật {clock}, giờ Việt Nam. Đã hoàn tất cache và chấm CPU trên **280 mẫu, từ 40 nguồn nhạc**, mỗi nguồn 7 dạng suy giảm. Đây là thí nghiệm mở rộng sau reproduction, dùng tập validation để chọn hệ số.',
        '',
        '## Đang kiểm chứng điều gì?',
        '',
        'VRG lấy phần chênh giữa input và bản VAE, rồi cộng một phần nhỏ vào SonicMaster. Giả thuyết là phần chênh có thể giúp giữ chi tiết. Nhưng nó cũng có thể chứa lỗi input hoặc khác biệt pha, nên phải đo khả năng sửa lỗi và chất lượng, không chỉ độ giống bản sạch.',
        '',
        '- Input: x; VAE: r; SonicMaster: s.',
        '- VRG residual: s + λ × (x − r).',
        '- Đối chứng blend: (1 − α) × s + α × x.',
        '- Grid đã khóa: 0; 0,1; 0,25; 0,5; 0,75; 1. Hệ số 0 dùng chung baseline. Chưa huấn luyện mô hình.',
        '',
        '## Đã kiểm chứng dữ liệu',
        '',
        f'- Đủ {audit["samples"]} cache, {audit["wav_hashes_verified"]} hash WAV và {audit["float_hashes_verified"]} hash float. Cấu hình/nguồn khớp bản khóa, hệ số 0 tái tạo baseline và blend=1 tái tạo input.',
        f'- Kiểm {audit["total_windows"]} cửa sổ input–VAE: {audit["reliable_windows"]} đủ tin cậy; lag của các cửa sổ này nằm trong {audit["reliable_lag_range_samples"]} sample.',
        f'- Có {len(audit["uncovered_samples"])} mẫu không đạt coverage tương quan gốc: '+', '.join(audit['uncovered_samples'])+'.',
        '- Giữ nguyên gate tương quan gốc và mọi mẫu khó. Quyết định kỹ thuật cho phép chấm công thức không dịch thời gian, dựa trên mapping code, clock probe và audit; không coi VAE đồng nhất pha hoặc khẳng định căn chỉnh tuyệt đối từng sample.',
        '- 3.640 dòng điểm = 280 mẫu × 13 nhánh. Mỗi nguồn được tính trung bình 7 variants trước khi gộp. Không dùng 280 variants như 280 nguồn độc lập.',
        '',
        '## Kết quả',
        '',
        'SSIM cao hơn nghĩa là cấu trúc phổ gần clean hơn; không tự chứng minh nghe hay hơn. KL thấp hơn tốt hơn theo phép đo của paper. “Vượt biên” là tỷ lệ sample-channel float có |y| > 1 trước khi xuất, khác metric clip của paper.',
        '',
        '| Nhánh | Hệ số | SSIM ↑ | ΔSSIM so SM | KL ×1000 ↓ | Vượt biên (%) | PQ ↑ |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for row in summary:
        qp=next((p for p in pq if (p['branch'],p['coefficient'])==(row['branch'],row['coefficient'])),None)
        q='chưa đo' if qp is None else f'{qp["PQ"]:.6f}'
        lines.append(f'| {row["branch"]} | {row["coefficient"] if row["coefficient"] is not None else "—"} | {row["ssim"]:.6f} | {row["delta_ssim"]:+.6f} | {row["kl_x1000"]:.6f} | {100*row["out_of_range_fraction"]:.5f} | {q} |')
    lines+=['','## Kiểm tra điều kiện chọn hệ số','',
        'Ngưỡng đã khóa: ΔSSIM ≥ 0,01; suy giảm target chuẩn hóa trung bình ≤ 0,02; từng thuộc tính đủ mẫu ≤ 0,05; PQ giảm không quá 0,05; tỷ lệ vượt biên không tăng quá 0,1 điểm phần trăm.',
        '',
        'Mẫu số chuẩn hóa là lỗi input trung bình của thuộc tính đó trên validation. Chỉ lấy phần xấu đi dương của từng thuộc tính rồi trung bình; cải thiện ở thuộc tính khác không bù trừ phần xấu đi. Loại metric clip chưa giải quyết khỏi guard này. Thuộc tính phải có ≥10 mẫu và ≥5 nguồn để áp dụng guard riêng; nhóm nhỏ vẫn được báo.',
        '',
        '| Nhánh | Hệ số | Suy giảm target trung bình | Guard CPU | Lý do chưa qua CPU | CI95% của ΔSSIM |',
        '|---|---:|---:|---|---|---|']
    for g in guards:
        value=g['average_nonclip_deterioration']
        causes=[k for k,v in g['flags'].items() if v is not True]
        detail=', '.join(causes) or '—'
        if g['failed_represented_attributes']:
            detail+=': '+', '.join(g['failed_represented_attributes'])
        stat=next(r for r in summary if (r['branch'],r['coefficient'])==(g['branch'],g['coefficient']))
        lo,hi=stat['delta_ssim_CI95_source']
        value_text=f'{value:.6f}' if value is not None else 'chưa xác định mẫu số'
        lines.append(f'| {g["branch"]} | {g["coefficient"]} | {value_text} | {"qua" if g["cpu_pass"] else "chưa qua"} | {detail} | [{lo:+.6f}; {hi:+.6f}] |')
    absent=cpu['absent_attributes']
    under=guards[0]['underrepresented_attributes'] if guards else []
    lines+=['',f'Thuộc tính vắng mặt: {", ".join(absent) or "không"}. Thuộc tính có nhưng chưa đủ subgroup: {", ".join(under) or "không"}. Không suy rộng thành bảo đảm trên toàn bộ 19 thuộc tính.',
            'CI95% dùng 2.000 bootstrap theo nguồn, không thay thế các ngưỡng point-estimate đã khóa. Các mẫu low-correlation vẫn nằm trong toàn bộ bảng; điểm subgroup lưu riêng trong timing_subgroup_scores.json và không được dùng chọn hệ số khác.',
            '',f'Có {len(cpu["shortlist"])} hệ số qua guard CPU. Qua CPU chỉ đủ điều kiện đo PQ, chưa phải được chấp nhận.']
    residual01=next(r for r in summary if r['branch']=='residual' and r['coefficient']==.1)
    residual025=next(r for r in guards if r['branch']=='residual' and r['coefficient']==.25)
    dark=next(r for r in residual025['attributes'] if r['attribute']=='dark')
    blend01=next(r for r in summary if r['branch']=='blend' and r['coefficient']==.1)
    lines+=['','## Các quan sát dễ hiểu','',
        f'- VRG residual hệ số 0,1 có tăng SSIM, nhưng mức tăng {residual01["delta_ssim"]:.6f} thấp hơn mốc 0,01 đã đặt trước. Vì vậy nó chưa qua tiêu chí vận hành của pilot; không diễn giải thành hoàn toàn không có lợi ích.',
        f'- Tăng residual lên 0,25 giúp SSIM tăng rõ hơn, nhưng lỗi ở thuộc tính dark xấu đi chuẩn hóa {dark["normalized_deterioration"]:.6f}, vượt trần 0,05. Nhóm này có {dark["n"]} mẫu/{dark["sources"]} nguồn. Chỉ xem điểm trung bình mọi thuộc tính sẽ bỏ sót đánh đổi này.',
        f'- Blend 0,1 là trộn 90% SonicMaster với 10% input. Nó tăng SSIM {blend01["delta_ssim"]:.6f} và qua các guard CPU. Đây là đối chứng khác với VRG residual; quyết định sau PQ được ghi riêng dưới đây.',
        '- Kết quả trên đủ 40 nguồn khác mức tăng quan sát ở 4 nguồn smoke. Smoke được dùng kiểm quy trình, không dùng quyết định hệ số.',
        '- Input vẫn có SSIM cao hơn SonicMaster trong khi input mang các suy giảm đã tạo. Vì vậy tối đa hóa riêng SSIM có thể kéo output về input chưa được sửa.']
    if pq:
        pq_verification=read(A/'pq_verification.json')
        assert pq_verification['status']=='complete_verified'
        pq_candidate=next(r for r in pq if r['branch']=='blend' and r['coefficient']==.1)
        pq_clean=next(r for r in pq if r['branch']=='clean')
        lines+=['','### So sánh PQ theo nguồn','',
            f'Đã kiểm {pq_verification["rows"]} dòng PQ; mọi hash WAV dùng chấm khớp bản dựng tại máy. Cả năm nhánh dùng cùng support thực tế, xuất clamp → PCM16, không chỉnh gain hoặc pad bên ngoài. PQ clean trung bình: {pq_clean["PQ"]:.6f}.',
            '',
            'CI95% dưới đây dùng 2.000 bootstrap theo 40 nguồn, seed 20261108; là khoảng bất định thăm dò trên validation. PQ là dự đoán của mô hình, chưa phải đánh giá nghe của người dùng.',
            '',
            '| Nhánh | Hệ số | ΔPQ so SM | CI95% nguồn |',
            '|---|---:|---:|---|']
        for row in pq:
            lo,hi=row['delta_PQ_CI95_source']
            lines.append(f'| {row["branch"]} | {row["coefficient"] if row["coefficient"] is not None else "—"} | {row["delta_PQ"]:+.6f} | [{lo:+.6f}; {hi:+.6f}] |')
        lines+=['',f'Blend 0,1 đổi PQ {pq_candidate["delta_PQ"]:+.6f} điểm so với SonicMaster. Điều kiện đã khóa là ΔPQ ≥ −0,05: **{"đạt" if pq_candidate["delta_PQ"]>=-.05 else "không đạt"}**. Ngưỡng này là tiêu chí vận hành pilot, không phải mức khác biệt tai người chắc chắn nghe được.']
    lines+=['','## Kết luận hiện tại','']
    if decision:
        if decision['selected']:
            description=', '.join(f'{r["branch"]} hệ số {r["coefficient"]}' for r in decision['selected'])
            lines.append(f'Các hệ số đạt mọi guard validation và đã khóa để xác nhận: **{description}**. Các bảng trên chỉ là vòng validation; hệ số không được điều chỉnh lại theo confirmation.')
            if confirmed:
                outcomes={'consistent_with_locked_pilot_criteria':'qua các tiêu chí pilot đã khóa',
                          'inconclusive_intervals':'qua các guard điểm trung bình nhưng khoảng bất định chưa rõ',
                          'does_not_replicate_locked_criteria':'không lặp lại đầy đủ các tiêu chí pilot đã khóa'}
                lines.append('Confirmation trên 20 nguồn/140 mẫu đã hoàn tất: **'+outcomes[confirmed['status']]+'**. Bảng confirmation và giới hạn ở cuối báo cáo. Residual VRG không có hệ số qua validation; kết quả blend không phải bằng chứng residual VRG thành công.')
        else:
            lines.append('**Không có hệ số nào đạt đủ các guard validation đã khóa.** Kết quả này không chứng minh mọi cách dùng residual đều vô ích; nó giới hạn kết luận cho scalar VRG và grid/cohort hiện tại. Dừng ở kết quả này, không mở confirmation hoặc tự chuyển sang học mask.')
    elif not cpu['shortlist']:
        lines.append('Không hệ số nào qua đầy đủ guard CPU. Chưa có hệ số được chấp nhận; không mở confirmation. Xem rõ guard thất bại hoặc mẫu số chưa xác định trong bảng trên.')
    else:
        lines.append('Đã có shortlist CPU nhưng còn chờ PQ được tải và đối chiếu. Chưa chọn hệ số cuối cùng và chưa kết luận VRG cải thiện SonicMaster.')
    confirmation=read(O/'confirmation_cache/status.json') if (O/'confirmation_cache/status.json').exists() else None
    confirmation_text=('Confirmation 20 nguồn/140 mẫu đã được mở sau khi khóa hệ số; trạng thái cache: '+confirmation['status']+'.'
                       if confirmation else 'Confirmation 20 nguồn/140 mẫu chưa mở.')
    lines+=['',
        confirmation_text+' Tính độc lập với lịch sử bên ngoài workspace vẫn chưa được xác minh đầy đủ. Chưa có đánh giá nghe cho VRG; không dùng nhận xét nghe của thí nghiệm joins làm kết quả cho VRG.',
        '',
        '## Dữ liệu và khả năng kiểm tra lại','',
        '- selection_analysis/cache_audit.json, timing_resolution.json, timing_forensics.json: integrity và giới hạn timing.',
        '- selection_analysis/scoring_lock.json, grid_scores.json, per_source_scores.json: recipe và điểm.',
        '- selection_analysis/target_guards.json, cpu_shortlist.json: mẫu số, coverage, từng guard và shortlist.',
        '- selection_analysis/pq_verification.json, pq_summary.json, validation_decision.json: có khi bước PQ hoàn tất.',
        '- SCORING_PROTOCOL_V1.md, SELECTION_IMPLEMENTATION_LOCK.md và các AMENDMENT_*: kế hoạch và thay đổi.',
        '- Báo cáo smoke cũ: REPORT_SMOKE28.md. Nhật ký: SONICMASTER_DIARY.md ở thư mục dự án.',
        '',
        'Đường dẫn tương đối trong mục này nằm tại artifacts/10_vrg_pilot. Reproduction 1.400 mẫu và điểm/audio gốc được giữ riêng.']
    fad_path=O/'selection_fad/verification.json'
    if fad_path.exists():
        fad=read(fad_path);assert fad['status']=='complete_verified'
        lines+=['','## FAD bổ sung sau khi khóa hệ số','',
            'Đã kiểm toàn bộ 1.400 hash PCM và 1.160 embedding. FAD dùng LAION-CLAP 1.1.7, cùng checkpoint, cùng support và cùng vị trí crop 10 giây cho các nhánh của một nguồn. Seed crop cố định theo source ID. Đây là phép đo mở rộng có kiểm soát crop; không phải đo toàn bộ 30 giây/toàn bài và không thay số FAD reproduction cũ.',
            '',
            '| Nhóm | N mẫu/nguồn | Input ↓ | VAE ↓ | SonicMaster ↓ | Blend 0,1 ↓ | Δ blend−SM |',
            '|---|---:|---:|---:|---:|---:|---:|']
        for group in ['single','double_triple','all']:
            values={r['branch']:r for r in fad['results'] if r['group']==group}
            baseline=values['sonicmaster'];blend=values['blend']
            lines.append(f'| {group} | {baseline["samples"]}/{baseline["sources"]} | {values["input"]["fad_clap"]:.6f} | {values["vae"]["fad_clap"]:.6f} | {baseline["fad_clap"]:.6f} | {blend["fad_clap"]:.6f} | {blend["fad_clap"]-baseline["fad_clap"]:+.6f} |')
        lines+=['','FAD là khoảng cách phân phối trên toàn nhóm, không trung bình các shard. FAD trên cohort nhỏ có giới hạn; số ở đây chỉ mô tả, không dùng chọn lại hệ số. SSIM tăng không đồng nghĩa mọi metric đều tốt hơn.']
    confirmation_report=O/'confirmation_analysis/REPORT_VI.md'
    if confirmation_report.exists():
        lines+=['','---','',confirmation_report.read_text(encoding='utf-8').strip()]
    if confirmed:
        brief=['## Đọc nhanh','',
            '- Residual VRG: không có hệ số nào qua đủ điều kiện validation trên 40 nguồn. Tăng độ giống phổ có thể làm giảm tác dụng sửa một số loại lỗi.',
            f'- Blend cố định 90% SonicMaster + 10% input: trên 20 nguồn xác nhận, ΔSSIM = {confirmed["ssim_gain"]:+.6f}, ΔPQ = {confirmed["delta_PQ"]:+.6f}. SSIM tăng; PQ trung bình thấp hơn, chưa có bằng chứng nghe tốt hơn.',
            '- Hệ số đã khóa trước confirmation. Đây là pilot thăm dò, không phải một mô hình mới đã được huấn luyện hoặc chứng minh tốt hơn SonicMaster toàn diện.',
            '- Phần tính toán và phần nhận xét nghe được tách riêng. Bộ nghe 12 mẫu đã chuẩn bị; hiện chưa có đánh giá của người nghe.','']
        lines[4:4]=brief
    text='\n'.join(lines)+'\n'
    archive=O/'REPORT_SMOKE28.md'
    if not archive.exists():
        shutil.copyfile(R/'docs/investigations/VRG_PILOT_REPORT.md',archive)
    for p in [R/'docs/investigations/VRG_PILOT_REPORT.md',O/'REPORT_VI.md']:
        p.write_text(text,encoding='utf-8')
    if not decision and not (O/'REPORT_CPU_SELECTION.md').exists():
        (O/'REPORT_CPU_SELECTION.md').write_text(text,encoding='utf-8')
    fig,axes=plt.subplots(1,3,figsize=(13,3.8))
    for family,color in [('blend','#2476b5'),('residual','#d45c2c')]:
        group=sorted([r for r in summary if r['branch']==family],key=lambda r:r['coefficient'])
        axes[0].plot([0]+[r['coefficient'] for r in group],[0]+[r['delta_ssim'] for r in group],'-o',label=family,color=color)
        guard=sorted([r for r in guards if r['branch']==family],key=lambda r:r['coefficient'])
        axes[1].plot([0]+[r['coefficient'] for r in guard],[0]+[r['average_nonclip_deterioration'] for r in guard],'-o',color=color)
        qp=sorted([r for r in pq if r['branch']==family],key=lambda r:r['coefficient'])
        if qp:
            axes[2].plot([0]+[r['coefficient'] for r in qp],[0]+[r['delta_PQ'] for r in qp],'-o',color=color)
    for ax,threshold,title in zip(axes,[.01,.02,-.05],['SSIM gain (higher)','Mean task deterioration (lower)','PQ change (higher)']):
        ax.axhline(threshold,color='#555',linestyle='--',linewidth=1)
        ax.set(title=title,xlabel='Global coefficient')
        ax.grid(alpha=.2)
    if not pq:
        axes[2].set_axis_off()
        axes[2].text(.5,.5,'PQ pending',ha='center',va='center',transform=axes[2].transAxes)
    axes[0].legend()
    fig.suptitle('VRG validation: 40 sources / 280 clips; dashed = locked guard')
    fig.tight_layout()
    fig.savefig(A/'validation_tradeoffs.png',dpi=160)
    plt.close(fig)
    print('VRG VALIDATION REPORT UPDATED',clock)

if __name__=='__main__':
    main()
