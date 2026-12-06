# -*- coding: utf-8 -*-
# pip install pillow requests lunardate
import datetime, math, os, sys
from PIL import Image, ImageDraw, ImageFont
W, H = 1024, 758
LAT, LON, CITY = 22.45, 114.17, "新界"
OUT = "calendar.png"
MOCK = "--mock" in sys.argv
FB = [r"C:\Windows\Fonts\msjhbd.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"]
FR = [r"C:\Windows\Fonts\msjh.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]
def font(size, bold=False):
    for p in (FB if bold else FR):
        if os.path.exists(p):
            for idx in ((0,) if "Windows" in p else (0, 3)):
                try: return ImageFont.truetype(p, size, index=idx)
                except Exception: pass
    return ImageFont.load_default()
WD = "一二三四五六日"
WMO = {0:"晴朗",1:"大致晴朗",2:"多雲",3:"陰天",45:"有霧",48:"有霧",51:"毛毛雨",53:"毛毛雨",55:"毛毛雨",
       61:"小雨",63:"中雨",65:"大雨",80:"陣雨",81:"陣雨",82:"大驟雨",95:"雷暴",96:"雷暴",99:"雷暴"}
def kind(code):
    if code in (0,1): return "sun"
    if code == 2: return "partly"
    if code in (3,45,48): return "cloud"
    if code in (95,96,99): return "storm"
    if code in (51,53,55,61,63,65,66,67,80,81,82): return "rain"
    if code in (71,73,75,77,85,86): return "snow"
    return "cloud"
def get_weather():
    if MOCK:
        return dict(t=24, feel=29, code=3, tmin=24, tmax=29, rain=100, hum=97, wdir=135, wspd=8, aqi=69,
                    sunrise="06:50", sunset="17:39", fc=[(95,24,27,88),(63,22,25,80),(2,20,24,20)])
    import requests
    w = requests.get("https://api.open-meteo.com/v1/forecast", params=dict(
        latitude=LAT, longitude=LON, timezone="Asia/Hong_Kong", forecast_days=4,
        current="temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m,wind_direction_10m",
        daily="temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset,weather_code"), timeout=20).json()
    a = requests.get("https://air-quality-api.open-meteo.com/v1/air-quality",
                     params=dict(latitude=LAT, longitude=LON, current="us_aqi"), timeout=20).json()
    c, d = w["current"], w["daily"]
    fc = [(d["weather_code"][i], round(d["temperature_2m_min"][i]), round(d["temperature_2m_max"][i]),
           d["precipitation_probability_max"][i]) for i in (1,2,3)]
    return dict(t=round(c["temperature_2m"]), feel=round(c["apparent_temperature"]), code=c["weather_code"],
        tmin=round(d["temperature_2m_min"][0]), tmax=round(d["temperature_2m_max"][0]),
        rain=d["precipitation_probability_max"][0], hum=c["relative_humidity_2m"],
        wdir=c["wind_direction_10m"], wspd=c["wind_speed_10m"], aqi=round(a["current"]["us_aqi"]),
        sunrise=d["sunrise"][0][-5:], sunset=d["sunset"][0][-5:], fc=fc)
def cloud_shape(d, x, y, s, fill=235, line=40):
    lw = max(2, int(s//22))
    for p in [(x+0.10*s, y+0.45*s, x+0.50*s, y+0.85*s), (x+0.30*s, y+0.20*s, x+0.75*s, y+0.80*s),
              (x+0.55*s, y+0.40*s, x+0.95*s, y+0.85*s)]:
        d.ellipse(p, fill=fill, outline=line, width=lw)
    d.rectangle((x+0.28*s, y+0.55*s, x+0.78*s, y+0.84*s), fill=fill)
    d.line((x+0.30*s, y+0.85*s, x+0.75*s, y+0.85*s), fill=line, width=lw)
def sun_shape(d, cx, cy, r, line=40):
    lw = max(2, int(r/6))
    d.ellipse((cx-r, cy-r, cx+r, cy+r), fill=200, outline=line, width=lw)
    for i in range(8):
        a = i*math.pi/4
        d.line((cx+math.cos(a)*r*1.35, cy+math.sin(a)*r*1.35, cx+math.cos(a)*r*1.8, cy+math.sin(a)*r*1.8), fill=line, width=lw)
def icon(img, kd, x, y, s):
    d = ImageDraw.Draw(img)
    if kd == "sun": sun_shape(d, x+s/2, y+s/2, s*0.24)
    elif kd == "partly":
        sun_shape(d, x+s*0.34, y+s*0.34, s*0.17); cloud_shape(d, x+s*0.12, y+s*0.25, s*0.85)
    elif kd == "cloud": cloud_shape(d, x, y+s*0.05, s)
    elif kd in ("rain", "storm", "snow"):
        cloud_shape(d, x, y-s*0.08, s)
        lw = max(2, int(s//20))
        if kd == "storm":
            bx, by = x+s*0.50, y+s*0.68
            d.polygon([(bx, by), (bx-s*0.14, by+s*0.16), (bx-s*0.02, by+s*0.16), (bx-s*0.10, by+s*0.34),
                       (bx+s*0.14, by+s*0.10), (bx+s*0.02, by+s*0.10), (bx+s*0.10, by)], fill=40)
        else:
            for i in range(3):
                px = x+s*(0.28+0.2*i)
                if kd == "rain": d.line((px, y+s*0.78, px-s*0.07, y+s*0.96), fill=40, width=lw)
                else: d.ellipse((px-3, y+s*0.82, px+3, y+s*0.82+6), fill=40)
def advice(wx):
    k = [kind(c) for c,_,_,_ in wx["fc"]]
    if "storm" in k or kind(wx["code"]) == "storm": return "未來數日有雷暴 · 外出留意安全"
    if wx["rain"] >= 40: return f"降雨機率 {wx['rain']}% · 出門記得帶傘"
    if max(f[3] for f in wx["fc"]) >= 50: return "未來數日有雨 · 備好雨具"
    return "天氣穩定 · 出門愉快"
def beaufort(k):
    for i, l in enumerate([1,6,12,20,29,39,50,62,75,89,103,118]):
        if k < l: return i
    return 12
def wind_name(deg): return ["北","東北","東","東南","南","西南","西","西北"][int((deg+22.5)//45)%8]
def aqi_name(v): return "良好" if v<=50 else "普通" if v<=100 else "敏感不宜" if v<=150 else "不健康"
def moon(now):
    age = ((now-datetime.datetime(2000,1,6,18,14)).total_seconds()/86400) % 29.530588
    return age, ["新月","眉月","上弦月","盈凸月","滿月","虧凸月","下弦月","殘月"][int((age+1.845)//3.69)%8]
def draw_moon(img, cx, cy, r, age):
    d = ImageDraw.Draw(img)
    ph = age/29.530588; c = math.cos(2*math.pi*ph)
    for y in range(-r, r+1):
        hw = math.sqrt(r*r-y*y)
        d.line((cx-hw, cy+y, cx+hw, cy+y), fill=110)
        lit = (cx+hw*c, cx+hw) if ph < 0.5 else (cx-hw, cx-hw*c)
        d.line((lit[0], cy+y, lit[1], cy+y), fill=245)
    d.ellipse((cx-r,cy-r,cx+r,cy+r), outline=50, width=2)
def lunar_text(dt):
    try:
        from lunardate import LunarDate
        l = LunarDate.fromSolarDate(dt.year, dt.month, dt.day)
        mn = ["正","二","三","四","五","六","七","八","九","十","十一","臘"]
        dn = ["初一","初二","初三","初四","初五","初六","初七","初八","初九","初十","十一","十二","十三","十四","十五","十六","十七","十八","十九","二十","廿一","廿二","廿三","廿四","廿五","廿六","廿七","廿八","廿九","三十"]
        return ("閏" if l.isLeapMonth else "") + mn[l.month-1] + "月" + dn[l.day-1]
    except Exception:
        return "—"
def main():
    now = datetime.datetime.now(); wx = get_weather()
    img = Image.new("L", (W, H), 255); d = ImageDraw.Draw(img)
    def T(xy, s, f, fill=0, anchor="la"): d.text(xy, s, font=f, fill=fill, anchor=anchor)
    T((40,18), f"{now.year}年 {now.month}月", font(28,True))
    T((W-40,18), f"{CITY}  更新 {now:%H:%M}", font(28,True), 0, "ra")
    d.rectangle((40,62,W-40,66), fill=0)
    big = font(135,True)
    T((40,70), str(now.day), big)
    bx = 40 + int(d.textlength(str(now.day), font=big)) + 22
    T((bx,100), f"{now.month}月", font(30,True)); T((bx,142), "星期"+WD[now.weekday()], font(38,True))
    d.line((bx+165,95,bx+165,205), fill=120)
    T((bx+185,98), "農曆", font(20), 70); T((bx+185,126), lunar_text(now), font(42))
    age, mname = moon(now)
    draw_moon(img, W-100, 145, 48, age)
    T((W-170,108), mname, font(26,True), anchor="ra"); T((W-170,144), f"月齡 {age:.0f} 天", font(20), 60, "ra")
    T((40,236), "天氣", font(22,True)); d.line((105,249,W-40,249), fill=0)
    icon(img, kind(wx["code"]), 45, 262, 100)
    T((165,256), f"{wx['t']}°", font(96,True))
    T((345,270), WMO.get(wx['code'], "—"), font(42,True)); T((345,326), f"體感 {wx['feel']}°", font(22), 70)
    d.line((560,266,560,359), fill=150)
    T((585,262), "今日溫度範圍", font(20,True), 70); T((585,292), f"{wx['tmin']}° – {wx['tmax']}°", font(42,True))
    d.line((40,374,W-40,374), fill=150)
    cols = [("降雨機率",f"{wx['rain']}%"),("相對濕度",f"{wx['hum']}%"),
            ("風向風級",f"{wind_name(wx['wdir'])}{beaufort(wx['wspd'])}級"),
            ("空氣品質",f"{wx['aqi']} {aqi_name(wx['aqi'])}"),("日出／日落",f"{wx['sunrise']} {wx['sunset']}")]
    cw = (W-80)/5
    for i,(k,v) in enumerate(cols):
        x = 40+cw*i+cw/2
        T((x,386), k, font(18,True), 70, "ma"); T((x,412), v, font(28 if len(v)<7 else 22,True), anchor="ma")
        if i: d.line((40+cw*i,384,40+cw*i,446), fill=200)
    d.line((40,458,W-40,458), fill=150)
    T((40,468), "未來三日", font(20,True))
    cw = (W-80)/3
    for i,(code,mn_,mx_,r) in enumerate(wx["fc"]):
        x0 = 40+cw*i; dt = now+datetime.timedelta(days=i+1)
        if i: d.line((x0,498,x0,608), fill=200)
        icon(img, kind(code), x0+16, 504, 96)
        T((x0+128,498), f"週{WD[dt.weekday()]}  {dt.month}/{dt.day}", font(24,True))
        T((x0+128,532), WMO.get(code,"—"), font(30,True))
        T((x0+128,572), f"{mn_}–{mx_}°", font(24)); T((x0+235,572), f"雨 {r}%", font(22), 60)
    d.line((40,620,W-40,620), fill=150)
    d.rectangle((40,636,W-40,686), fill=230); d.rectangle((40,636,46,686), fill=70)
    T((62,648), advice(wx), font(26,True))
    ny = datetime.datetime(now.year+1,1,1)
    T((W-60,652), f"距元旦 {(ny-now).days} 天", font(22), anchor="ra")
    T((40,H-58), f"今年剩 {(datetime.datetime(now.year,12,31)-now).days} 天", font(24,True))
    T((W-40,H-40), "Open-Meteo", font(16), 100, "ra")
    img.save(OUT); print("saved", OUT)
main()
