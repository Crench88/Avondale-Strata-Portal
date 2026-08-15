# Put Avondale Strata Portal on PythonAnywhere

Do these steps in order. If something looks scary, stop and read the line again.

Your website will be:

https://crench99.pythonanywhere.com

Your GitHub folder is:

https://github.com/Crench88/Avondale-Strata-Portal

---

## 1. Open PythonAnywhere

1. Go to https://www.pythonanywhere.com/ and sign in as **Crench99**.
2. You should see a page with tabs like **Dashboard**, **Consoles**, **Files**, **Web**.

---

## 2. Copy the app from GitHub

1. Click **Consoles**.
2. Click **Bash**. A black window opens. This is a typing box for the computer.
3. Copy this whole line, paste it, and press Enter:

```bash
git clone https://github.com/Crench88/Avondale-Strata-Portal.git
```

4. If it asks for a GitHub password and GitHub says no, GitHub wants a **token**, not your normal password.
   - On GitHub: click your picture → **Settings** → **Developer settings** → **Personal access tokens**.
   - Make a token with **repo** permission.
   - Paste that token when PythonAnywhere asks for a password.

5. When it finishes, type this and press Enter:

```bash
ls
```

You should see a folder named `Avondale-Strata-Portal`.

---

## 3. Make a safe playpen for Python

This keeps the app's tools in their own box.

1. In the same Bash window, type these lines one at a time:

```bash
mkvirtualenv --python=/usr/bin/python3.10 avondale
```

2. Wait until the line starts with `(avondale)`.
3. Then type:

```bash
cd ~/Avondale-Strata-Portal
pip install -r requirements.txt
```

4. Wait. This can take a few minutes. That is normal.

If `mkvirtualenv` says it cannot find Python 3.10, try:

```bash
mkvirtualenv --python=/usr/bin/python3.11 avondale
```

Use that same number later in the Web tab.

---

## 4. Make the first admin person

Still in Bash, with `(avondale)` showing, type:

```bash
cd ~/Avondale-Strata-Portal
python init_production.py
```

It will ask for:

- Admin username
- Admin email
- First name
- Last name
- Admin password

Write those down. That is how you will sign in on the website.

If it says an admin already exists, you can skip this.

---

## 5. Tell the Web tab where the app lives

1. Click the **Web** tab at the top.
2. If you already have `crench99.pythonanywhere.com`, click it.
3. If you do not, click **Add a new web app**.
   - Choose **Manual configuration**.
   - Choose the **same Python version** you used above (3.10 or 3.11).
4. Find **Virtualenv**.
5. Paste this and press Enter:

```text
/home/Crench99/.virtualenvs/avondale
```

6. Find **Code** and the link that says **WSGI configuration file**. Click that link.
7. Delete everything in that file.
8. Paste this instead:

```python
import sys

path = '/home/Crench99/Avondale-Strata-Portal'
if path not in sys.path:
    sys.path.insert(0, path)

from wsgi import application
```

9. Click **Save**.

---

## 6. Point pictures and CSS to the right folder

Still on the **Web** tab, find **Static files**.

Add this row:

- URL: `/static/`
- Directory: `/home/Crench99/Avondale-Strata-Portal/static`

Click the check mark or press Enter so it saves.

---

## 7. Start the website

1. Stay on the **Web** tab.
2. Click the big green **Reload** button.
3. Open https://crench99.pythonanywhere.com
4. Sign in with the admin name and password you made.

---

## If the page is broken

1. On the **Web** tab, click **Error log**.
2. Read the last red lines. They usually say what is missing.
3. Common fixes:
   - Virtualenv path is wrong.
   - WSGI file still has the old sample code.
   - You forgot `pip install -r requirements.txt`.
   - You need to click **Reload** again.

---

## Later, when you change the app

In Bash:

```bash
workon avondale
cd ~/Avondale-Strata-Portal
git pull
pip install -r requirements.txt
```

Then go to the **Web** tab and click **Reload**.
