"""Export only audited R35 measurements and omission decisions."""
import argparse
import csv
import io
from .audit import require,hold
from .audit35 import FOCUS,ARMS,FIXED,P,verify_result,verify_fit
from .common import check,digest,read
from .report26 import band,contrast_rows,failures,num,table
from .round35 import RUN,PROOF


def comparisons(data):
    for label,key in (('M1','m1_comparison'),('208 hệ cũ','historical_comparison')):
        for role in ARMS:
            yield label,role,data[key][role]
    yield '210 đối chứng',P,data['matched'][P]['simple']


def omissions(data):
    main=data['matched'][P]['simple']
    for i in range(80):
        key=str(i)
        bits=data['leave_source_out'][P][key]
        yield [i,main['leave_source_out'][key],bits['pq'],bits['ssim'],bits['kl'],
               ' '.join(bits['violations']),bits['passed']]


def display(data,rec,checks):
    problems,proposal=checks
    require(proposal in (None,P),'unregistered proposal')
    result='Cần phản biện share35 riêng trước khi xem xét R3.' if proposal else (
        'Không có đề cử. share35 trượt '+', '.join(problems[P])+'.')
    lines=['# R35 · Dự đoán tỷ lệ công suất mid/side','',result,'',
           '[Giao thức](protocol.json) · [Kết quả](result.json) · [Biên nhận](receipts.json) · '
           '[Bỏ từng bản](omissions.csv)','',
           f"{data['sources']} bản, {data['clips']} đoạn, {data['draws']} lượt ghép theo bản, seed {data['seed']}. "
           'Tất cả nguồn có mặt ở điểm chính. Chỉ share35 được xét.','',
           '## Điểm phát triển','']
    rows=[]
    for role in FOCUS:
        v=data['systems'][role]
        rows.append([role,*[num(v[k]) for k in ('pq','ssim','kl1000','fad_clap')],failures(data['gates'][role])])
    lines+=table(['Hệ','PQ','SSIM','KL × 1.000','FAD','Trạng thái'],rows)
    lines+=['## So tại cùng PQ','',
            'Khoảng chỉ dùng lượt có hỗ trợ. Cận quyết định thay lượt ngoài miền hỗ trợ bằng −2.','']
    rows=[]
    for label,role,q in comparisons(data):
        rows.append([label,role,num(q['estimate']),band(q['conditional_ci95']),q['valid_draws'],
                     num(q['conservative_lower'])])
    lines+=table(['Nhóm','Hệ','ΔSSIM','KTC95','Số lượt có hỗ trợ','Cận'],rows)
    lines+=['## Từng thuộc tính','']
    lines+=table(['Thuộc tính','Đoạn','Bản','Tỷ số','KTC95','Đổi phía khi bỏ bản','Lượt không xác định'],
                 ([tag,row['n'],row['sources'],num(row['guard']),band(row['ci95']),row['flips'],row['undefined']]
                  for tag,row in data['guards'][P].items()))
    lines+=['## Phép so ghép','',
            'FAD được tính từ embedding gộp. Khoảng phân vị dùng hiệu trên từng lượt lấy mẫu.','']
    lines+=table(['Hiệu','Chỉ số','Điểm','Phân vị FAD','Tâm jackknife','KTC95','Phương pháp'],contrast_rows(data))
    s=data['diagnostics']['support_audit']
    lines+=['## Phạm vi ghép khi thêm hai đối chứng','',
            'Đối chiếu cùng lượt lấy mẫu. Trong các lượt ghép được ở cả hai tập đối chứng, '
            'ghi riêng mức tăng SSIM của đường biên trên 10⁻⁹ và lần đổi dấu từ trên 10⁻⁹ '
            'xuống dưới −10⁻⁹. Cột sát 0 đếm lượt có ít nhất một hiệu trong khoảng ±10⁻⁹.','']
    lines+=table(['Cả hai','Mới có nghiệm','Cả hai thiếu','Biên tăng','Đổi dấu','Sát 0'],
                 [[s[k] for k in ('both','added','neither','higher','reversed','boundary')]])
    lines+=['## Kiểm cân bằng và độ rộng','',
            'Hai sai số đo với tệp sạch sau xuất PCM24. Mức dịch đỉnh là giá trị tuyệt đối lớn nhất '
            'của thay đổi từng mẫu so với free29 trước xuất, lấy trung bình theo đoạn. Số mẫu vượt biên '
            'khi ghi khác tỷ số thuộc tính clip. Lệnh bão hòa đếm theo dải và khung trước làm trơn.','']
    rows=[]
    for arm in (FIXED,*ARMS):
        entry=data['diagnostics']['arms'][arm]
        row=entry['means']
        counts=entry.get('counts',{})
        rows.append([arm,*[num(row[k]) for k in ('balance_mae','width','peak_change')],
                     entry['clipped'],counts.get('saturated','—'),counts.get('cells','—')])
    lines+=table(['Hệ','Sai số cân bằng dB','Sai số độ rộng','Dịch đỉnh','Vượt biên','Bão hòa','Số lệnh'],rows)
    delta=data['diagnostics']['share_minus']
    lines+=table(['share35 trừ','Chỉ số','Điểm','KTC95','Bỏ bản nhỏ nhất','Bỏ bản lớn nhất'],
                 ([arm,k,num(r['estimate']),band(r['ci95']),num(r['omit_min']),num(r['omit_max'])]
                  for arm,row in delta.items() for k,r in row.items()))
    helpful=delta['linear35']['balance_mae']['ci95'][1]<0
    lines+=[('Cận trên với linear35 âm, đạt điều kiện mô tả giảm sai số cân bằng.' if helpful
            else 'Chưa đạt điều kiện mô tả giảm sai số cân bằng so với linear35.'),
            'Chỉ số phụ này không quyết định đề cử hoặc cho biết sở thích người nghe.','']
    subset=data['reverb']
    lines+=['## Nhóm có tiếng vang','',
            f"Chỉ mô tả trên {subset['clips']} đoạn từ {subset['sources']} bản.",'']
    lines+=table(['Hệ trừ A0','Chỉ số','Điểm','KTC95'],
                 ([role,k,num(v['estimate']),band(v['ci95'])]
                  for role,row in subset['paired_vs_A0'].items() for k,v in row.items()))
    lines+=['## Thời lượng','',
            f"Năm phiên riêng tư, {num(rec['cpu_worker_wall_seconds'])} giây CPU theo đồng hồ chương trình, "
            f"{rec['gpu_seconds']} giây GPU. Không tính thời gian xếp hàng.",'']
    fit=rec['jobs'][0]['proof']
    lines+=[f"SHA-256 bộ hệ số {fit['payload']}. {fit['sources']} bản học, {fit['clips']} đoạn. "
            f"Mỗi dải có {fit['observations_per_band']} khung học. Hệ số phạt {fit['penalty']}. "
            "Nghiệm giải tích, không khởi tạo ngẫu nhiên.",'',
            'Thời gian lọc là phần xử lý bổ sung của 552 đoạn ngoài kiểm đồng nhất. '
            'Thời gian chấm không gồm chẩn đoán sau xuất. Các phần nằm trong tổng thời gian phiên.','']
    lines+=table(['Phiên','Tổng giây','Lọc bổ sung','Chấm'],(
        [p['role'],num(p['elapsed']),num(p.get('filter_seconds')),num(p.get('score_seconds'))]
        for p in (j['proof'] for j in rec['jobs'])))
    return ('\n'.join(lines)).encode()


def export(data,rec,checks):
    out=io.StringIO()
    writer=csv.writer(out,lineterminator='\n')
    writer.writerow(['omitted_source_index','matched_gap','pq_gate','ssim_gate','kl_gate','failed_attributes','passed'])
    writer.writerows(omissions(data))
    return {'omissions.csv':out.getvalue().encode(),'review_tables.md':display(data,rec,checks)}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    check()
    cfg,rec,data=[read(RUN/(k+'.json')) for k in ('protocol','receipts','result')]
    require(rec['protocol']==PROOF==digest(RUN/'protocol.json') and
            rec['jobs'][-1]['proof']['payload']==digest(RUN/'result.json'),'unverified source')
    require(verify_fit(rec['jobs'][0]['proof'],cfg)==rec['fit']==data['technical']['fit'],'fit binding')
    checks=verify_result(data,cfg)
    for name,raw in export(data,rec,checks).items():
        if args.check:
            require(raw==(RUN/name).read_bytes(),'table drift')
        else:
            hold(RUN/name,raw)
    print('Verified',len(data['paired_contrasts']),'paired contrasts')
