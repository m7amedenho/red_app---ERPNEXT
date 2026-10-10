
import os

api_path = "/home/redtch/redtch/apps/red_app/red_app/api.py"
with open(api_path, "r", encoding="utf-8") as f:
    api_code = f.read()

new_method = '''

@frappe.whitelist(allow_guest=True)
def open_doc(doctype, name):
    frappe.local.response.type = "html"
    frappe.local.response.filecontent = f"""
    <!DOCTYPE html>
    <html lang="ar" dir="rtl">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>جاري تحويلك...</title>
        <script>
            var isMobile = /iPhone|iPad|iPod|Android/i.test(navigator.userAgent);
            var webUrl = "https://nahda.alexasfor.com/desk#Form/" + encodeURIComponent("{doctype}") + "/" + encodeURIComponent("{name}");
            
            if (isMobile) {{
                // محاولة فتح التطبيق (إذا كان مبرمجاً لاستقبال redapp://)
                var appUrl = "redapp://open?doctype=" + encodeURIComponent("{doctype}") + "&name=" + encodeURIComponent("{name}");
                window.location.href = appUrl;
                
                // تحويل للموقع لو التطبيق مش موجود بعد ثانيتين
                setTimeout(function() {{
                    window.location.href = webUrl;
                }}, 2500);
            }} else {{
                window.location.href = webUrl;
            }}
        </script>
        <style>
            body {{ font-family: Tahoma, sans-serif; text-align: center; padding-top: 50px; background: #f4f7f6; color: #333; }}
            .loader {{ border: 4px solid #f3f3f3; border-top: 4px solid #ffc107; border-radius: 50%; width: 50px; height: 50px; animation: spin 1s linear infinite; margin: 20px auto; }}
            @keyframes spin {{ 0% {{ transform: rotate(0deg); }} 100% {{ transform: rotate(360deg); }} }}
        </style>
    </head>
    <body>
        <h2>جاري تحويلك...</h2>
        <div class="loader"></div>
        <p>إذا لم يفتح التطبيق تلقائياً، سيتم تحويلك لنسخة المتصفح.</p>
    </body>
    </html>
    """
'''

if "def open_doc(" not in api_code:
    with open(api_path, "a", encoding="utf-8") as f:
        f.write(new_method)
    print("Method open_doc added to api.py")
else:
    print("Method open_doc already exists.")
