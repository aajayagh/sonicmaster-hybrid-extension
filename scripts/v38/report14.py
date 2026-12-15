"""Lossless diagnostic CSV and readable table from audited Kaggle aggregates only."""
import csv
import io

from .audit import hold, require
from .audit14 import validate
from .common import read, digest
from .round14 import RUN, PROOF


def number(x):
    return '—' if x is None else f'{x:.6f}'.replace('-', '−').replace('.',',')


def render():
    spec=read(RUN/'protocol.json')
    result=read(RUN/'result.json')
    receipts=read(RUN/'receipts.json')
    require(digest(RUN/'protocol.json')==receipts['protocol']==PROOF,'registration')
    require(receipts['proof']['payload']==digest(RUN/'result.json'),'raw result')
    verdict=validate(result,spec)
    anchors=result['geometry']['anchors']
    lines=['# Biên so sánh ở cùng PQ khi áp dụng các ngưỡng đồng thời','',
        '[Đăng ký](protocol.json) · [Kết quả](result.json) · [Biên nhận](receipts.json) · '
        '[Định nghĩa](../../../../../docs/v38/FEASIBLE_FRONTIER.md)','',
        'Đây là chẩn đoán phát triển. Không có phương án mới để triển khai. '
        'H là biên của phép chọn chính sách với xác suất không phụ thuộc tín hiệu. '
        'U cho phép nhìn bản sạch và chọn giữa A0 và k05 theo từng đoạn. Chỉ số g áp mọi ngưỡng cho giá trị kỳ vọng. '
        'Không trộn tệp âm thanh, không nội suy FAD.','',
        f"Đủ {result['sources']} nguồn, {result['clips']} đoạn. Bootstrap ghép theo nguồn "
        f"{result['draws']} lượt, seed {result['seed']}. Nhãn phân bổ nghiên cứu {verdict}.",'',
        '| Mốc | PQ | H | Hg | U | Ug | Ràng buộc chặt Hg | Ràng buộc chặt Ug |',
        '|---|---:|---:|---:|---:|---|---|']
    for anchor in spec['operating_points']:
        a=anchors[anchor]
        gl,cl=(a['programs'][x+'_program'] for x in ('global','clip'))
        values=[a['target'],a['control'],gl['optimum'],a['upper'],cl['optimum']]
        lines.append('| '+' | '.join([anchor,*map(number,values),', '.join(gl['active']) or '—',
                                       ', '.join(cl['active']) or '—'])+' |')
    lines.extend(['','## Các hiệu SSIM','',
        'KTC 95% chỉ trên lượt có miền. Hai cận sàng lọc dùng cả lượt thiếu, đặt lần lượt −2 và +2 cho các lượt đó. '
        'Đếm thiếu riêng khi bỏ một nguồn. Tất cả nguồn đều được giữ ở điểm chính. '
        'Ràng buộc chặt ở một nghiệm không có nghĩa ràng buộc đó làm giảm giá trị tối ưu.','',
        '| Mốc | Hiệu | Điểm | KTC có điều kiện | Lượt có miền | Cận dưới | Cận trên | Thiếu khi bỏ nguồn |',
        '|---|---|---:|---|---:|---:|---:|---:|'])
    stream=io.StringIO()
    out=csv.writer(stream,lineterminator='\n')
    out.writerow(['anchor','quantity','estimate','conditional_low','conditional_high','supported','missing',
                  'conservative_low','conservative_high','omission_missing','omission_min','omission_max'])
    for anchor in spec['operating_points']:
        for label,text in [('against_full','Ug − H'),('joint','Ug − Hg'),('unrestricted','U − H'),
                           ('clip_cost','U − Ug'),('global_cost','H − Hg')]:
            v=anchors[anchor]['contrasts'][label]
            lo,hi=v['conditional_ci95'] or (None,None)
            loo=[x for x in v['leave_source_out'].values() if x is not None]
            missing=result['sources']-len(loo)
            out.writerow([anchor,label,v['point'],lo,hi,v['supported_draws'],v['missing'],
                          v['conservative_low'],v['conservative_high'],missing,
                          min(loo) if loo else None,max(loo) if loo else None])
            lines.append('| '+' | '.join([anchor,text,number(v['point']),f'[{number(lo)}, {number(hi)}]',
                str(v['supported_draws']),number(v['conservative_low']),number(v['conservative_high']),str(missing)])+' |')
    lines.extend(['','## Tình trạng từng lượt','',
                  '| Mốc | Cả hai | Chỉ Hg | Chỉ Ug | Không nghiệm | PQ dưới ngưỡng | Thiếu mẫu số |',
                  '|---|---:|---:|---:|---:|---:|---:|'])
    for a in spec['operating_points']:
        counts=anchors[a]['draw_status']
        labels=['both','global_only','clip_only','neither','pq_floor','denominator']
        lines.append('| '+' | '.join([a,*[str(counts.get(k,0)) for k in labels]])+' |')
    lines.extend(['','Không chỉnh ngưỡng hoặc xét lại ứng viên bằng các phép so này. '
                  'Trong kết quả JSON, các hiệu có FAD chỉ dành cho hệ có đầu ra thực.',''])
    return '\n'.join(lines),stream.getvalue()


if __name__=='__main__':
    md,table=render()
    hold(RUN/'diagnostic.csv',table.encode())
    hold(RUN/'review_tables.md',md.encode())
    print('Verified diagnostic tables',digest(RUN/'diagnostic.csv'),digest(RUN/'review_tables.md'))
