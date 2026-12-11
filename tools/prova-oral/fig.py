import asyncio
from playwright.async_api import async_playwright
EX='''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 210" width="600" height="630"><path d="M30 210c0-52 30-82 70-82s70 30 70 82z" fill="#3d4a7a"/><path d="M82 130l18 34 18-34z" fill="#eef1ff"/><circle cx="100" cy="150" r="3" fill="#c9cdd6"/><circle cx="100" cy="26" r="15" fill="#b8bcc7"/><path d="M58 86c-4-34 16-50 42-50s46 16 42 50l-4 16H62z" fill="#b8bcc7"/><circle cx="100" cy="78" r="38" fill="#e8b9a0"/><path d="M62 72c2-24 18-36 38-36s36 12 38 36c-10-14-22-20-38-20s-28 6-38 20z" fill="#b8bcc7"/><g fill="none" stroke="#1d2340" stroke-width="3"><circle cx="85" cy="80" r="10"/><circle cx="115" cy="80" r="10"/><path d="M95 80h10"/></g><circle cx="85" cy="80" r="3.5" fill="#1d2340"/><circle cx="115" cy="80" r="3.5" fill="#1d2340"/><ellipse cx="100" cy="100" rx="7" ry="RY" fill="#8a3a3a"/></svg>'''
CA='''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 210" width="600" height="630"><path d="M30 210c0-52 30-82 70-82s70 30 70 82z" fill="#c2603f"/><path d="M80 130l20 40 20-40z" fill="#fff4ee"/><path d="M58 82c-4-36 16-54 42-54s46 18 42 54l-2 26H60z" fill="#3b2219"/><circle cx="100" cy="78" r="38" fill="#f0c6a8"/><path d="M62 70c4-24 20-34 38-34s34 10 38 34c-14-10-24-14-38-14s-26 4-38 14z" fill="#3b2219"/><circle cx="86" cy="80" r="4" fill="#2a1712"/><circle cx="114" cy="80" r="4" fill="#2a1712"/><ellipse cx="100" cy="100" rx="7" ry="RY" fill="#8a3a2e"/></svg>'''
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    pg=await b.new_page(viewport={'width':600,'height':630})
    for n,s in [('ex',EX),('ca',CA)]:
      for m,ry in [('c','1.6'),('o','5')]:
        await pg.set_content('<html><body style="margin:0;background:transparent">'+s.replace('RY',ry)+'</body></html>')
        await pg.screenshot(path=f'{n}_{m}.png',omit_background=True,clip={'x':0,'y':0,'width':600,'height':630})
    await b.close()
asyncio.run(main())
