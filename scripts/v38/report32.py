"""Export only audited R32 measurements and omission decisions."""
import argparse
import csv
import io
from .audit import require,hold
from .audit32 import FOCUS,ARMS,P,verify_result
from .common import check,digest,read
from .report26 import band,contrast_rows,failures,num,table
from .round32 import RUN,PROOF


def comparisons(data):
    for label,key in (('M1','m1_comparison'),('202 hệ cũ','historical_comparison')):
        for role in ARMS:
            yield label,role,data[key][role]
    yield '204 đối chứng',P,data['matched'][P]['simple']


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
    result='Cần phản biện common32 riêng trước khi xem xét R3.' if proposal else (
        'Không có đề cử. common32 trượt '+', '.join(problems[P])+'.')
    lines=['# R32 · Tác động của một bước chỉnh pha chung','',result,'',
           '[Giao thức](protocol.json) · [Kết quả](result.json) · [Biên nhận](receipts.json) · '
           '[Bỏ từng bản](omissions.csv)','',
           f"{data['sources']} bản, {data['clips']} đoạn, {data['draws']} lượt ghép theo bản, seed {data['seed']}. "
           'Tất cả nguồn có mặt ở điểm chính. Chỉ common32 được xét.','',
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
    lines+=['## Kiểm sau khi xuất PCM24','',
            'Chênh pha được đo với bản sạch. Chi phí thấp hơn ứng với chênh pha nhỏ hơn theo trọng số. '
            'Ghi riêng số đoạn có trọng số bằng không. Đếm mẫu vượt biên trước khi chặn. '
            'Các phép kiểm này chỉ để diễn giải.','']
    rows=[]
    for arm,summary in data['diagnostics']['arms'].items():
        row=summary['means']
        rows.append([arm,*[num(row[k]) for k in ('ipd','covariance','width','peak_change','residual')],
                     summary['clipped'],summary['weightless']])
    lines+=table(['Hệ','Chi phí pha','Ma trận','Độ rộng','Đổi đỉnh','Phần dư','Vượt biên','Trọng số 0'],rows)
    lines+=table(['common32 trừ','Chỉ số','Điểm','KTC95','Bỏ bản nhỏ nhất','Bỏ bản lớn nhất'],
                 ([arm,k,num(r['estimate']),band(r['ci95']),num(r['omit_min']),num(r['omit_max'])]
                  for arm,row in data['diagnostics']['common_minus'].items() for k,r in row.items()))
    subset=data['reverb']
    lines+=['## Nhóm có tiếng vang','',
            f"Chỉ mô tả trên {subset['clips']} đoạn từ {subset['sources']} bản.",'']
    lines+=table(['Hệ trừ A0','Chỉ số','Điểm','KTC95'],
                 ([role,k,num(v['estimate']),band(v['ci95'])]
                  for role,row in subset['paired_vs_A0'].items() for k,v in row.items()))
    lines+=['## Thời lượng','',
            f"Ba phiên riêng tư, {num(rec['cpu_worker_wall_seconds'])} giây CPU theo đồng hồ chương trình, "
            f"{rec['gpu_seconds']} giây GPU. Không tính thời gian xếp hàng.",'']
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
    checks=verify_result(data,cfg)
    for name,raw in export(data,rec,checks).items():
        if args.check:
            require(raw==(RUN/name).read_bytes(),'table drift')
        else:
            hold(RUN/name,raw)
    print('Verified',len(data['paired_contrasts']),'paired contrasts')
