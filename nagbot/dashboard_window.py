"""Opens the Nagbot dashboard in its own window (needs: pip3 install pywebview).

Usage: python nagbot/dashboard_window.py http://127.0.0.1:8765
The menu launches this for you when pywebview is installed.
"""

import sys

import webview

webview.create_window("Nagbot", sys.argv[1], width=460, height=780)
webview.start()
