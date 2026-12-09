import sys, os, fitz
pdf = fitz.open(sys.argv[1]); out = sys.argv[2]
os.makedirs(out, exist_ok=True)
marks = ["საკურსო სამუშაოს დავალება", "შესავალი", "1. პროექტის ანალიზი", "2. სისტემის არქიტექტურა", "3. მონაცემთა ბაზის", "4. პროგრამირების", "5. სისტემის ფუნქციონალი", "6. ტესტირება", "დასკვნა", "გამოყენებული ლიტერატურა", "დანართები", "სარჩევი"]
for i, page in enumerate(pdf, 1):
    lines = [l.strip() for l in page.get_text().splitlines() if l.strip()]
    head = lines[0] if lines else ""
    if any(head.startswith(m) for m in marks):
        print(f"p{i}: {head}")
    page.get_pixmap(dpi=int(sys.argv[3]) if len(sys.argv) > 3 else 60).save(f"{out}/p{i:02d}.png")
print("pages", len(pdf))
