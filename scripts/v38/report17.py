"""Display audited, paired R17 data. No scoring or model fitting."""
from .audit import hold
from .interpret17 import assessments
from .audit17 import check_result, comparisons
from .report13 import decision, fad_intervals, fmt, interval
from .round17 import RENDERS, RUN, PROOF, read, digest
from scripts.v37.remote import check


def create(data, spec, rec):
    names = spec['alternatives']
    assert data['protocol']==rec['protocol']==PROOF and rec['jobs'][-1]['proof']['payload']==digest(RUN/'result.json')
    assert len(rec['jobs'])==14 and data['technical']['passed'] and data['decision']['status']=='review_required'
    check_result(data,spec)
    assert names==['b100k5','e100k5'] and set(names)<=set(RENDERS)
    lines = ['# R17 · Phụ lục số liệu phát triển','',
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
                  'Hai ứng viên ghép kênh hiệu từ cặp không đổi kênh với kênh tổng từ cả bốn dự đoán. b100k5 lấy trung bình dạng sóng. e100k5 gộp công suất phổ riêng ở kênh tổng. Đối chứng reverse17 đảo vai trò hai phép lấy trung bình. power17 gộp công suất nhưng giữ kênh hiệu từ cả bốn dự đoán. teacher17 dùng kênh hiệu của teacher đã căn chỉnh. Tất cả đều áp dụng trên mọi đoạn. Các khoảng là danh nghĩa. Cột FAD dùng khoảng phân vị trên hiệu ghép cặp.',''])
    header('Luật','Đối chứng','ΔPQ','ΔSSIM','ΔKL × 1000','ΔFAD [phân vị]')
    for a in RENDERS:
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
                  'Từng hiệu ứng được kiểm lại từ cặp tương ứng. Cận dưới dương ở cùng PQ là điều kiện riêng. Mức giảm của sai số tuyệt đối chưa cho biết hướng sai lệch của tỷ số stereo.',''])
    header('Phép so','Đầu ra','Đối chứng','ΔPQ','ΔSSIM','ΔKL × 1000','ΔFAD')
    for k,v in data['importance'].items():
        row(k,*v['arms'],*(fmt(v['difference'][m]) for m in ('pq','ssim','kl1000','fad_clap')))
    lines.extend(['','## Tương tác giữa kênh tổng và kênh hiệu','',
                  'Chênh lệch b100k5 trừ g100k5 so với chênh lệch neg trừ reverse17. Tính cả chỉnh phổ và chuẩn hóa sau khi ghép kênh.',''])
    header('Đại lượng','Hiệu của hai hiệu [KTC]')
    for k,v in data['interaction'].items():
        row(k,interval(v['estimate'],v.get('paired_percentile_ci95',v['ci95'])))
    lines.extend(['','## Phân tích không gian','',
                  'loss là phần công suất mất do lấy trung bình, trước chỉnh phổ. raw_p và raw_f đo chênh lệch tỷ số RMS so với bản sạch trước chỉnh phổ. signed, absolute và covariance lần lượt là chênh lệch có dấu, trị tuyệt đối của nó và khoảng cách ma trận phổ so với bản sạch, đo sau khi mã hóa. Dấu âm của signed chỉ tỷ lệ năng lượng kênh hiệu thấp hơn theo RMS. Các hiệu ở nhóm stereo lấy sai số tuyệt đối của bộ chấm. Khoảng và độ nhạy dùng bản thu, không loại nguồn và không ảnh hưởng luật chọn.',''])
    for label,group in data['spatial'].items():
        lines.extend([f"### {label} · {group['clips']} đoạn, {group['sources']} nguồn",''])
        header('Đại lượng','Điểm [KTC]','Thấp nhất khi bỏ một nguồn','Cao nhất')
        for k,v in group['summaries'].items():
            row(k,interval(v['estimate'],v['ci95']),fmt(v['omit_min']),fmt(v['omit_max']))
        lines.append('')
    reading=assessments(data)
    lines.extend(['## Kiểm ba điều kiện diễn giải trên nhóm stereo','',
                  'Mỗi điều kiện sử dụng một khoảng ghép riêng. Không thay thế điều kiện chọn ứng viên.',''])
    header('Đại lượng','Điều kiện nghiêm ngặt','Ước lượng và KTC','Đạt')
    for label,name,criterion in [('Phần mất thêm của kênh hiệu','excess_loss','cận dưới dương'),
                                 ('Độ rộng thô F trừ P','raw_f_minus_p','cận trên âm'),
                                 ('Sai số b100k5 trừ g100k5','b100k5_error_vs_g','cận trên âm')]:
        item=data['spatial']['stereo']['summaries'][name]
        row(label,criterion,interval(item['estimate'],item['ci95']),
            'có' if reading['components'][name] else 'không')
    lines.extend(['',('Đủ ba điều kiện phù hợp với hiện tượng triệt tiêu.' if
                      reading['consistent_with_cancellation'] else
                      'Chưa đủ ba điều kiện để diễn giải theo giả thuyết triệt tiêu.'),
                  'Không suy ra nguyên nhân tại một tầng cụ thể hoặc cảm nhận của người nghe.','',
                  ('e100k5 đủ điều kiện và khoảng SSIM trực tiếp với b100k5 có cận dưới dương.' if
                   reading['power_pooling_support'] else
                   'Chưa đủ điều kiện quy lợi ích cho bước gộp công suất.'),''])
    lines.extend(['## Thời gian cộng thêm','',
                  'Giây CPU theo đồng hồ trong worker, loại tám đoạn kiểm kỹ thuật khỏi hai cột thành phần. Không gộp sinh teacher, chạy mạng, đọc tệp, xuất âm thanh hay chấm vào hai cột đó. Hai cột chấm chính và đo không gian tính đủ 560 đoạn. Chẩn đoán năng lượng trước khi ghép và thời gian đọc dữ liệu vẫn tính trong toàn phiên.',''])
    header('Hệ','Đoạn tính giờ','Ghép kênh','Chỉnh phổ','Chấm chính','Đo không gian','Toàn phiên')
    for record in rec['jobs'][:5]:
        p=record['proof']
        row(p['role'],p['timed_clips'],fmt(p['timing']['cross']),fmt(p['timing']['postprocess']),
            fmt(p['scoring_seconds']),fmt(p['diagnostic_seconds']),fmt(p['elapsed']))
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
