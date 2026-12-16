"""Export only audited R31 measurements and omission decisions."""
import argparse
import csv
import io
from .audit import require,hold
from .audit31 import FOCUS,ARMS,P,verify_result
from .common import check,digest,read
from .report26 import band,contrast_rows,failures,num,table
from .round31 import RUN,PROOF


def comparisons(data):
    for label,key in (('M1','m1_comparison'),('198 hệ cũ','historical_comparison')):
        for role in ARMS:
            yield label,role,data[key][role]
    yield '201 đối chứng',P,data['matched'][P]['simple']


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
    result='Cần phản biện joint31 riêng trước khi xem xét R3.' if proposal else (
        'Không có đề cử. joint31 trượt '+', '.join(problems[P])+'.')
    lines=['# R31 · Dự báo mức và chênh lệch có dấu trên lưới phổ','',result,'',
           '[Giao thức](protocol.json) · [Kết quả](result.json) · [Biên nhận](receipts.json) · '
           '[Bỏ từng bản](omissions.csv)','',
           f"{data['sources']} bản, {data['clips']} đoạn, {data['draws']} lượt ghép theo bản, seed {data['seed']}. "
           'Tất cả nguồn có mặt ở điểm chính. Chỉ joint31 được xét.','',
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
    lines+=['## Kiểm phép tích hợp mức và sai phân','',
            'Trị cực đại và số ô vượt giới hạn tính trên lệnh trước khi giới hạn, làm trơn và chuẩn hóa. '
            'Hệ chỉ dùng mức trực tiếp không giải hệ phương trình. Các con số này chỉ giúp kiểm cơ chế.','']
    lines+=table(['Hệ','Phần dư lớn nhất','Đỉnh dB','RMS trung bình','Số ô vượt 4 dB','Số ô'],
                 ([k,format(v['max_normal_error'],'.4g'),num(v['max_raw']),num(v['mean_request_rms']),
                   v['limited'],v['cells']] for k,v in data['diagnostics'].items()))
    lines+=[f"RMS trung bình của chênh lệch giữa hai đường đi quanh một ô trước khi giải là "
            f"{num(data['diagnostics'][P]['mean_cycle_rms'])} dB. "
            f"Độ lệch RMS lớn nhất giữa hai phiên dựng trên cùng đoạn là "
            f"{data['technical']['cycle_difference']:.4g} dB. "
            'Đây là phép kiểm trên yêu cầu đầu vào chung. Chỉ hai hệ có sử dụng sai phân khi tổng hợp.','']
    fit=rec['jobs'][0]['proof']
    lines+=['## Học trên tập train','',
            f"Một khởi tạo, {fit['parameters']} tham số, {fit['epochs']} epoch, {fit['steps']} bước. "
            f"Kiểm đủ {fit['clips']} đoạn của {fit['sources']} bản thu. [Biên nhận học](training.json).",'']
    lines+=table(['Epoch','Mức','Sai phân dải','Sai phân thời gian'],
                 ([i,*[num(v) for v in terms]] for i,terms in enumerate(fit['history'],1)))
    subset=data['reverb']
    lines+=['## Nhóm có tiếng vang','',
            f"Chỉ mô tả trên {subset['clips']} đoạn từ {subset['sources']} bản.",'']
    lines+=table(['Hệ trừ A0','Chỉ số','Điểm','KTC95'],
                 ([role,k,num(v['estimate']),band(v['ci95'])]
                  for role,row in subset['paired_vs_A0'].items() for k,v in row.items()))
    lines+=['## Thời lượng','',
            f"Bốn phiên riêng tư, {num(rec['cpu_worker_wall_seconds'])} giây CPU theo đồng hồ chương trình, "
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
