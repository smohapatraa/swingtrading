
import streamlit as st, pandas as pd, numpy as np, yfinance as yf, plotly.express as px
from datetime import date
st.set_page_config(page_title="Nifty Sector Swing",layout="wide")
SECTORS={"Nifty 50":"^NSEI","Bank":"^NSEBANK","PSU Bank":"^CNXPSUBANK","Private Bank":"^NIFPVTBNK","IT":"^CNXIT","Pharma":"^CNXPHARMA","Healthcare":"^CNXHEALTH","Auto":"^CNXAUTO","FMCG":"^CNXFMCG","Metal":"^CNXMETAL","Realty":"^CNXREALTY","Oil & Gas":"^CNXENERGY","Fin Services":"^CNXFIN","Media":"^CNXMEDIA","Consumer Durables":"^CNXCONSUM","Capital Markets":"^CNXCAPMKT"}
STOCKS={"PSU Bank":["SBIN.NS","BANKBARODA.NS","PNB.NS","CANBK.NS","UNIONBANK.NS"],"Pharma":["SUNPHARMA.NS","DRREDDY.NS","CIPLA.NS","DIVISLAB.NS","APOLLOHOSP.NS"],"IT":["TCS.NS","INFY.NS","HCLTECH.NS","WIPRO.NS","TECHM.NS"],"Bank":["HDFCBANK.NS","ICICIBANK.NS","SBIN.NS","KOTAKBANK.NS","AXISBANK.NS"],"Auto":["MARUTI.NS","M&M.NS","BAJAJ-AUTO.NS","EICHERMOT.NS","HEROMOTOCO.NS"],"FMCG":["ITC.NS","HINDUNILVR.NS","NESTLEIND.NS","BRITANNIA.NS","TATACONSUM.NS"],"Metal":["TATASTEEL.NS","JSWSTEEL.NS","HINDALCO.NS","VEDL.NS","COALINDIA.NS"],"Realty":["DLF.NS","GODREJPROP.NS","OBEROIRLTY.NS","PRESTIGE.NS","LODHA.NS"],"Oil & Gas":["RELIANCE.NS","ONGC.NS","BPCL.NS","IOC.NS","NTPC.NS"],"Fin Services":["BAJFINANCE.NS","BAJAJFINSV.NS","HDFCLIFE.NS","SBILIFE.NS","SHRIRAMFIN.NS"]}
@st.cache_data(ttl=3600)
def load(tickers,period,interval):
    d=yf.download(list(tickers.values()) if isinstance(tickers,dict) else tickers,period=period,interval=interval,auto_adjust=True,progress=False)["Close"]
    if isinstance(d,pd.Series): d=d.to_frame()
    return d.dropna(how="all")
def perf(df):
    out=[]
    inv={v:k for k,v in SECTORS.items()}
    for c in df.columns:
        s=df[c].dropna()
        if len(s)>20: out.append({"Sector":inv.get(c,c),"Close":round(s.iloc[-1],2),"Period %":round((s.iloc[-1]/s.iloc[0]-1)*100,2),"1D %":round(s.pct_change().iloc[-1]*100,2),"RS vs Nifty":0})
    r=pd.DataFrame(out).sort_values("Period %",ascending=False)
    if "Nifty 50" in r.Sector.values: r["RS vs Nifty"]=(r["Period %"]-r.loc[r.Sector=="Nifty 50","Period %"].iloc[0]).round(2)
    return r
def swing(ticker):
    d=yf.download(ticker,period="1y",interval="1d",auto_adjust=True,progress=False)
    if isinstance(d.columns,pd.MultiIndex): d.columns=d.columns.get_level_values(0)
    d["ATR"]=pd.concat([d.High-d.Low,(d.High-d.Close.shift()).abs(),(d.Low-d.Close.shift()).abs()],axis=1).max(axis=1).rolling(14).mean()
    d["EMA20"]=d.Close.ewm(span=20).mean(); d["EMA50"]=d.Close.ewm(span=50).mean()
    last=d.iloc[-1]; entry=float(max(last.Close, d.High.tail(10).max()*0.999))
    sl=float(min(entry-1.5*last.ATR, d.Low.tail(10).min()*0.995)); risk=entry-sl; target=entry+3*risk
    return entry,sl,target,risk/entry*100, float(last.Close), float(last.EMA20), float(last.EMA50)
st.title("🇮🇳 Nifty 50 Sector Rotation — Swing Trading")
st.caption(f"Auto-refresh hourly cache • Last run {date.today()} • Educational only, not investment advice")
tf=st.sidebar.radio("Timeframe — 200 periods",["Daily (200 days)","Weekly (200 weeks)","Monthly (200 months)"])
cfg={"Daily (200 days)":("1y","1d"),"Weekly (200 weeks)":("5y","1wk"),"Monthly (200 months)":("max","1mo")}[tf]
df=load(SECTORS,*cfg).tail(200); table=perf(df)
st.subheader(tf); st.dataframe(table,use_container_width=True)
norm=df/df.iloc[0]*100; norm.columns=[{v:k for k,v in SECTORS.items()}.get(c,c) for c in norm.columns]
st.plotly_chart(px.line(norm,title="Rebased to 100 — 200 periods"),use_container_width=True)
top5=table[table.Sector!="Nifty 50"].head(5)
st.subheader("🏆 Top 5 Sectors → Top 5 Stocks each (1:3 swing plan)")
for _,row in top5.iterrows():
    st.markdown(f"### {row.Sector}  {row['Period %']:+.2f}%")
    rows=[]
    for t in STOCKS.get(row.Sector,[]):
        try:
            e,sl,tg,risk,close,e20,e50=swing(t)
            hist=yf.download(t,period=cfg[0],interval=cfg[1],auto_adjust=True,progress=False)["Close"].dropna().tail(200)
            growth=(hist.iloc[-1]/hist.iloc[0]-1)*100
            rows.append({"Stock":t.replace('.NS',''),"Close":round(close,2),"Growth %":round(float(growth),2),"Entry >":round(e,2),"Stop Loss":round(sl,2),"Target 1:3":round(tg,2),"Risk %":round(risk,2),"Trend":"UP" if close>e20>e50 else "WAIT"})
        except Exception as ex: pass
    st.dataframe(pd.DataFrame(rows).sort_values("Growth %",ascending=False),use_container_width=True)
st.info("Rule: Enter only on close above Entry with volume >20-day avg. SL = lower of 10-day low / Entry-1.5×ATR14. Target = Entry+3×(Entry-SL). Position size = Capital×1% ÷ (Entry-SL). Exit if sector falls out of Top 5.")
