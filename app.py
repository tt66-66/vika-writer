from flask import Flask, request
import requests
import urllib.parse

app = Flask(__name__)

# ====================== 配置 ======================
VIKA_TOKEN = "uskA27TcR2MzIJPioDfXvTY"
MAIN_TABLE = "dstp4MtClGYqzmXrPi"
TOPIC_FIELD = "fldlb0c4STLVA"

RESULT_FIELD = {
    "literature_review": "fldY8sn5G80CA",
    "source_analysis": "fldx99RY0B874",
    "topic_generate": "fld3Fp3sE2scN",
    "outline": "fldARKMIYShsx",
    "full_text": "fldmjW8LTV7VY"
}

SUB_TABLES = {
    "A1": "dstFBUtYRhybwDayRL",
    "A2": "dstaxDFQYoE5XXEJ5mm",
    "A3": "dstn58wkNRrpsFkGlk",
    "A4": "dst5zXZR2PWZZDNLQ4o",
    "A5": "dstC1BFzHVN5SKA93a",
    "B1": "dstWDMQUyW4LfaxSoi",
    "B2": "dst36PkiQipsD7puBX",
    "B3": "dstXzbnG36hHlLLM7k",
    "J1": "dstDg8AikqQxF7Zpve",
    "J2": "dstHHdpb4QCnW02tDa",
    "J3": "dsttixQhwweRTWJfFsg"
}

BUTTON_CONFIG = {
    "literature_review": ["B1","B2","B3","J2","J3"],
    "source_analysis":  ["A1","A2","A3","A4","A5","J1"],
    "topic_generate":   ["A1","A2","A3","A4","A5","B1","B2","B3","J1","J2","J3"],
    "outline":          ["A1","A2","A3","A4","A5","B1","B2","B3","J1","J2","J3"],
    "full_text":        ["A1","A2","A3","A4","A5","B1","B2","B3","J1","J2","J3"]
}

# 官方文档域名
BASE_URL = "https://vika.cn/fusion/v1"

# ====================== 主接口 ======================
@app.route("/write")
def write():
    try:
        mode = request.args.get("mode")
        rid = request.args.get("record_id")

        if not mode or not rid:
            return "❌ 错误：缺少 mode 或 record_id"

        if mode not in RESULT_FIELD:
            return f"❌ 错误：无效 mode: {mode}"

        headers = {
            "Authorization": f"Bearer {VIKA_TOKEN}",
            "Content-Type": "application/json"
        }

        # 1. 读取主表主题
        main_url = f"{BASE_URL}/datasheets/{MAIN_TABLE}/records/{rid}"
        res = requests.get(main_url, headers=headers, timeout=15)

        if res.status_code != 200:
            return f"❌ 主表请求失败: {res.status_code} | {res.text[:200]}"

        data = res.json()
        topic = data.get("data", {}).get("fields", {}).get(TOPIC_FIELD, "").strip()

        if not topic:
            return "❌ 错误：未填写研究主题"

        # 2. 拼接内容
        final_text = f"===== {mode} =====\n主题：{topic}\n\n"

        for lib in BUTTON_CONFIG.get(mode, []):
            tid = SUB_TABLES.get(lib)
            if not tid:
                continue

            try:
                sub_url = f"{BASE_URL}/datasheets/{tid}/records"
                formula = f'AND({{主题}}="{topic}")'
                params = {"filterByFormula": urllib.parse.quote(formula, safe='')}

                sub_res = requests.get(sub_url, headers=headers, params=params, timeout=15)

                if sub_res.status_code != 200:
                    continue

                sub_data = sub_res.json()
                records = sub_data.get("data", {}).get("records", [])

                for rec in records:
                    txt = rec.get("fields", {}).get("内容", "")
                    if txt:
                        final_text += txt + "\n\n"

            except Exception as e:
                continue

        # 3. 写回结果
        target_field = RESULT_FIELD[mode]
        patch_res = requests.patch(
            main_url,
            headers=headers,
            json={"fields": {target_field: final_text}},
            timeout=15
        )

        if patch_res.status_code != 200:
            return f"❌ 写回失败: {patch_res.status_code} | {patch_res.text[:200]}"

        return f"✅ 成功！主题：{topic} | 长度：{len(final_text)}"

    except Exception as e:
        return f"❌ 错误：{str(e)}"

if __name__ == "__main__":
    app.run()
