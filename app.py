import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
import json
import ollama # Replaces google.genai

st.set_page_config(page_title="Stock Agent (Local AI)", layout="wide")
st.title("Stock Insights AI Agent")
st.markdown("Powered locally by **Ollama (qwen2.5:3b)**. Ask me about stock prices, fundamentals, history, or news!")


def get_stock_price(ticker: str):
    """Fetch Current price and Previous close"""
    stock = yf.Ticker(ticker)
    info = stock.info
    st.subheader(f"Price Information for {ticker.upper()}")
    col1, col2, col3 = st.columns(3)
    col1.metric("Current Price", f"{info.get('currentPrice', 'N/A')}")
    col2.metric("Previous Close", f"{info.get('previousClose', 'N/A')}")
    col3.metric("City", f"{info.get('city', 'N/A')}")

def get_historical_data(ticker: str, period: str = "1mo"):
    """Fetch Open, Close, High, Low and visualize"""
    stock = yf.Ticker(ticker)
    hist = stock.history(period=period)
    
    if hist.empty:
        st.error(f"Could not fetch historical data for {ticker} over {period}.")
        return

    st.subheader(f"Historical Trend & Chart for {ticker.upper()} ({period})")

    fig = go.Figure(data=[go.Scatter(x=hist.index, y=hist['Close'], mode='lines', name='Close Price')])
    fig.update_layout(title=f"{ticker.upper()} Line Chart of Stock Price", xaxis_title="Date", yaxis_title="Close Price")
    st.plotly_chart(fig, use_container_width=True)
    
    st.write(f"Recent Data (Open, Close, High, Low) - {period} view")
    st.dataframe(hist[['Open', 'Close', 'High', 'Low']].tail())

def get_stock_fundamentals(ticker: str):
    """Fetch PE Ratio, Market Cap, EPS"""
    stock = yf.Ticker(ticker)
    info = stock.info
    st.subheader(f"Fundamentals for {ticker.upper()}")
    
    col1, col2, col3 = st.columns(3)
    col1.metric("PE Ratio", info.get("trailingPE", "N/A"))
    col2.metric("Market Cap", info.get("marketCap", "N/A"))
    col3.metric("EPS", info.get("trailingEps", "N/A"))

def get_stock_news(ticker: str):
    """Fetch latest stock-related news via Yahoo Finance"""
    stock = yf.Ticker(ticker)
    news = stock.news
    
    st.subheader(f"Latest News for {ticker.upper()}")
    if not news:
        st.info("No recent news found.")
        return
        
    for item in news[:5]: 
        title = item.get('title') or item.get('headline') or "News Article"
        link = item.get('link') or item.get('url') or "#"
        publisher = item.get('publisher') or item.get('source') or "Unknown Source"
        
        if 'content' in item and isinstance(item['content'], dict):
            title = item['content'].get('title', title)
            link = item['content'].get('clickThroughUrl', {}).get('url', link)
            publisher = item['content'].get('provider', {}).get('displayName', publisher)

        st.markdown(f"**[{title}]({link})**") 
        st.caption(f"Source: {publisher}") 
        
        if item.get('relatedTickers'):
            st.write(item.get('relatedTickers'))
            
        st.divider()


def detect_intent(query: str):
    """
    LLM reasoning using Local Ollama API to map User Intent to Tool to Call.
    """
    prompt = f"""
    You are an intelligent financial assistant. Extract the correct stock ticker symbol and the tool needed based on the user query.
    
    Tools Available:
    - "get_stock_price" (for current price, quote)
    - "get_historical_data" (for trend, chart, history)
    - "get_stock_fundamentals" (for PE ratio, market cap, fundamentals, EPS)
    - "get_stock_news" (for news, headlines)
    
    Important Rules:
    1. If it's an Indian stock (NSE/BSE), append '.NS' or '.BO' to the ticker. (e.g., 'Infosys' -> 'INFY.NS').
    2. If the user asks for historical data/charts, extract the time period and map it EXACTLY to one of these valid yfinance periods: 
       ['1d', '5d', '1mo', '3mo', '6mo', '1y', '2y', '5y', '10y', 'ytd', 'max'].
       If they ask for history but DO NOT specify a timeframe, default to '1mo'.
    
    User Query: "{query}"
    
    Respond STRICTLY with a valid JSON object in this exact format, with no other text:
    {{"tool": "tool_name", "ticker": "TICKER_SYMBOL", "period": "MAPPED_PERIOD"}}
    """
        
    try:
        # Call the local Ollama instance
        response = ollama.chat(
            model='qwen2.5:3b',
            messages=[{'role': 'user', 'content': prompt}],
            format='json' # Pro-tip: This forces Ollama to only output valid JSON!
        )
        
        clean_json = response['message']['content'].strip()
        return json.loads(clean_json)
        
    except Exception as e:
        # If Ollama isn't running in the background, it will throw an error here
        st.error(f"Failed to communicate with local model. Is Ollama running? Error: {e}")
        return None


# --- MAIN UI LOGIC ---
query = st.text_input("Ask a question:", placeholder="e.g., 'Show me the 6 month chart for TCS'")

if st.button("Submit") and query:
    with st.spinner("Asking local AI and fetching data..."):
        
        intent_data = detect_intent(query)
        
        if intent_data:
            tool = intent_data.get("tool")
            ticker = intent_data.get("ticker")
            period = intent_data.get("period", "1mo")
            
            st.info(f"Local AI Logic: Decided to call `{tool}` for ticker `{ticker}` over period `{period}`.")
            
            try:
                if tool == "get_stock_price":
                    get_stock_price(ticker)
                elif tool == "get_historical_data":
                    get_historical_data(ticker, period)
                elif tool == "get_stock_fundamentals":
                    get_stock_fundamentals(ticker)
                elif tool == "get_stock_news":
                    get_stock_news(ticker)
                else:
                    st.error("Tool not recognized by the local model.")
            except Exception as e:
                st.error(f"Error fetching data from Yahoo Finance: {e}")