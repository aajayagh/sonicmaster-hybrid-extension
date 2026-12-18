"""Refresh project milestones from verified artifacts, without opening confirmation."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib
import json

R = Path('D:/SonicMaster_Reproducing')
O = R / 'artifacts/10_vrg_pilot'
A = O / 'selection_analysis'
P = O / 'selection_pq'


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    now = datetime.now(timezone.utc)
    local = now.astimezone(timezone(timedelta(hours=7))).strftime('%d/%m/%Y %H:%M')
    cpu = read(A / 'cpu_verification.json')
    assert cpu['status'] == 'passed'
    assert cpu['grid_sha256'] == sha(A / 'grid_scores.json')
    assert cpu['shortlist_sha256'] == sha(A / 'cpu_shortlist.json')
    decision = read(A / 'validation_decision.json') if (A / 'validation_decision.json').exists() else None
    pqstatus = read(P / 'status.json')
    status = read(O / 'status.json')
    status.update(updated_utc=now.isoformat(), selection_scoring=read(A / 'grid_status.json'),
                  candidate_scoring='selection_complete', cpu_selection=read(A / 'cpu_shortlist.json'),
                  selection_PQ=pqstatus)
    pending = 'PQ selection đang chạy; chưa chọn hệ số, confirmation20 chưa mở.'
    if decision is None:
        status['status'] = 'running' if pqstatus['status'] in ['running', 'queued', 'submitted'] else 'partial'
    else:
        verification = read(A / 'pq_verification.json')
        assert verification['status'] == 'complete_verified'
        assert verification['remote_rows_sha256'] == sha(P / 'download/vrg_selection_pq/per_sample.json')
        assert decision['pq_verification_sha256'] == sha(A / 'pq_verification.json')
        assert decision['cpu_shortlist_sha256'] == sha(A / 'cpu_shortlist.json')
        status.update(selection_PQ_verification=verification, validation_decision=decision)
        if decision['selected']:
            frozen = read(A / 'selected_coefficients_lock.json')
            assert frozen['validation_decision_sha256'] == sha(A / 'validation_decision.json')
            status['status'] = 'validation_complete_confirmation_pending'
            pending = 'PQ selection đã kiểm chứng; đã khóa hệ số qua validation, confirmation20 chưa chạy.'
        else:
            assert not (A / 'selected_coefficients_lock.json').exists()
            status['status'] = 'complete_validation_negative'
            pending = 'PQ selection đã kiểm chứng; không hệ số nào qua đủ guard. Dừng scalar pilot; không mở confirmation/FAD hoặc học mask.'
    status['confirmation'] = 'not_run' if not (O / 'confirmation_analysis/status.json').exists() else read(O / 'confirmation_analysis/status.json')
    if (O / 'confirmation_cache/status.json').exists():
        confirmation=read(O / 'confirmation_cache/status.json')
        status['confirmation_cache']=confirmation
        if status['confirmation']=='not_run':
            status['confirmation']='cache_'+confirmation['status']
        status['status']='confirmation_in_progress'
        pending='PQ selection đã kiểm chứng; khóa blend0,1. Confirmation20/140 đã mở sau khóa; cache: '+confirmation['status']+'.'
    if (O / 'selection_fad/verification.json').exists():
        status['selection_FAD']=read(O / 'selection_fad/verification.json')
    if (O / 'confirmation_analysis/confirmation_result.json').exists():
        status['confirmation_result']=read(O / 'confirmation_analysis/confirmation_result.json')
        status['status']='confirmation_quantitative_complete_secondary_pending'
        pending='Đã có kết quả confirmation20/140 của blend0,1; không chỉnh lại hệ số. Xem báo cáo và status để biết FAD/nghe còn pending.'
    if (O / 'confirmation_fad/verification.json').exists():
        status['confirmation_FAD']=read(O / 'confirmation_fad/verification.json')
        if 'confirmation_result' in status:
            status['status']='complete_quantitative_listening_pending'
            pending='Validation40 và confirmation20 của blend0,1 đã hoàn tất metric/PQ/FAD; nghe còn pending. Residual không qua validation.'
    (O / 'status.json').write_text(json.dumps(status, indent=2), encoding='utf-8')

    plan = R / 'docs/investigations/PLAN_CLIP_JOINS_VRG.md'
    lines = plan.read_text(encoding='utf-8').splitlines()
    indices = [i for i, line in enumerate(lines) if line.startswith('Ngày:')]
    assert len(indices) == 1
    phase = ('QUANTITATIVE_COMPLETE_LISTENING_PENDING' if status['status']=='complete_quantitative_listening_pending'
             else 'VALIDATION_NEGATIVE_LISTENING_PENDING' if decision is not None and not decision['selected'] else 'IN_PROGRESS')
    lines[indices[0]] = (f'Ngày: {local} (giờ Việt Nam). Trạng thái: {phase}. '
        'A audit/supplement hoàn tất. B full12 và đối chứng âm lượng/xuất WAV hoàn tất; nghe chi tiết còn pending, không mở rộng joins. '
        'C đã kiểm cache280/40 nguồn (1120WAV+280float) và 3640 dòng điểm CPU; giữ nguyên3 mẫu low-correlation và gate gốc=false. '
        + pending + ' Kế hoạch gốc dưới đây được giữ; thay đổi ghi trong amendments và SELECTION_IMPLEMENTATION_LOCK.md. '
        'Xem artifacts/10_vrg_pilot/status.json và SONICMASTER_DIARY.md.')
    plan.write_text('\n'.join(lines)+'\n', encoding='utf-8')

    observations = R / 'docs/investigations/OBSERVATIONS_REPRODUCE_SONICMASTER.md'
    text = observations.read_text(encoding='utf-8')
    marker = '## Các thí nghiệm mở rộng sau reproduction'
    if marker not in text:
        text += ('\n'+marker+'\n\nCác báo cáo sau dùng cohort và giao thức mở rộng riêng; không thay số liệu reproduction 1.400 mẫu ở trên.\n\n'
                 '- [Audit clipping](CLIP_AUDIT_REPORT_V2.md): kiểm công thức và phần chênh chưa giải thích.\n'
                 '- [Pilot toàn bài và vùng nối](JOIN_PILOT_REPORT.md): timeline và quyết định không mở rộng theo endpoint đã khóa.\n'
                 '- [Đối chứng âm lượng/xuất WAV](LEVEL_EXPORT_CONTROLS_REPORT.md): kiểm tác động gain và hard clipping lên PQ.\n'
                 '- [Pilot VRG và trộn input](VRG_PILOT_REPORT.md): điểm validation, guard và quyết định sau PQ.\n')
        observations.write_text(text, encoding='utf-8')

    if decision is not None:
        digest = sha(A / 'validation_decision.json')
        marker = '<!-- vrg-validation-decision:'+digest+' -->'
        diary = R / 'SONICMASTER_DIARY.md'
        text = diary.read_text(encoding='utf-8')
        if marker not in text:
            candidate = decision['candidates']
            stats = '; '.join(f"{r['branch']} {r['coefficient']}: ΔPQ={r['delta_PQ']:+.6f}, guardPQ={'đạt' if r['pq_pass'] else 'không đạt'}" for r in candidate)
            conclusion = ('Đã khóa hệ số qua validation; bước tiếp theo là xác nhận một lần trên cohort đã khóa, không chỉnh lại hệ số.'
                          if decision['selected'] else
                          'Không có hệ số nào đạt đủ điều kiện validation. Kết thúc scalar pilot với kết quả âm; không mở confirmation20/140, không chạy FAD cho candidate và không tự huấn luyện mask. Không suy ra mọi phương pháp residual đều vô ích.')
            text += (f'\n\n### Hoàn tất PQ validation và quyết định scalar pilot — {local}\n\n{marker}\n\n'
                f"Đã tải và kiểm {verification['rows']} dòng PQ trên280mẫu/40nguồn, đối chiếu toàn bộ hashPCM, recipe và modelweight. "
                'Các nhánh clean/input/VAE/SonicMaster/blend0,1 dùng cùng support; không inferenceSonicMaster lại. '
                +stats+'. '+conclusion+'\n\n'
                'Residual0,1 vẫn dưới ngưỡngΔSSIM0,01; residual0,25 vẫn vi phạm guarddark. Không sửa grid/ngưỡng sau kết quả. '
                'Nguồn được gộp theo7variants, CI bootstrap2000 theo40nguồn. PQ là dự đoán mô hình; ngheVRG chưa có điểm. '
                'Ba gatecorrelation gốc vẫnfalse, boom thiếu mẫu cho guardriêng, independence bên ngoài chưa xác minh đầy đủ. '
                'Đã cập nhật VRG_PILOT_REPORT.md, status, headerplan và linkobservations; không đổi audio/điểm reproduction gốc.\n')
            diary.write_text(text, encoding='utf-8')
    print('VRG MILESTONES', status['status'], local)


if __name__ == '__main__':
    main()
