import asyncio,sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        for name,w,h,url in [('desk',1440,900,'/'),('mob',390,844,'/'),('svc-mob',390,844,'/zaderzhali-rodstvennika/'),('art',1440,900,'/phone_as_evidence_of_sale_of_prohibited_substances/')]:
            pg=await b.new_page(viewport={'width':w,'height':h},device_scale_factor=1)
            errs=[]; pg.on('console',lambda m: errs.append(m.text) if m.type=='error' else None)
            await pg.route('**/yandex.ru/**',lambda r:r.abort())
            await pg.goto('http://127.0.0.1:8099'+url,wait_until='networkidle')
            await pg.screenshot(path=f'/home/claude/prev/{name}.png',full_page=True)
            sw=await pg.evaluate('document.documentElement.scrollWidth'); print(name,'scrollWidth',sw,'errs',[e for e in errs if 'yandex' not in e])
        # form test
        pg=await b.new_page(viewport={'width':1440,'height':900})
        await pg.goto('http://127.0.0.1:8099/')
        await pg.fill('#f1-phone','89818180114'); print('mask:',await pg.input_value('#f1-phone'))
        await b.close()
asyncio.run(main())
