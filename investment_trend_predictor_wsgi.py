# PythonAnywhere WSGI file for the Investment Trend Predictor.
#
# How to use it (see README.md, "Deploy to PythonAnywhere"):
# 1. On PythonAnywhere, create a new web app (Flask) and note the
#    "WSGI configuration file" path shown on the Web tab — it is
#    normally /var/www/<your-username>_pythonanywhere_com_wsgi.py
# 2. Open that WSGI file in the PythonAnywhere editor and replace its
#    contents with the contents of THIS file.
# 3. Replace <your-username> in PROJECT_DIR below with your
#    PythonAnywhere username, e.g. /home/hingorforever-ux/investment-trend-predictor
#    (that is the folder containing app.py, once you have cloned /
#    uploaded this repo there).
# 4. Reload the web app from the Web tab.
#
# PythonAnywhere's free allowlist: Yahoo Finance (.yahoo.com) is
# allowlisted, Stooq is not — so app.py tries Yahoo first for all
# tickers. requests picks up PythonAnywhere's http_proxy env vars
# automatically; no proxy is hardcoded here.

import os
import sys

# Folder containing app.py. Edit <your-username> to match your account.
PROJECT_DIR = "/home/<your-username>/investment-trend-predictor"

# Fallback: if this file is copied into the project folder itself,
# use its own directory, so it also works without editing the path.
if os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py")):
    PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

from app import app as application  # noqa: E402
