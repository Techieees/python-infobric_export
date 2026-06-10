import csv
import json
import re
from pathlib import Path
from urllib.parse import unquote

import requests
from bs4 import BeautifulSoup


URL = "https://site.infobric.com/Site/Panels/Reports/Parts/ReportsMainContent.aspx?id=97fc427b-8552-4106-960e-5964274539f0&title=Staff+List+Byggherreforskriften"

COOKIE_STRING = r"""ASP.NET_SessionId=md2or0wdmd0jbodt44wke1af; MIGR=Y; _gid=GA1.2.1993697008.1780573211; .ASPXAUTH=E3DDC56E40256B01AB29563AF69CD9D69AEB268C55B3FDFF7886C849FBB13E1CDEE78E24F5FE98CFC72B5801BE406556358DF3923CA25D8DF6822A35E7E07694F7748EAA93243FEEA0BF2A03CCE79C000C63E60838EB802352AE7384A6557B60F4F3189C1E38A7F43CD518678DBCFB1B34580C9A1174A59192DD8DA6F9C8936D; intercom-id-vh218ftc=643e561b-4a73-4ca0-ba10-9f38895eafe3; intercom-session-vh218ftc=; intercom-device-id-vh218ftc=af57fbc6-3222-44d4-bc8b-7acb90b95e24; JU3W=0; AA4B=1; U7ZBA528652C9F59=1; U7ZBC51D652C9F59=1; OV4A=0; U7ZBEAE6652C9F59=1; U7ZBED12652C9F59=1; U7ZB741A652C9F59=1; U7ZB97FC652C9F59=1; U7ZB2635652C9F59=1; sbjs_migrations=1418474375998%3D1; sbjs_first_add=fd%3D2026-06-04%2014%3A47%3A00%7C%7C%7Cep%3Dhttps%3A%2F%2Finfobric.com%2Fno%2Fadministrer-dine-arbeidsplasser%2F%7C%7C%7Crf%3D%28none%29; sbjs_first=typ%3Dtypein%7C%7C%7Csrc%3D%28direct%29%7C%7C%7Cmdm%3D%28none%29%7C%7C%7Ccmp%3D%28none%29%7C%7C%7Ccnt%3D%28none%29%7C%7C%7Ctrm%3D%28none%29%7C%7C%7Cid%3D%28none%29; _clck=mpyq19%5E2%5Eg6m%5E1%5E2346; _gcl_au=1.1.2025285646.1780584423; FPAU=1.1.2025285646.1780584423; _fbp=fb.1.1780584422920.1738113784; _gtmeec=e30%3D; tr_id=ho10d2s3-h40o-ua9s-q42f-tl9vuqvdu7yc; intercom-id-uc1qy26q=f9e1b872-920f-4160-a70c-366aef46eecf; intercom-session-uc1qy26q=; intercom-device-id-uc1qy26q=fe312535-e60b-4533-8545-47a092199f56; hubspotutk=7925d56231c456e3d24966a286c42006; __hssrc=1; messagesUtk=73e4cc0d894d483e88fea2af4f6a1313; sbjs_current_add=fd%3D2026-06-04%2016%3A52%3A08%7C%7C%7Cep%3Dhttps%3A%2F%2Finfobric.com%2Fuk%2Fen%2F%7C%7C%7Crf%3Dhttps%3A%2F%2Fuk.search.yahoo.com%2F; sbjs_current=typ%3Dreferral%7C%7C%7Csrc%3Duk.search.yahoo.com%7C%7C%7Cmdm%3Dreferral%7C%7C%7Ccmp%3D%28none%29%7C%7C%7Ccnt%3D%2F%7C%7C%7Ctrm%3D%28none%29%7C%7C%7Cid%3D%28none%29; sbjs_udata=vst%3D2%7C%7C%7Cuip%3D%28none%29%7C%7C%7Cuag%3DMozilla%2F5.0%20%28Windows%20NT%2010.0%3B%20Win64%3B%20x64%29%20AppleWebKit%2F537.36%20%28KHTML%2C%20like%20Gecko%29%20Chrome%2F148.0.0.0%20Safari%2F537.36; __hstc=186097526.7925d56231c456e3d24966a286c42006.1780584573639.1780584573639.1780591930646.2; _clsk=13znyjj%5E1780592765570%5E8%5E1%5Ee.clarity.ms%2Fcollect; _ga_KLS2PR0R1H=GS2.1.s1780591928$o2$g1$t1780592768$j19$l0$h1779624543; _ga_CNYEC6W40Q=GS2.1.s1780591928$o2$g1$t1780592768$j19$l0$h0; _gat_gtag_UA_111124250_1=1; _ga_539WC08BRJ=GS2.1.s1780591223$o5$g1$t1780596131$j45$l0$h0; _ga=GA1.1.2081477071.1780573211"""

