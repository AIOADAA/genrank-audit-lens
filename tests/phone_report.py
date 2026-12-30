"""Run against a local build or supply a deployed base URL as the first argument."""
import io
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from PIL import Image
from playwright.sync_api import Error, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT/'docs'
PATHS = ['/', '/listen/lg-dq203peca/', '/listen/shinil-sdh-dy20t/', '/listen/paseco-window-ac/',
         '/q/home-air-best-humidity/', '/q/home-appliances-major-best-dishwasher/']
WIDTH, HEIGHT = 390, 844
MEASURE = r'''() => {
  const rgb = color => color.match(/[\d.]+/g).map(Number);
  const lum = color => {
    const [r,g,b] = rgb(color).map(n => n/255).map(v => v <= .04045 ? v/12.92 : ((v+.055)/1.055)**2.4);
    return .2126*r + .7152*g + .0722*b;
  };
  function background(el) {
    for (; el; el=el.parentElement) {
      const color = getComputedStyle(el).backgroundColor;
      if ((rgb(color)[3] ?? 1) === 1) return color;
    }
    return 'rgb(255,255,255)';
  }
  const visible = el => el.checkVisibility({visibilityProperty:true,opacityProperty:true}) && el.getBoundingClientRect().height>0;
  const texts = [...document.body.querySelectorAll('*')].filter(el => !el.matches('option,script,style') && visible(el) &&
    (el.matches('select,textarea') || [...el.childNodes].some(n => n.nodeType===3 && n.textContent.trim())));
  const ratios = texts.map(el => {
    const s = getComputedStyle(el), a = lum(el.matches('svg text') ? s.fill : s.color), b = lum(background(el));
    return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
  });
  const controls = [...document.querySelectorAll('button,select,input,textarea,summary,.link')].filter(visible);
  const at = {};
  for (const id of ['meter-box','room-box','pick-box','listen-box','share-box','paste-box','findings','quotes','sources']) {
    const el = document.getElementById(id);
    if (el) at[id] = el.getBoundingClientRect().top + scrollY;
  }
  return {height:document.documentElement.scrollHeight,over:document.documentElement.scrollWidth-innerWidth,
    minFont:Math.min(...texts.map(el => parseFloat(getComputedStyle(el).fontSize))),minContrast:Math.min(...ratios),
    minTap:Math.min(...controls.map(el => el.getBoundingClientRect().height)),at:Object.fromEntries(Object.entries(at).map(([k,v])=>[k,Math.round(v)]))};
}'''


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def report(site):
    rows, shots, errors = [], [], []
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel='msedge')
        except Error:
            browser = p.chromium.launch()
        page = browser.new_page(viewport=dict(width=WIDTH,height=HEIGHT),reduced_motion='reduce',locale='ko-KR')
        page.on('pageerror',lambda error: errors.append(str(error)))

        def snap(selector='header',offset=0):
            page.locator(selector).evaluate('(e,y)=>scrollTo(0,e.getBoundingClientRect().top+scrollY-y)',offset)
            shots.append(Image.open(io.BytesIO(page.screenshot())).convert('RGB'))

        for path in PATHS:
            page.goto(site+path,wait_until='networkidle')
            page.evaluate('document.fonts.ready')
            rows.append((path,page.evaluate(MEASURE)))
        page.goto(site+'/',wait_until='networkidle')
        snap()
        page.select_option('#appliance','shinil-sdh-dy20t')
        page.click('[data-mode=max]')
        page.wait_for_function('audio.voice && audio.voice.source.buffer.duration === 4')
        assert '40 dB 초과' in page.inner_text('#verdict') and page.is_visible('#alternative')
        snap('#meter-box',12)
        snap('#listen-box',180)
        page.click('#stop')
        snap('#findings',14)
        page.click('#paste-box summary')
        page.fill('#paste','로봇청소기 드림 봇 추천합니다')
        page.click('#paste-box button[type=submit]')
        page.wait_for_selector('#paste-miss')
        snap('#paste-box',90)
        page.route('**/quiet_summary.json',lambda route:route.abort())
        page.reload()
        page.wait_for_selector('#retry')
        snap()
        page.unroute('**/quiet_summary.json')
        page.click('#retry')
        page.wait_for_selector('#notice',state='hidden')
        page.wait_for_load_state('networkidle')
        assert page.is_hidden('#notice')
        browser.close()
    DOCS.mkdir(exist_ok=True)
    mat = Image.new('RGB',(3*WIDTH+80,2*HEIGHT+60),'#CFC8BA')
    for i,shot in enumerate(shots):
        mat.paste(shot,(20+(i%3)*(WIDTH+20),20+(i//3)*(HEIGHT+20)))
    mat.save(DOCS/'screens.png',optimize=True)
    md = [f'# 휴대폰 브라우저 검증 · {WIDTH}×{HEIGHT} CSS px', '', '![휴대폰 화면 여섯 장](screens.png)', '',
          '윗줄: 첫 화면, 신일 제습기 최대 풍량(`40 dB 초과`), 재생·공유·일정. 아랫줄: 질문별·AI별 집계표, 붙여넣기 불일치, 자료 수신 실패.', '',
          '| 첫 화면 영역 | 시작 Y (px) |','|---|---:|']
    md += [f'| `#{k}` | {v} |' for k,v in rows[0][1]['at'].items()]
    md += ['', '| 주소 | 길이(px) | 넘침(px) | 최소 대비 | 최소 글자(px) | 선정 컨트롤 최소 높이(px) |','|---|---:|---:|---:|---:|---:|']
    for path,m in rows:
        if m['over']>0 or m['minContrast']<4.5 or m['minFont']<12 or m['minTap']<44:
            errors.append(f'{path}: over={m["over"]} contrast={m["minContrast"]:.2f} font={m["minFont"]} tap={m["minTap"]}')
        md.append(f'| `{path}` | {round(m["height"])} | {round(m["over"])} | {m["minContrast"]:.2f}:1 | {round(m["minFont"])} | {round(m["minTap"])} |')
    (DOCS/'phone.md').write_text('\n'.join(md)+'\n',encoding='utf8')
    if errors:
        raise SystemExit('FAIL: '+'\n'.join(errors))
    print(f'PASS: {len(rows)} mobile pages, {len(shots)} screenshots, minimum contrast {min(m["minContrast"] for _,m in rows):.2f}:1')


if __name__ == '__main__':
    if len(sys.argv)>1:
        report(sys.argv[1].rstrip('/'))
    else:
        with ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(ROOT))) as server:
            Thread(target=server.serve_forever,daemon=True).start()
            try:
                report(f'http://127.0.0.1:{server.server_port}')
            finally:
                server.shutdown()
