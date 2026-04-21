from flask import Flask, request, jsonify
import yfinance as yf

app = Flask(__name__)

@app.route('/get_stock_price', methods=['GET'])
def get_stock_price():
    ticker = request.args.get('ticker')
    stock = yf.Ticker(ticker)
    info = stock.info
    return jsonify({
        "currentPrice": info.get('currentPrice', 'N/A'),
        "previousClose": info.get('previousClose', 'N/A'),
        "city": info.get('city', 'N/A')
    })

@app.route('/get_historical_data', methods=['GET'])
def get_historical_data():
    ticker = request.args.get('ticker')
    period = request.args.get('period', '1mo')
    stock = yf.Ticker(ticker)
    hist = stock.history(period=period)
    
    if hist.empty:
        return jsonify({"error": "No data found"})
        
    recent_data = hist[['Open', 'Close', 'High', 'Low']].tail(5)
    data_dict = {}
    for index, row in recent_data.iterrows():
        data_dict[index.strftime('%Y-%m-%d')] = {
            "Open": round(row["Open"], 2), "Close": round(row["Close"], 2),
            "High": round(row["High"], 2), "Low": round(row["Low"], 2)
        }
    return jsonify(data_dict)

@app.route('/get_stock_fundamentals', methods=['GET'])
def get_stock_fundamentals():
    ticker = request.args.get('ticker')
    stock = yf.Ticker(ticker)
    info = stock.info
    return jsonify({
        "PE_Ratio": info.get("trailingPE", "N/A"),
        "Market_Cap": info.get("marketCap", "N/A"),
        "EPS": info.get("trailingEps", "N/A")
    })

@app.route('/get_stock_news', methods=['GET'])
def get_stock_news():
    ticker = request.args.get('ticker')
    stock = yf.Ticker(ticker)
    news = stock.news
    formatted_news = []
    
    for item in news[:5]:
        title = item.get('title', "News Article")
        link = item.get('link', "#")
        if 'content' in item and isinstance(item['content'], dict):
            title = item['content'].get('title', title)
            link = item['content'].get('clickThroughUrl', {}).get('url', link)
        formatted_news.append({"title": title, "link": link})
        
    return jsonify(formatted_news)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)