SITE_ID = "0ca36b1c-e963-475d-966b-f75d1bcab837"
FROM_DATE = "2026-05-20"
TO_DATE = "2026-06-03"

FROM_DATE_DISPLAY = "20/05/2026"
TO_DATE_DISPLAY = "03/06/2026"

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)


def get_input_value(soup, name):
    field = soup.find("input", {"name": name})
    return field.get("value", "") if field else ""


def extract_ajax_html(text):
    # ASP.NET AJAX delta response içinde HTML updatePanel olarak gelebilir
    if "<table" in text.lower() or "<tr" in text.lower():
        return text

    parts = text.split("|")
    html_chunks = []

    for part in parts:
        if "<table" in part.lower() or "<tr" in part.lower() or "<td" in part.lower():
            html_chunks.append(part)

    html = "\n".join(html_chunks)
    return unquote(html)


def parse_rows(html):
    soup = BeautifulSoup(html, "html.parser")
    rows = []

    for tr in soup.find_all("tr"):
        cells = [td.get_text(" ", strip=True) for td in tr.find_all(["td", "th"])]
        cells = [c for c in cells if c]

        if len(cells) >= 3:
            rows.append(cells)

    return rows


headers_get = {
    "Cookie": COOKIE_STRING,
    "User-Agent": "Mozilla/5.0",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Referer": URL,
}

headers_post = {
    "Cookie": COOKIE_STRING,
    "User-Agent": "Mozilla/5.0",
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9,tr;q=0.8",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
    "Origin": "https://site.infobric.com",
    "Referer": URL,
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "X-MicrosoftAjax": "Delta=true",
    "X-Requested-With": "XMLHttpRequest",
}

session = requests.Session()

print("Opening report page...")
get_response = session.get(URL, headers=headers_get, timeout=60)
print("GET Status:", get_response.status_code)

(OUTPUT_DIR / "01_initial_page.html").write_text(get_response.text, encoding="utf-8")

soup = BeautifulSoup(get_response.text, "html.parser")

viewstate = get_input_value(soup, "__VIEWSTATE")
eventvalidation = get_input_value(soup, "__EVENTVALIDATION")
viewstategenerator = get_input_value(soup, "__VIEWSTATEGENERATOR")

print("__VIEWSTATE:", bool(viewstate))
print("__EVENTVALIDATION:", bool(eventvalidation))
print("__VIEWSTATEGENERATOR:", bool(viewstategenerator))

if not viewstate or not eventvalidation:
    raise RuntimeError("ViewState or EventValidation not found. Cookie may be expired.")

criteria = {
    "SiteID": SITE_ID,
    "SiteName": None,
    "FromDateAsString": FROM_DATE,
    "ToDateAsString": TO_DATE,
    "CompanySearchString": None,
    "SiteWorkGroupName": "",
    "EmployeeSearchString": None,
    "HmsCardNumberSearchString": None,
    "ShowOnlyPresent": True,
    "IsTimeTrackingReport": False,
}

