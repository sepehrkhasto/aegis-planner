<div dir="rtl" align="right">

# راهنمای انتشار Aegis Planner ۳٫۲٫۰ روی GitHub

این راهنما برای وضعیت فعلی نوشته شده است: مخزن `sepehrkhasto/aegis-planner` از قبل روی GitHub هست و نسخهٔ **۲٫۱۱٫۱۰** در بخش Releases منتشر شده است. نسخهٔ تازه در فایل `aegis-planner-3.2.0.bundle` است. این فایل همهٔ کامیت‌های تازه را دارد و روی همان تاریخچهٔ فعلی مخزن سوار می‌شود.

در پایان این کارها انجام شده است:
- شاخهٔ `main` کاملاً نسخهٔ ۳٫۲٫۰ است، با README تازه، برند تازه و اسکرین‌شات‌های تازه.
- Release تازهٔ **Aegis Planner 3.2.0** با فایل نصب، نسخهٔ بدون نصب و فایل هش ساخته شده و برچسب Latest دارد.
- نسخهٔ **۲٫۱۱٫۱۰** همان‌طور که هست می‌ماند و همیشه قابل دانلود است. کدش هم زیر برچسب `v2.11.10` باقی است.

مدت کار: حدود ۱۰ دقیقه کار دستی و ۲۰ تا ۳۰ دقیقه صبر برای ساخت خودکار.

---

## ۰. پیش‌نیازها (فقط یک‌بار)

۱. **Git**: اگر نصب نیست، از git-scm.com نسخهٔ Windows را بگیر و با گزینه‌های پیش‌فرض نصب کن.<br>
۲. یک PowerShell باز کن (کلید Windows، بنویس PowerShell، Enter) و هویتت را معرفی کن:

</div>

```powershell
git config --global user.name "Sepehr"
git config --global user.email "YOUR_ID+sepehrkhasto@users.noreply.github.com"
```

<div dir="rtl" align="right">

آدرس noreply را از GitHub ← Settings ← Emails بردار.

---

## ۱. گرفتن مخزن روی کامپیوتر

اگر قبلاً مخزن را clone کرده‌ای، به همان پوشه برو و این قدم را رد کن. فقط مطمئن شو تغییر ذخیره‌نشده‌ای نداری (`git status` باید بگوید `nothing to commit`).

</div>

```powershell
cd $HOME\Desktop
git clone https://github.com/sepehrkhasto/aegis-planner.git
cd aegis-planner
```

<div dir="rtl" align="right">

## ۲. اضافه کردن نسخهٔ تازه از فایل bundle

