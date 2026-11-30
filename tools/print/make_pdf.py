#!/usr/bin/env python3
"""export.py로 뽑은 PNG → 퍼블로그 파일 업로드용 CMYK PDF
  python3 tools/print/make_pdf.py <PNG 폴더> <출력 폴더> [CMYK ICC 경로]
- 디자인(선수)마다 2페이지 PDF (1쪽 앞, 2쪽 뒤), 페이지 67×92mm, TrimBox 63×88mm, 300dpi CMYK JPEG
- 17명 전체를 앞1·뒤1·앞2·뒤2… 로 묶은 합본 PDF도 만들어요
- 필요: pip install pillow img2pdf pikepdf
"""
import glob, io, os, sys, csv
import img2pdf, pikepdf
from PIL import Image, ImageCms
src, out = sys.argv[1], sys.argv[2]
icc = sys.argv[3] if len(sys.argv) > 3 else '/usr/share/texlive/texmf-dist/tex/generic/colorprofiles/FOGRA39L_coated.icc'
xf = ImageCms.buildTransform(ImageCms.createProfile('sRGB'), ImageCms.getOpenProfile(icc), 'RGB', 'CMYK', renderingIntent=ImageCms.Intent.PERCEPTUAL)
mm = lambda v: v / 25.4 * 72
d1, d2 = os.path.join(out, '1_디자인별'), os.path.join(out, '2_한파일')
os.makedirs(d1, exist_ok=True); os.makedirs(d2, exist_ok=True)
rows = [['PDF 파일', '등번호', '닉네임', 'QR ID', '페이지']]
allpdf = pikepdf.new()
for f in sorted(glob.glob(os.path.join(src, '*_앞.png'))):
    num, nick, pid, _ = os.path.basename(f)[:-4].split('_')
    jpgs = []
    for side in ('앞', '뒤'):
        c = ImageCms.applyTransform(Image.open(f.replace('_앞', '_' + side)).convert('RGB'), xf)
        b = io.BytesIO(); c.save(b, 'JPEG', quality=95, subsampling=0, dpi=(300, 300)); jpgs.append(b.getvalue())
    pdf = pikepdf.open(io.BytesIO(img2pdf.convert(jpgs, layout_fun=img2pdf.get_layout_fun((mm(67), mm(92))))))
    for pg in pdf.pages:
        mb = [float(x) for x in pg.MediaBox]
        pg.TrimBox = pikepdf.Array([mb[0] + mm(2), mb[1] + mm(2), mb[2] - mm(2), mb[3] - mm(2)])
        pg.BleedBox = pikepdf.Array(mb)
    name = f'SKL{num}{pid}.pdf'
    pdf.save(os.path.join(d1, name))
    allpdf.pages.extend(pikepdf.open(os.path.join(d1, name)).pages)
    rows.append([name, num, nick, pid, '1=앞면(실명), 2=뒷면(닉네임)'])
allpdf.save(os.path.join(d2, f'SKLIKERphotocard{len(allpdf.pages)}p.pdf'))
with open(os.path.join(out, '파일목록.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    csv.writer(fh).writerows(rows)
print(len(rows) - 1, 'PDF +', len(allpdf.pages), '페이지 합본')
