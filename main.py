import os
import logging
import yfinance as yf
import pandas_ta as ta
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler

logging.basicConfig(level=logging.INFO)

MASTER_PASSKEY = "NAS.IO v2"
PASSWORD = range(1)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🔮 **NAS.IO Oracle** - AI Market Analyst\n\n"
        "Legendary signals for Stocks, Gold (XAUUSD), Forex & more.\n"
        "🔑 Use /login → NAS.IO v2\n\n"
        "Commands:\n"
        "/analyze <ticker> → Powerful signals\n"
        "/signals → Strategy guide\n"
        "/help → More info\n\n"
        "⚠️ Not financial advice. Trade responsibly."
    )

async def login_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔑 Enter passkey:")
    return PASSWORD

async def login_password(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.text.strip() == MASTER_PASSKEY:
        context.user_data['authenticated'] = True
        await update.message.reply_text("✅ Oracle Access Granted!\nUse /analyze GC=F for Gold.")
    else:
        await update.message.reply_text("❌ Wrong passkey.")
    return ConversationHandler.END

def get_market_analysis(ticker_symbol: str) -> str:
    try:
        ticker_symbol = ticker_symbol.upper().strip()
        hist = yf.download(ticker_symbol, period="1mo", interval="1d", progress=False)
        if hist.empty:
            return "❌ No data found. Try: GC=F (Gold), EURUSD=X, AAPL, ^GSPC"

        # Indicators
        hist['SMA20'] = ta.sma(hist['Close'], length=20)
        hist['SMA50'] = ta.sma(hist['Close'], length=50)
        hist['RSI'] = ta.rsi(hist['Close'], length=14)
        hist['MACD'] = ta.macd(hist['Close'])['MACD_12_26_9']
        bb = ta.bbands(hist['Close'])
        hist['BB_upper'] = bb['BBU_5_2.0']
        hist['BB_lower'] = bb['BBL_5_2.0']

        latest = hist.iloc[-1]
        prev = hist.iloc[-2] if len(hist) > 1 else latest

        # Signal Logic (Improved)
        signal = "HOLD"
        strength = "Weak"
        po_action = "Wait"
        expiry = "5-15 min"

        ma_bull = latest['SMA20'] > latest['SMA50'] and prev['SMA20'] <= prev['SMA50']
        ma_bear = latest['SMA20'] < latest['SMA50'] and prev['SMA20'] >= prev['SMA50']
        rsi_oversold = latest['RSI'] < 35
        rsi_overbought = latest['RSI'] > 65
        macd_bull = latest['MACD'] > 0 and prev['MACD'] <= 0

        if ma_bull and rsi_oversold and macd_bull:
            signal = "🟢 STRONG BUY"
            strength = "Strong"
            po_action = "Open UP"
            expiry = "5-10 min"
        elif ma_bear and rsi_overbought:
            signal = "🔴 STRONG SELL"
            strength = "Strong"
            po_action = "Open DOWN"
            expiry = "5-10 min"
        elif ma_bull or (rsi_oversold and latest['Close'] < latest['BB_lower']):
            signal = "🟢 BUY"
            strength = "Medium"
            po_action = "Open UP"
        elif ma_bear or (rsi_overbought and latest['Close'] > latest['BB_upper']):
            signal = "🔴 SELL"
            strength = "Medium"
            po_action = "Open DOWN"

        analysis = f"**🔮 NAS.IO Oracle Analysis**\n"
        analysis += f"**Asset**: {ticker_symbol}\n"
        analysis += f"**Price**: {latest['Close']:.4f}\n"
        analysis += f"**Signal**: {signal} ({strength})\n"
        analysis += f"**RSI**: {latest['RSI']:.1f}\n"
        analysis += f"**Pocket Option**: **{po_action}** (Expiry: {expiry})\n\n"

        if "GC=F" in ticker_symbol:
            analysis += "💡 Gold Tip: Watch USD strength & news.\n"

        analysis += "⚠️ Not financial advice. Use risk management."
        return analysis
    except Exception as e:
        return f"❌ Error: {str(e)[:80]}\nTry GC=F for Gold."

async def analyze(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get('authenticated'):
        await update.message.reply_text("🔒 Please /login first.")
        return
    if not context.args:
        await update.message.reply_text("Usage: /analyze GC=F")
        return
    result = get_market_analysis(" ".join(context.args))
    await update.message.reply_text(result, parse_mode='Markdown')

async def signals(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get('authenticated'):
        await update.message.reply_text("🔒 Please /login first.")
        return
    await update.message.reply_text(
        "📈 **Oracle Strategies**:\n"
        "• Strong MA + RSI + MACD alignment\n"
        "• Pocket Option: Use 5-10 min expiry on strong signals\n"
        "• Always confirm with chart & manage risk."
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Send /analyze followed by ticker (e.g. GC=F, EURUSD=X, AAPL)")

def main():
    TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    app = Application.builder().token(TOKEN).build()
    
    login_handler = ConversationHandler(
        entry_points=[CommandHandler('login', login_start)],
        states={PASSWORD: [MessageHandler(filters.TEXT & ~filters.COMMAND, login_password)]},
        fallbacks=[],
    )
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(login_handler)
    app.add_handler(CommandHandler("analyze", analyze))
    app.add_handler(CommandHandler("signals", signals))
    app.add_handler(CommandHandler("help", help_cmd))
    
    print("🔮 NAS.IO Oracle Bot is running!")
    app.run_polling()

if __name__ == '__main__':
    main()
