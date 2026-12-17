"""Export only audited R36 measurements and omission decisions."""
import argparse
import csv
import io
from .audit import require,hold
from .audit36 import FOCUS,ARMS,FIXED,P,verify_result
from .common import check,digest,read
from .report26 import band,contrast_rows,failures,num,table
from .round36 import RUN,PROOF


def comparisons(data):
    for label,key in (('M1','m1_comparison'),('211 hệ cũ','historical_comparison')):
        for role in ARMS:
            yield label,role,data[key][role]
    yield '212 đối chứng',P,data['matched'][P]['simple']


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
    result='Cần phản biện agree36 riêng trước khi xem xét R3.' if proposal else (
        'Không có đề cử. agree36 trượt '+', '.join(problems[P])+'.')
    lines=['# R36 · Thời điểm hiệu chỉnh và mức đồng thuận','',result,'',
           '[Giao thức](protocol.json) · [Kết quả](result.json) · [Biên nhận](receipts.json) · '
           '[Bỏ từng bản](omissions.csv)','',
           f"{data['sources']} bản, {data['clips']} đoạn, {data['draws']} lượt ghép theo bản, seed {data['seed']}. "
           'Tất cả nguồn có mặt ở điểm chính. Chỉ agree36 được xét.','',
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
    lines+=['## Phạm vi ghép khi thêm uniform36','',
            'Đối chiếu cùng lượt lấy mẫu. Trong các lượt ghép được ở cả hai tập đối chứng, '
            'ghi riêng mức tăng SSIM của đường biên trên 10⁻⁹ và lần đổi dấu từ trên 10⁻⁹ '
            'xuống dưới −10⁻⁹. Cột sát 0 đếm lượt có ít nhất một hiệu trong khoảng ±10⁻⁹.','']
    lines+=table(['Cả hai','Mới có nghiệm','Cả hai thiếu','Biên tăng','Đổi dấu','Sát 0'],
                 [[s[k] for k in ('both','added','neither','higher','reversed','boundary')]])
    lines+=['## Sai số và mức hiệu chỉnh','',
            'Sai số RMS chia cho RMS bản sạch và sai số độ rộng dùng tệp đã xuất. '
            'Dịch đỉnh là mức thay đổi tuyệt đối lớn nhất so với free29 trước khi xuất, lấy trung bình '
            'theo đoạn. Vượt biên đếm các mẫu ngoài khoảng ghi được, riêng với tỷ số thuộc tính clip.','']
    diag=data['diagnostics']
    rows=[]
    for arm in (FIXED,*ARMS):
        entry=diag['arms'][arm]
        row=entry['means']
        rows.append([arm,*[num(row[k]) for k in ('nrmse','width','peak_change')],entry['clipped']])
    lines+=table(['Hệ','Sai số RMS chuẩn hóa','Sai số độ rộng','Dịch đỉnh','Vượt biên'],rows)
    lines+=['## Đối chứng năng lượng theo đoạn','',
            f"Đã kiểm {diag['energy_pairs']} cặp. Chênh lệch lớn nhất giữa hai năng lượng cập nhật "
            f"chia cho năng lượng cập nhật đầy đủ trước ép kiểu là {diag['maximum_energy_error']:.5e}. "
            'Khi năng lượng đầy đủ bằng 0, cả hai thay đổi đều bằng 0. '
            'Hệ số cố định c phụ thuộc đoạn. w là trọng số theo thời gian được dùng để tính c và để '
            'áp dụng trực tiếp trong agree36. Không suy ra hai đầu ra cùng PQ.','']
    details=diag['arms'][P]
    rows=[[*[num(details['controller'][k]) for k in ('uniform','mean_gate','variation','displacement',
                                                        'full_displacement')],
           *[details['counts'][k] for k in ('knots','zero','silent')]]]
    lines+=table(['c TB','w TB','Độ lệch chuẩn w TB','RMS cập nhật TB','RMS đầy đủ TB',
                  'Nút','Nút w=0','Nút E=0'],rows)
    delta=diag['agree_minus']
    lines+=table(['agree36 trừ','Chỉ số','Điểm','KTC95','Bỏ bản nhỏ nhất','Bỏ bản lớn nhất'],
                 ([arm,k,num(r['estimate']),band(r['ci95']),num(r['omit_min']),num(r['omit_max'])]
                  for arm,row in delta.items() for k,r in row.items()))
    helpful=delta['uniform36']['nrmse']['ci95'][1]<0
    lines+=[('Cận trên với uniform36 âm, đạt điều kiện mô tả giảm sai số RMS chuẩn hóa.' if helpful
            else 'Chưa đạt điều kiện mô tả giảm sai số RMS chuẩn hóa so với uniform36.'),
            'Chỉ số phụ này không quyết định đề cử hoặc cho biết sở thích người nghe.','']
    subset=data['reverb']
    lines+=['## Nhóm có tiếng vang','',
            f"Chỉ mô tả trên {subset['clips']} đoạn từ {subset['sources']} bản.",'']
    lines+=table(['Hệ trừ A0','Chỉ số','Điểm','KTC95'],
                 ([role,k,num(v['estimate']),band(v['ci95'])]
                  for role,row in subset['paired_vs_A0'].items() for k,v in row.items()))
    lines+=['## Thời lượng','',
            f"Ba phiên riêng tư, {num(rec['cpu_worker_wall_seconds'])} giây CPU theo đồng hồ chương trình, "
            f"{rec['gpu_seconds']} giây GPU. Không tính thời gian xếp hàng.",'']
    lines+=['Không huấn luyện thêm. Dùng các dự đoán và trọng số đã cố định trước R36.', '',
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
    require(rec['prior']==data['technical']['prior'] and
            rec['jobs'][-1]['source']['render']==data['technical']['render'],'input binding')
    checks=verify_result(data,cfg)
    for name,raw in export(data,rec,checks).items():
        if args.check:
            require(raw==(RUN/name).read_bytes(),'table drift')
        else:
            hold(RUN/name,raw)
    print('Verified',len(data['paired_contrasts']),'paired contrasts')
