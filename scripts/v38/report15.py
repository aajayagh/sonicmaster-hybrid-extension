"""Display audited, paired R15 data. No scoring or model fitting."""
from .audit import hold
from .audit15 import check_result, comparison_grid, DIRECT
from .report13 import decision, fad_intervals, fmt, interval
from .round15 import RUN, PROOF, read, digest
from scripts.v37.remote import check


def create(data, spec, rec):
    names = spec['alternatives']
    assert data['protocol']==rec['protocol']==PROOF and rec['jobs'][-1]['proof']['payload']==digest(RUN/'result.json')
    assert len(rec['jobs'])==15 and data['technical']['passed'] and data['decision']['status']=='review_required'
    check_result(data,spec)
    assert names==[row[-1] for row in comparison_grid(spec)]
    def kept(arm):
        return 1. if arm in DIRECT else data['coverage'][arm]
    lines = ['# R15 · Phụ lục số liệu phát triển','',
             '[Giao thức](protocol.json) · [Kết quả gốc](result.json) · [Biên nhận](receipts.json) · [Mọi hệ](policies.csv)','',
             f"{data['clips']} đoạn từ {data['sources']} bản thu. Bootstrap ghép theo nguồn với {data['draws']} lượt, seed {data['seed']}. Giữ mọi nguồn trong điểm chính. KTC 95% trong bảng so khớp chỉ bao gồm các lượt có miền giao. Dấu — biểu thị không có ước lượng. Cận quyết định tính cả lượt thiếu miền và điều chỉnh trên năm ứng viên, chỉ dùng biên đầy đủ.",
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
            row(a,fmt(kept(a)),decision(data['gates'][a]),'đầy đủ' if key=='simple' else 'M1',
                interval(q['estimate'],q['conditional_ci95']),q['valid_draws'],fmt(q['conservative_lower']),
                endpoint('left'),endpoint('right'),fmt(mix['prob_right'] if mix else None),' / '.join(map(str,counts)))

    lines.extend(['','## Hiệu ghép cặp trực tiếp','',
                  'Mỗi ô là hiệu ứng viên trừ đối chứng trên cùng nguồn. Bốn ngưỡng giữ cùng quyết định theo utility. Ở hàng luôn áp dụng, mỗi hệ dùng đầu ra trực tiếp cho mọi đoạn. Hai lượt lấy trung bình của đầu ra gốc và một phép biến đổi sau khi hoàn nguyên. Anchor lấy trung bình của đầu ra gốc và trung bình nhóm. Chỉ g dùng trung bình nhóm đều sau đó hiệu chỉnh. Các khoảng này chỉ để mô tả.',
                  '', 'FAD dùng embedding gộp. Bảng ghi chênh lệch quan sát và khoảng bootstrap phân vị ghép cặp. [Bảng FAD](fad_intervals.csv) giữ thêm BCa, tâm và khoảng báo cáo khi phải dùng jackknife.',''])
    header('Luật','Đối chứng','ΔPQ','ΔSSIM','ΔKL × 1000','ΔFAD [phân vị]')
    for group in comparison_grid(spec):
        a=group[-1]
        for b in ['A0','M0','t50k0',*group[:-1]]:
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

    lines.extend(['','## Ảnh hưởng của phương pháp và ngưỡng','',
                  'Mỗi ô ghi điểm và phần tương tác đã trừ hai hiệu ứng biên trong ngoặc. Các trung bình là mô tả lưới đăng ký, không dùng để chọn thêm ngưỡng.',''])
    grid = data['importance']
    assert grid['arms']==comparison_grid(spec)
    header('Đại lượng','Ngưỡng %','Tĩnh','Một dải','Giảm','R13','Đổi dấu','Đổi kênh','Cả hai','Anchor','Nhóm','Trung bình')
    for field,table in grid['effects'].items():
        for i,t in enumerate([*spec['cutoffs'],'Luôn áp dụng']):
            cells = []
            for j,a in enumerate(grid['arms'][i]):
                score = table['cells'][i][j]
                expected = kept(a) if field=='coverage' else data['systems'][a][field]
                assert score==expected
                cells.append(fmt(score)+' ('+fmt(table['interaction'][i][j])+')')
            row(field,t,*cells,fmt(table['cutoff'][i]))
        row(field,'Trung bình',*map(fmt,table['method']),'—')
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
