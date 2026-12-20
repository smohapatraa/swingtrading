# Nifty Sector Swing
1. Create GitHub repo, upload app.py + requirements.txt
2. share.streamlit.io > New app > select repo > app.py > Deploy
3. Daily update: yfinance cache ttl=3600; add GitHub Action cron '30 10 * * 1-5' UTC (4pm IST) to ping/redeploy or commit data snapshot.
