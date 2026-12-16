"""Display only audited values. No model inference or statistical estimation on the host."""
import argparse
import csv
import io
from .audit import hold,require
from .audit26 import verify_result
from .common import check,digest,read
from .round26 import ARMS,PROOF,RUN


def num(x):
    return '—' if x is None else f'{x:.6f}'.replace('.',',')


def band(limits):
    return '—' if limits is None else '['+' … '.join(num(v) for v in limits)+']'


def failures(bits):
    fields=[k for k in ('pq','ssim','kl') if not bits[k]]+bits['violations']
    return ', '.join(fields) if fields else 'đạt'


def table(headers,rows):
    lines=['| '+' | '.join(headers)+' |','|'+'|'.join(['---']+['---:']*(len(headers)-1))+'|']
    for row in rows:
        require(len(row)==len(headers),'wrong row width')
        lines.append('| '+' | '.join(str(v) for v in row)+' |')
    return lines+['']


def comparison_rows(data):
    for section,field in (('M1','m1_comparison'),('T và X','historical_comparison')):
        for arm in ARMS:
            yield section,arm,data[field][arm]
    yield 'Quyết định','blend26',data['matched']['blend26']['simple']


def contrast_rows(data):
    for name,metrics in data['paired_contrasts'].items():
        a,b=name.split('_minus_')
        for field,row in metrics.items():
            yield (a+' − '+b,field,num(row['estimate']),band(row.get('paired_percentile_ci95')),
                   num(row.get('jackknife_estimate')),band(row['ci95']),row['method'])


def omission_rows(data):
    panel=data['matched']['blend26']['simple']
    for i,bits in enumerate(data['leave_source_out']['blend26']):
        yield [i,panel['leave_source_out'][str(i)],bits['pq'],bits['ssim'],bits['kl'],
               ' '.join(bits['violations']),bits['passed']]


def display(data,rec):
    selected=data['decision']['proposed']
    require(selected in (None,'blend26'),'unknown proposed arm')
    status='Chuyển blend26 sang phản biện riêng.' if selected else 'Không có đề cử từ R26.'
    lines=['# R26 · Trực tiếp từ dạng sóng và hai cách phối','',status,'',
           '[Đăng ký](protocol.json) · [Học](training.json) · [Biên nhận](receipts.json) · '
           '[Số gốc](result.json) · [Từng lần bỏ bản thu](omissions.csv)','',
           f"{data['clips']} đoạn, {data['sources']} bản thu, {data['draws']} lượt ghép theo bản, seed {data['seed']}. "
           'Dữ liệu phát triển đã xem. Giữ mọi bản thu. Không thay đổi thứ tự ưu tiên P và R23.','',
           '## Điểm trực tiếp','']
    fields=['pq','ssim','kl1000','fad_clap']
    lines+=table(['Hệ','PQ','SSIM','KL × 1000','FAD','Kiểm tuyệt đối'],
        [[name,*[num(row.get(k)) for k in fields],failures(data['gates'][name])]
         for name,row in data['systems'].items()])
    lines+=['X là đầu vào suy hao. X có FAD trong [R25](../r25/result.json), không tính lại ở R26. '
            'direct26 dùng X, linear26 phối X với teacher. blend26 thay X bằng dự đoán direct26 trong cùng quy tắc phối.',
            '','## Cùng PQ','',
            'M1 dùng các mức cố định. T và X dùng tập đối chứng qua R20 cộng X. Chỉ hàng quyết định dùng đủ '
            '182 đối chứng, gồm cả direct26 và linear26. Khoảng có điều kiện chỉ gồm lượt được hỗ trợ. '
            'Cận dùng giá trị phạt cho cả lượt thiếu. Dấu — biểu thị không xác định hoặc không áp dụng.','']
    comparisons=[]
    for label,name,q in comparison_rows(data):
        p=q['mixture']
        pair=(p['left']+' / '+p['right']) if p else '—'
        comparisons.append([label+' · '+name,pair,num(p['prob_right'] if p else None),num(q['estimate']),
                            band(q['conditional_ci95']),q['valid_draws'],num(q['conservative_lower'])])
    lines+=table(['Tập · hệ','Cặp','Xác suất phải','Hiệu SSIM','Khoảng 95%','Số lượt','Cận'],comparisons)
    lines+=['## So trực tiếp từng cặp','',
            'Chỉ cột FAD có thêm khoảng phân vị của hiệu gộp. Khi dùng phương án dự phòng jackknife, '
            'khoảng cuối gắn với tâm jackknife. Các khoảng còn lại là BCa. Không gán bằng chứng nghe từ chỉ số.','']
    lines+=table(['Cặp','Chỉ số','Hiệu','Phân vị 95%','Tâm jackknife','Khoảng 95%','Phương pháp'],contrast_rows(data))
    for name in ARMS:
        lines+=['## Thuộc tính của '+name,'']
        lines+=table(['Tên','Đoạn','Bản','Tỷ số','Khoảng 95%','Lượt thiếu','Đảo khi bỏ nguồn'],
                     [[k,v['n'],v['sources'],num(v.get('guard')),band(v.get('ci95')),
                       v.get('undefined','—'),v.get('flips','—')] for k,v in data['guards'][name].items()])
    lines+=['## Thời gian trong worker','',
            'Các đồng hồ không tính thời gian chờ, cài máy hoặc chi phí tạo teacher. Ba hệ dùng chung một lần kết xuất.','']
    lines+=table(['Vai trò','Thiết bị','Giây'],[[j['proof']['role'],'GPU' if j['remote']['gpu'] else 'CPU',
                 num(j['proof']['elapsed'])] for j in rec['jobs']])
    return ('\n'.join(lines)).encode()


def export(data,rec):
    out=io.StringIO()
    writer=csv.writer(out,lineterminator='\n')
    writer.writerow(['omitted_source_index','matched_gap','pq_gate','ssim_gate','kl_gate','failed_attributes','passed'])
    writer.writerows(omission_rows(data))
    return {'omissions.csv':out.getvalue().encode(),'review_tables.md':display(data,rec)}


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    check()
    cfg,rec,data=[read(RUN/(k+'.json')) for k in ('protocol','receipts','result')]
    require(rec['protocol']==PROOF==digest(RUN/'protocol.json') and
            rec['jobs'][-1]['proof']['payload']==digest(RUN/'result.json'),'unverified source')
    verify_result(data,cfg)
    for name,raw in export(data,rec).items():
        if args.check:
            require(raw==(RUN/name).read_bytes(),'table drift')
        else:
            hold(RUN/name,raw)
    print('Verified',len(data['paired_contrasts']),'paired contrasts')
