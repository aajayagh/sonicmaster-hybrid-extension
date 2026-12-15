"""Display audited, paired R16 data. No scoring or model fitting."""
from .audit import hold
from .audit16 import check_result, comparisons
from .report13 import decision, fad_intervals, fmt, interval
from .round16 import RENDERS, RUN, PROOF, read, digest
from scripts.v37.remote import check


def create(data, spec, rec):
    names = spec['alternatives']
    assert data['protocol']==rec['protocol']==PROOF and rec['jobs'][-1]['proof']['payload']==digest(RUN/'result.json')
    assert len(rec['jobs'])==17 and data['technical']['passed'] and data['decision']['status']=='review_required'
    check_result(data,spec)
    assert names==['n100k5','h100k5'] and set(names)<=set(RENDERS)
    lines = ['# R16 · Phụ lục số liệu phát triển','',
             '[Giao thức](protocol.json) · [Kết quả gốc](result.json) · [Biên nhận](receipts.json) · [Mọi hệ](policies.csv)','',
             f"{data['clips']} đoạn từ {data['sources']} bản thu. Bootstrap ghép theo nguồn với {data['draws']} lượt, seed {data['seed']}. Giữ mọi nguồn trong điểm chính. KTC 95% trong bảng so khớp chỉ bao gồm các lượt có miền giao. Dấu — biểu thị không có ước lượng. Cận quyết định tính cả lượt thiếu miền và điều chỉnh trên hai ứng viên, chỉ dùng biên đầy đủ.",
             '', '## So tại cùng mức PQ', '',
             'M1 dùng các mức cường độ cố định. Biên đầy đủ dùng mọi cặp trong tập đối chứng đã đăng ký. Tỷ trọng là xác suất ở đầu phải. Cột bỏ nguồn đếm dấu dương, dấu không dương và trường hợp ngoài miền. Trạng thái từng đầu mút dùng cổng điểm riêng của hệ đó.','']
    def row(*fields):
        lines.append('| '+' | '.join(map(str,fields))+' |')
    def header(*names):
        row(*names)
        row(*(['---']*len(names)))
    header('Ứng viên','Giữ','Cổng điểm','Mốc','ΔSSIM [KTC]','Lượt có giao','Cận dưới','Trái','Phải','Tỷ trọng','Bỏ nguồn + / ≤0 / —')
    for a in names:
        for key in ('simple','m1'):
            q = data['matched'][a][key]
            out = list(q['leave_source_out'].values())
            mix = q['mixture']
            def endpoint(side):
                if mix is None:
                    return '—'
                arm = mix[side]
                return arm+' ('+decision(data['gates'][arm])+')'
            counts = (sum(x is not None and x>0 for x in out),
                      sum(x is not None and x<=0 for x in out),out.count(None))
            assert sum(counts)==data['sources']
            row(a,fmt(1.),decision(data['gates'][a]),'đầy đủ' if key=='simple' else 'M1',
                interval(q['estimate'],q['conditional_ci95']),q['valid_draws'],fmt(q['conservative_lower']),
                endpoint('left'),endpoint('right'),fmt(mix['prob_right'] if mix else None),' / '.join(map(str,counts)))

    lines.extend(['','## Hiệu ghép cặp trực tiếp','',
                  'Mọi phương pháp mới đều sửa toàn đoạn. n100k5 chỉnh về trung vị, h100k5 chỉ can thiệp ngoài hai phân vị dự đoán. onlyx16 và onlys16 chỉ thay đầu vào của mạng mới. fixed16 giữ cùng tâm, lấy trung bình độ rộng từng phía theo thời gian. Mỗi ô lấy điểm ứng viên trừ đối chứng. Các khoảng trực tiếp chỉ mang tính mô tả.',
                  '', 'FAD dùng embedding gộp. Bảng ghi chênh lệch quan sát và khoảng bootstrap phân vị ghép cặp. [Bảng FAD](fad_intervals.csv) giữ thêm BCa, tâm và khoảng báo cáo khi phải dùng jackknife.',''])
    header('Luật','Đối chứng','ΔPQ','ΔSSIM','ΔKL × 1000','ΔFAD [phân vị]')
    for a in names:
        for b in ['A0','M0','t50k0',*comparisons(spec,a)]:
            contrasts = data['paired_contrasts'][a+'_minus_'+b]
            fad=contrasts['fad_clap']
            row(a,b,*(interval(contrasts[m]['estimate'],contrasts[m]['ci95'])
                      for m in ('pq','ssim','kl1000')),
                interval(fad['estimate'],fad['paired_percentile_ci95']))
    reverb=data['reverb']
    lines.extend(['','### Nhóm có vang','',
                  f"{reverb['clips']} đoạn từ {reverb['sources']} nguồn. Hiệu ghép cặp với A0, chỉ phân tích phụ.",''])
    header('Luật','ΔPQ','ΔSSIM')
    for a in names:
        d=reverb['paired_vs_A0'][a]
        row(a,*(interval(d[m]['estimate'],d[m]['ci95']) for m in ('pq','ssim')))

    lines.extend(['','## Thuộc tính và độ nhạy','',
                  'Mỗi tỷ số là tổng chênh lệch sai số của hệ so với A0 chia cho tổng sai số đầu vào. Cột đảo ghi số lần đổi kết luận guard khi bỏ một nguồn. Chỉ guard đủ số lượng mới vào quyết định. Giữ cả hàng không đủ số lượng nếu có.',''])
    header('Luật','Thuộc tính','Nguồn','Đoạn','Đủ mẫu','Tỷ số [KTC]','Trượt','Đảo','Thiếu khi bỏ nguồn')
    for a in names:
        for k,r in sorted(data['guards'][a].items()):
            row(a,k,r['sources'],r['n'],'có' if r['eligible'] else 'không',interval(r['guard'],r['ci95']),
                'có' if r['violated'] else 'không',r['flips'],r['loo_undefined'])
    lines.extend(['','### Thay đổi quyết định tuyệt đối',''])
    header('Luật','Đầy đủ','Số lượt khác quyết định','Nguồn và kết quả khi bỏ')
    for a in names:
        base = data['gates'][a]
        changed = [s+' ('+decision(f)+')' for s,f in sorted(data['leave_source_out'][a].items())
                   if decision(f)!=decision(base)]
        row(a,decision(base),len(changed),', '.join(changed) or '—')

    lines.extend(['','## Thành phần của phép sửa','',
                  'Từng hiệu ứng được kiểm lại từ cặp tương ứng. Cận dưới dương ở cùng PQ là điều kiện riêng. Không suy từ cận đó rằng độ rộng đã được hiệu chuẩn.',''])
    header('Phép so','Đầu ra','Đối chứng','ΔPQ','ΔSSIM','ΔKL × 1000','ΔFAD')
    for k,v in data['importance'].items():
        row(k,*v['arms'],*(fmt(v['difference'][m]) for m in ('pq','ssim','kl1000','fad_clap')))
    lines.extend(['','## Ba bộ dự báo ở epoch cuối',''])
    header('Bộ dự báo','Nguồn','Đoạn','Tham số','Bước','Giây GPU','SHA-256')
    for record in rec['jobs'][:3]:
        fit=record['proof']
        row(fit['role'],fit['sources'],fit['clips'],fit['parameters'],fit['steps'],fmt(fit['elapsed']),fit['payload'])
    lines.extend(['','SHA-256 kết quả gốc '+digest(RUN/'result.json')+'.',
                  'Không dùng phụ lục này để chọn đối chứng làm ứng viên hoặc để mở tập xác nhận.'])
    return '\n'.join(lines)+'\n'


if __name__=='__main__':
    check()
    assert digest(RUN/'protocol.json')==PROOF
    text = create(read(RUN/'result.json'),read(RUN/'protocol.json'),read(RUN/'receipts.json'))
    hold(RUN/'review_tables.md',text.encode())
    hold(RUN/'fad_intervals.csv',fad_intervals(read(RUN/'result.json')).encode())
    print('Checked tables',digest(RUN/'review_tables.md'),digest(RUN/'fad_intervals.csv'))
