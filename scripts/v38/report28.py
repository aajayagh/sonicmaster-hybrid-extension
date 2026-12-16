"""Export auditable tables for the two policies without recomputing predictions or scores."""
import argparse
import csv
import io
from .audit import require,hold
from .audit28 import verify_result
from .common import check,digest,read
from .report26 import band,contrast_rows,failures,num,table
from .round28 import RUN,PROOF,FIXED,POLICIES


def review(data,receipt,checks):
    name,reverse=POLICIES
    verdict=checks[1]
    require(verdict in (None,name),'unregistered proposal')
    lines=['# R28 · Chọn giữa hiệu chỉnh trung vị và khoảng theo thay đổi điều biến','',
           'Cần phản biện riêng trước khi xét rise28.' if verdict else 'Không có đề cử từ R28.','',
           '[Giao thức](protocol.json) · [Kết quả](result.json) · [Biên nhận](receipts.json) · '
           '[Từng lần bỏ bản](omissions.csv)','',
           f"{data['sources']} bản, {data['clips']} đoạn, {data['draws']} lượt ghép, seed {data['seed']}. "
           'Cả hai chính sách dùng lại toàn bộ đoạn từ một trong hai đầu ra cố định. '
           'Chỉ rise28 được xét. Giữ đủ các bản ở điểm gốc.','',
           '## Mức điểm và các điều kiện','']
    rows=[]
    for key in ('A0','M0','X',*FIXED,*POLICIES):
        v=data['systems'][key]
        r=data['routing'].get(key,{})
        rows.append([key,*[num(v.get(k)) for k in ('pq','ssim','kl1000','fad_clap')],
                     r.get('median_clips','—'),r.get('interval_clips','—'),r.get('split_recordings','—'),
                     failures(data['gates'][key])])
    lines+=table(['Tên','PQ','SSIM','KL × 1000','FAD','Trung vị','Khoảng','Bản dùng cả hai','Kiểm điểm'],rows)
    lines+=['X có giá trị FAD đã kiểm ở [R25](../r25/result.json). Không chấm lại X.','',
            '## Chênh SSIM ở cùng mức PQ','']
    def comparisons():
        for title,field in [('Hai đầu ra R16','fixed_comparison'),('M1','m1_comparison'),
                            ('Qua T cùng X','historical_comparison')]:
            for role in POLICIES:
                yield title,role,data[field][role]
        yield 'Quyết định',name,data['matched'][name]['simple']
    rows=[]
    for title,role,item in comparisons():
        mix=item['mixture'] or {}
        rows.append([title,role,num(item['estimate']),band(item['conditional_ci95']),item['valid_draws'],
                     num(item['conservative_lower']),mix.get('left','—'),mix.get('right','—'),
                     num(mix.get('prob_right'))])
    lines+=table(['Nhóm','Tên','Chênh','Khoảng có điều kiện','Lượt khớp','Cận','Trái','Phải','Xác suất phải'],rows)
    projection=data['projection']
    box=projection['region']
    lines+=['Quyết định dùng 181 đối chứng gồm cả reverse28. Lượt không có điểm khớp nhận −2 trước khi lấy '
            'phân vị dưới cho quyết định. Thiếu đối chứng cùng PQ tại điểm thì không thể đề cử.','',
            'Phép chiếu theo R27 chỉ kiểm độ nhạy trên bảng này.','']
    lines+=table(['Tọa độ','Mức cực đại','Có thể khớp','Luôn khớp','Cận dưới','Cận trên'],
                 [[projection['coordinates'],num(projection['critical']),box['possible'],box['guaranteed'],
                   num(box['lower']),num(box['upper'])]])
    lines+=['## So sánh ghép','',
            'FAD dùng embedding đã ghép theo từng quyết định. Hiệu hai khoảng cách gộp được tính '
            'trong từng lượt lấy mẫu. Trung tâm jackknife, nếu có, tách khỏi hiệu ở điểm gốc.','']
    lines+=table(['Hiệu','Đại lượng','Điểm','Phân vị FAD','Tâm jackknife','Khoảng 95%','Cách tính'],
                 contrast_rows(data))
    for role in POLICIES:
        lines+=['## Thuộc tính của '+role,'']
        lines+=table(['Tên','Đoạn','Bản','Tỷ số','Khoảng 95%','Lượt thiếu','Đảo khi bỏ bản'],
                     [[k,v['n'],v['sources'],num(v['guard']),band(v['ci95']),v['undefined'],v['flips']]
                      for k,v in data['guards'][role].items()])
    lines+=['Chương trình CPU dùng '+num(receipt['cpu_worker_wall_seconds'])+
            ' giây. Giờ này không bao gồm chi phí dựng hai đầu ra cũ.','']
    return ('\n'.join(lines)).encode()


def omissions(data):
    out=io.StringIO()
    writer=csv.writer(out,lineterminator='\n')
    writer.writerow(['candidate','panel','omitted_recording','matched_gap','pq_gate','ssim_gate','kl_gate',
                     'failed_attributes','passed'])
    for role in POLICIES:
        main=role==POLICIES[0]
        item=data['matched'][role]['simple'] if main else data['historical_comparison'][role]
        for i,row in enumerate(data['leave_source_out'][role]):
            writer.writerow([role,'full' if main else 'historical',i,item['leave_source_out'][str(i)],
                             row['pq'],row['ssim'],row['kl'],' '.join(row['violations']),row['passed']])
    return out.getvalue().encode()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    check()
    cfg,receipt,data=(read(RUN/(name+'.json')) for name in ('protocol','receipts','result'))
    job,=receipt['jobs']
    require(PROOF==digest(RUN/'protocol.json')==receipt['protocol']==job['proof']['protocol'] and
            job['proof']['payload']==digest(RUN/'result.json') and job['proof']['revision']==receipt['protocol_commit'],
            'binding')
    require(receipt['stage']['manifest']==cfg['extra_manifest'] and
            receipt['prior_stage']['manifest']==cfg['clean_manifest'],'manifests')
    for name,source in cfg['parent'].items():
        require(all(digest(RUN.parent/name/(k+'.json'))==h for k,h in source.items()),'parent')
    checks=verify_result(data,cfg)
    for name,raw in [('review_tables.md',review(data,receipt,checks)),('omissions.csv',omissions(data))]:
        if args.check:
            require((RUN/name).read_bytes()==raw,'export drift')
        else:
            hold(RUN/name,raw)
    print('Verified decisions',checks)
