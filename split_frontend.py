import re
import os

with open('static/platform.html', 'r', encoding='utf-8') as f:
    content = f.read()

# Extract CSS
style_match = re.search(r'<style>(.*?)</style>', content, re.DOTALL)
if style_match:
    full_css = style_match.group(1)
    
    # Let's write all CSS to main.css for now, we can manually split it or just keep it in one modular file
    with open('static/css/main.css', 'w', encoding='utf-8') as f:
        f.write(full_css)

# Extract JS
script_match = re.search(r'<script>(.*?)</script>', content, re.DOTALL)
if script_match:
    full_js = script_match.group(1)
    
    with open('static/js/app.js', 'w', encoding='utf-8') as f:
        f.write(full_js)

# Extract HTML (everything except style and script)
new_html = re.sub(r'<style>.*?</style>', '<link rel="stylesheet" href="css/main.css">', content, flags=re.DOTALL)
new_html = re.sub(r'<script>.*?</script>', '<script src="js/app.js"></script>', new_html, flags=re.DOTALL)

with open('static/index.html', 'w', encoding='utf-8') as f:
    f.write(new_html)

print("Frontend split complete!")