payload = {
    "ctl00$RadScScriptMng": "ctl00$ctl00$MC$reportMain$ctrlEmployeePresence$btnHtmlPanel|ctl00$MC$reportMain$ctrlEmployeePresence$btnHtml",
    "ctl00_RadScScriptMng_TSM": ";;System.Web.Extensions, Version=4.0.0.0, Culture=neutral, PublicKeyToken=31bf3856ad364e35:en-US:a8328cc8-0a99-4e41-8fe3-b58afac64e45:ea597d4b:b25378d2;;Telerik.Web.UI, Version=2024.1.131.45, Culture=neutral, PublicKeyToken=121fae78165ba3d4:en-US:9948a144-ff46-44f4-9ae0-6f54d8eaff7b:16e4e7cd:ed16cbdc:f7645509:88144a7a:33715776:8674cba1:7c926187:b7778d6c:c08e9f8a:59462f1:a51ee93e:24ee1bba:c128760b:1e771326:f46195d3:ada75c5:2003d0b8:e524c98b:58366029",

    "__EVENTTARGET": "ctl00$MC$reportMain$ctrlEmployeePresence$btnHtml",
    "__EVENTARGUMENT": "",
    "__VIEWSTATE": viewstate,
    "__VIEWSTATEGENERATOR": viewstategenerator,
    "__EVENTVALIDATION": eventvalidation,

    "ctl00$MC$hiddenReportID": "",
    "ctl00$MC$hiddenCaption": "",

    "ctl00$MC$reportMain$ctrlEmployeePresence$hiddenCriterias": json.dumps(criteria, separators=(",", ":")),

    "ctl00$MC$reportMain$ctrlEmployeePresence$dtpFrom": FROM_DATE,
    "ctl00$MC$reportMain$ctrlEmployeePresence$dtpFrom$dateInput": FROM_DATE_DISPLAY,
    "ctl00_MC_reportMain_ctrlEmployeePresence_dtpFrom_dateInput_ClientState": json.dumps({
        "enabled": True,
        "emptyMessage": "",
        "validationText": f"{FROM_DATE}-00-00-00",
        "valueAsString": f"{FROM_DATE}-00-00-00",
        "minDateStr": "1980-01-01-00-00-00",
        "maxDateStr": "2099-12-31-00-00-00",
        "lastSetTextBoxValue": FROM_DATE_DISPLAY,
    }, separators=(",", ":")),
    "ctl00_MC_reportMain_ctrlEmployeePresence_dtpFrom_calendar_SD": "[]",
    "ctl00_MC_reportMain_ctrlEmployeePresence_dtpFrom_calendar_AD": "[[1980,1,1],[2026,6,4],[2026,6,4]]",
    "ctl00_MC_reportMain_ctrlEmployeePresence_dtpFrom_ClientState": "",

    "ctl00$MC$reportMain$ctrlEmployeePresence$dtpTo": TO_DATE,
    "ctl00$MC$reportMain$ctrlEmployeePresence$dtpTo$dateInput": TO_DATE_DISPLAY,
    "ctl00_MC_reportMain_ctrlEmployeePresence_dtpTo_dateInput_ClientState": json.dumps({
        "enabled": True,
        "emptyMessage": "",
        "validationText": f"{TO_DATE}-00-00-00",
        "valueAsString": f"{TO_DATE}-00-00-00",
        "minDateStr": "1980-01-01-00-00-00",
        "maxDateStr": "2099-12-31-00-00-00",
        "lastSetTextBoxValue": TO_DATE_DISPLAY,
    }, separators=(",", ":")),
    "ctl00_MC_reportMain_ctrlEmployeePresence_dtpTo_calendar_SD": "[]",
    "ctl00_MC_reportMain_ctrlEmployeePresence_dtpTo_calendar_AD": "[[1980,1,1],[2026,6,4],[2026,6,4]]",
    "ctl00_MC_reportMain_ctrlEmployeePresence_dtpTo_ClientState": "",

    "ctl00$MC$reportMain$ctrlEmployeePresence$txtCompanyName": "",
    "ctl00$MC$reportMain$ctrlEmployeePresence$txtHmsCardNumber": "",
    "ctl00_MC_reportMain_ctrlEmployeePresence_comboSiteWorkGroup_comboSiteWorkGroup_EmbeddedTree_ClientState": json.dumps({
        "expandedNodes": ["0", "1", "2", "3"],
        "collapsedNodes": [],
        "logEntries": [],
        "selectedNodes": [],
        "checkedNodes": [],
        "scrollPosition": 0,
    }, separators=(",", ":")),
    "ctl00_MC_reportMain_ctrlEmployeePresence_comboSiteWorkGroup_comboSiteWorkGroup_ClientState": "",
    "ctl00$MC$reportMain$ctrlEmployeePresence$txtName": "",
    "ctl00$MC$reportMain$ctrlEmployeePresence$cbShowOnlyPresent": "on",
    "ctl00_MC_reportMain_ctrlEmployeePresence_gridPresenceReport_ClientState": "",

    "__ASYNCPOST": "true",
    "RadAJAXControlID": "ctl00_RadAjaxMng",
}

print("Requesting HTML report...")
post_response = session.post(URL, headers=headers_post, data=payload, timeout=60)
print("POST Status:", post_response.status_code)
print("Response length:", len(post_response.text))

raw_text = post_response.text
(OUTPUT_DIR / "02_raw_response.txt").write_text(raw_text, encoding="utf-8", errors="replace")

html = extract_ajax_html(raw_text)
(OUTPUT_DIR / "03_decoded_response.html").write_text(html, encoding="utf-8", errors="replace")

print("Contains td:", "<td" in html.lower())
print("Contains notranslate:", "notranslate" in html.lower())

rows = parse_rows(html)

print("Rows found:", len(rows))

csv_path = OUTPUT_DIR / "04_infobric_rows.csv"

with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerows(rows)

print("Saved:", csv_path)

for row in rows[:10]:
    print(row)