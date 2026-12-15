"""Turn the audited R13 record into a readable appendix without estimating new scores."""
import csv
import io
import math
from .audit import hold
from .audit13 import check_result
from .round13 import RUN, PROOF, read, digest
from scripts.v37.remote import check


def fmt(x):
    if x is None:
        return '—'
    assert math.isfinite(x)
    return f'{x:.6f}'.replace('.',',').replace('-','−')


def interval(point, limits):
    if limits is None:
        return fmt(point)+' [—]'
    assert limits[0]<=limits[1]
    return fmt(point)+' ['+' … '.join(map(fmt,limits))+']'


def decision(flags):
    failures = [k.upper() for k in ('pq','ssim','kl') if not flags[k]]+flags['violations']
    assert flags['passed']==(not failures)
    return ', '.join(failures) if failures else 'đạt'


def create(data, spec, rec):
    names = spec['alternatives']
    assert data['protocol']==rec['protocol']==PROOF and rec['jobs'][-1]['proof']['payload']==digest(RUN/'result.json')
    assert len(rec['jobs'])==19 and data['technical']['passed'] and data['decision']['status']=='review_required'
    check_result(data,spec)
    lines = ['# R13 · Phụ lục số liệu phát triển','',
             '[Giao thức](protocol.json) · [Kết quả gốc](result.json) · [Biên nhận](receipts.json) · [Mọi hệ](policies.csv)','',
             f"{data['clips']} đoạn từ {data['sources']} bản thu. Bootstrap ghép theo nguồn với {data['draws']} lượt, seed {data['seed']}. Giữ mọi nguồn trong điểm chính. KTC 95% trong bảng so khớp chỉ bao gồm các lượt có miền giao. Dấu — biểu thị không có ước lượng. Cận quyết định tính cả lượt thiếu miền và điều chỉnh trên bốn ứng viên, chỉ dùng biên đầy đủ.",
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
            row(a,fmt(data['coverage'][a]),decision(data['gates'][a]),'đầy đủ' if key=='simple' else 'M1',
                interval(q['estimate'],q['conditional_ci95']),q['valid_draws'],fmt(q['conservative_lower']),
                endpoint('left'),endpoint('right'),fmt(mix['prob_right'] if mix else None),' / '.join(map(str,counts)))

    lines.extend(['','## Hiệu ghép cặp trực tiếp','',
                  'Mỗi ô là ứng viên trừ hệ so sánh trên cùng dữ liệu, kèm KTC 95%. FAD dùng embedding gộp. Mức t là chỉnh tĩnh, v là một dải và w chỉ giảm công suất ở từng dải. Các hệ mới gồm c dùng mức trung bình theo dải, e dùng đặc trưng của E, i lấy trung bình dự báo theo thời gian, y học từ X, S và E. Cùng ngưỡng trả về A0. Các khoảng trực tiếp có tính mô tả.',''])
    header('Luật','Đối chứng','ΔPQ','ΔSSIM','ΔKL × 1000','ΔFAD')
    for a in names:
        for b in ['A0','M0','t50k0',*[(prefix+a[1:]) for prefix in 'tvwcei']]:
            contrasts = data['paired_contrasts'][a+'_minus_'+b]
            row(a,b,*(interval(contrasts[m]['estimate'],contrasts[m]['ci95'])
                      for m in ('pq','ssim','kl1000','fad_clap')))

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
    assert grid['arms']==[[f'{code}{t}k5' for code in 'tvwceiy'] for t in spec['cutoffs']]
    header('Đại lượng','Ngưỡng %','Tĩnh','Một dải','Giảm','Hằng','Chỉ E','Theo đoạn','Đầy đủ','Trung bình')
    for field,table in grid['effects'].items():
        for i,t in enumerate(spec['cutoffs']):
            cells = []
            for j,a in enumerate(grid['arms'][i]):
                score = table['cells'][i][j]
                expected = data['coverage'][a] if field=='coverage' else data['systems'][a][field]
                assert score==expected
                cells.append(fmt(score)+' ('+fmt(table['interaction'][i][j])+')')
            row(field,t,*cells,fmt(table['cutoff'][i]))
        row(field,'Trung bình',*map(fmt,table['method']),'—')
    lines.extend(['','SHA-256 kết quả gốc '+digest(RUN/'result.json')+'.',
                  'Không dùng phụ lục này để chọn đối chứng làm ứng viên hoặc để mở tập xác nhận.'])
    return '\n'.join(lines)+'\n'


def fad_intervals(data):
    """Both the empirical difference and the actual center used for each interval."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(['contrast','difference','bca_low','bca_high','method','interval_center',
                     'reported_low','reported_high','delete_groups','paired_draws','percentile_low','percentile_high'])
    for name, pair in data['paired_contrasts'].items():
        f = pair['fad_clap']
        assert f['valid_draws']==data['draws']
        used = f['method']=='paired delete-group jackknife t'
        assert used or f['method']=='paired source BCa'
        original = f['bca_ci95'] if used else f['ci95']
        center = f['jackknife_estimate'] if used else f['estimate']
        writer.writerow([name, f['estimate'], *(original or ('','')), f['method'], center,
                         *(f['ci95'] or ('','')), f.get('groups',''), f['valid_draws'], *f['paired_percentile_ci95']])
    return out.getvalue()


if __name__=='__main__':
    check()
    assert digest(RUN/'protocol.json')==PROOF
    text = create(read(RUN/'result.json'),read(RUN/'protocol.json'),read(RUN/'receipts.json'))
    hold(RUN/'review_tables.md',text.encode())
    hold(RUN/'fad_intervals.csv',fad_intervals(read(RUN/'result.json')).encode())
    print('Checked tables',digest(RUN/'review_tables.md'),digest(RUN/'fad_intervals.csv'))