فایل bundle در `C:\Users\Sepehr\Desktop\New folder\` است. روی شاخهٔ `main` بمان و آن را pull کن:

</div>

```powershell
git checkout main
git pull origin main
git pull "C:\Users\Sepehr\Desktop\New folder\aegis-planner-3.2.0.bundle" release/3.2.0
git log --oneline -5
```

<div dir="rtl" align="right">

در خروجی `git log` باید این چهار کامیت را بالای فهرست ببینی:

- `Phase 20: final review and release preparation for 3.2.0`
- `Theme switch: the new theme opens as a circle …`
- `Aegis Planner 3.2.0: Argon2id key derivation and a new GitHub page`
- `Aegis Planner 3.1.0: rich note editor, …`

اگر پیغام `Fast-forward` آمد، همه‌چیز درست است.

> اگر git گفت `fatal: refusing to merge unrelated histories` یا تداخل (conflict) گزارش کرد، ادامه نده. متن خطا را برای من بفرست.

**بررسی امنیتی پیش از push:** دستور زیر نباید هیچ خروجی بدهد. اگر فایلی مثل `vault.aegis`، `prefs.json`، `backups` یا `*.pfx` دیدی، **متوقف شو**:

</div>

```powershell
git ls-files | Select-String -Pattern "vault\.aegis|prefs\.json|backups/|\.pfx$|\.env$"
```

<div dir="rtl" align="right">

## ۳. فرستادن کد به GitHub

</div>

```powershell
git push origin main
```

<div dir="rtl" align="right">

- پنجرهٔ ورود Git Credential Manager باز می‌شود. **Sign in with your browser** را بزن و تأیید کن.
- صفحهٔ مخزن را در مرورگر تازه کن. README تازه با بنر رنگی متحرک باید دیده شود.
- به تب **Actions** برو. اجرای `tests` خودکار شروع می‌شود و حدود ۱۰ تا ۱۵ دقیقه طول می‌کشد. **صبر کن تا تیک سبز بخورد.** اگر قرمز شد، روی اجرا کلیک کن، گام قرمز را باز کن و متن خطا را برای من بفرست.

## ۴. ساختن Release نسخهٔ ۳٫۲٫۰

وقتی تست‌ها سبز شد:

</div>

```powershell
git tag v3.2.0
git push origin v3.2.0
```

<div dir="rtl" align="right">

- در تب **Actions**، اجرای `release` شروع می‌شود (۱۵ تا ۳۰ دقیقه): تست‌ها، ساخت برنامه با PyInstaller، ساخت نصب‌کننده با Inno Setup، نسخهٔ بدون نصب و هش‌ها.
- بعد از تیک سبز، در صفحهٔ اصلی مخزن، ستون راست، **Releases** را باز کن. **Aegis Planner 3.2.0** با برچسب **Latest** و این فایل‌ها آنجاست:
  - `AegisPlanner-Setup-3.2.0.exe` (نصب‌کننده)
  - `AegisPlanner-portable-3.2.0.zip` (بدون نصب)
  - `SHA256SUMS.txt`
- متن Release از فایل `docs/release-notes/3.2.0.md` برداشته می‌شود و انگلیسی و فارسی است، همراه هشدار یک‌طرفه بودن ارتقا و لینک نسخهٔ ۲٫۱۱٫۱۰.
- **۲٫۱۱٫۱۰ خودکار سر جایش می‌ماند**. برچسب Latest خودش به ۳٫۲٫۰ منتقل می‌شود. اگر خواستی عنوانش را عوض کنی: روی Release ۲٫۱۱٫۱۰ ← آیکن مداد (Edit) ← عنوان را بکن `Aegis Planner 2.11.10 (classic)` ← **Update release**.

> اگر گام «Check that the tag matches the version» قرمز شد، یعنی برچسب با نسخهٔ داخل کد یکی نیست. برچسب باید دقیقاً `v3.2.0` باشد.
> برای پاک کردن برچسب اشتباه: `git tag -d v3.2.0` و `git push origin :refs/tags/v3.2.0`.

## ۵. ظاهر صفحهٔ مخزن (یک‌بار)

۱. **About** (چرخ‌دندهٔ کنار About در صفحهٔ اصلی مخزن):
   - **Description:** `Encrypted, offline, Persian-first planner for Windows. Argon2id + AES-256-GCM, Jalali calendar, five themes.`
   - **Topics:** `planner` `productivity` `pyqt6` `persian` `farsi` `rtl` `jalali` `encryption` `argon2` `aes-gcm` `offline` `privacy` `windows` `desktop-app`
   - تیک **Releases** را روشن بگذار.
۲. **تصویر پیش‌نمایش** (همان تصویری که وقتی لینک مخزن را در تلگرام یا توییتر می‌فرستی نشان داده می‌شود): Settings ← General ← بخش **Social preview** ← **Edit** ← **Upload an image** ← فایل `docs/readme/social-preview.png` را انتخاب کن.
۳. **گزارش امنیتی خصوصی**: Settings ← Code security ← **Private vulnerability reporting: Enable**. فایل SECURITY.md به این گزینه اشاره می‌کند.
۴. **مجوز workflow**: Settings ← Actions ← General ← Workflow permissions ← **Read and write permissions** ← Save. اگر از قبل روشن است، کاری لازم نیست. برای ساختن Release لازم است.

## ۶. پاک‌سازی (اختیاری)

شاخهٔ `release/3.2.0` فقط داخل bundle بود و روی GitHub ساخته نشده است، پس چیزی برای پاک کردن نیست. فایل bundle را هم بعد از انتشار می‌توانی پاک کنی.

---

## نسخه‌های بعدی (هر بار)

۱. شمارهٔ نسخه را در همهٔ جاها عوض کن (فهرستش در `docs/BUILD.md`، بخش «Releasing a new version»)، `CHANGELOG.md` را به‌روز کن و اگر خواستی `docs/release-notes/<نسخه>.md` بنویس.<br>
۲. تست‌ها را بگیر، بعد:

</div>

```powershell
git add .
git commit -m "Release 3.2.1"
git push
git tag v3.2.1
git push origin v3.2.1
```

<div dir="rtl" align="right">

۳. صبر کن تا `release` تمام شود. Release تازه خودکار ساخته می‌شود و نسخه‌های قبلی همه سر جایشان می‌مانند. کسانی که «بررسی به‌روزرسانی» را در تنظیمات روشن کرده‌اند، خبر نسخهٔ تازه را در برنامه می‌بینند.

</div>
