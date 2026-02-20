# paper_trading_app.py

import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import datetime
from datetime import datetime, timedelta
import time

# Page configuration
st.set_page_config(
    page_title="Paper Trading Pro - Learn Stock Trading",
    page_layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better UI
st.markdown("""
    <style>
    .main {
        padding: 0rem 1rem;
    }
    .stButton>button {
        width: 100%;
        background-color: #4CAF50;
        color: white;
        font-weight: bold;
    }
    .buy-button>button {
        background-color: #4CAF50;
    }
    .sell-button>button {
        background-color: #f44336;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .profit {
        color: #4CAF50;
        font-weight: bold;
    }
    .loss {
        color: #f44336;
        font-weight: bold;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize session state
def init_session_state():
    if 'portfolio' not in st.session_state:
        st.session_state.portfolio = {
            'cash': 100000.00,  # Starting with $100,000 virtual money
            'holdings': {},  # Symbol: {'shares': x, 'avg_price': y}
            'transactions': [],
            'watchlist': ['AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA']
        }
    
    if 'current_prices' not in st.session_state:
        st.session_state.current_prices = {}
    
    if 'last_update' not in st.session_state:
        st.session_state.last_update = datetime.now()

# Initialize session
init_session_state()

# Helper functions
def get_live_price(symbol):
    """Get real-time stock price from Yahoo Finance"""
    try:
        ticker = yf.Ticker(symbol)
        data = ticker.history(period='1d', interval='1m')
        if not data.empty:
            current_price = data['Close'].iloc[-1]
            change = data['Close'].iloc[-1] - data['Open'].iloc[0]
            change_percent = (change / data['Open'].iloc[0]) * 100
            return {
                'price': current_price,
                'change': change,
                'change_percent': change_percent,
                'high': data['High'].max(),
                'low': data['Low'].min(),
                'volume': data['Volume'].sum()
            }
    except Exception as e:
        return None
    return None

def get_stock_chart(symbol, period='1d'):
    """Get stock chart data"""
    try:
        ticker = yf.Ticker(symbol)
        if period == '1d':
            data = ticker.history(period='1d', interval='1m')
        elif period == '5d':
            data = ticker.history(period='5d', interval='15m')
        elif period == '1mo':
            data = ticker.history(period='1mo', interval='1h')
        else:
            data = ticker.history(period=period)
        return data
    except Exception as e:
        return None

def create_stock_chart(data, symbol):
    """Create interactive stock chart"""
    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.05,
        row_heights=[0.6, 0.2, 0.2],
        subplot_titles=(f'{symbol} Price', 'Volume', 'RSI')
    )
    
    # Candlestick chart
    fig.add_trace(
        go.Candlestick(
            x=data.index,
            open=data['Open'],
            high=data['High'],
            low=data['Low'],
            close=data['Close'],
            name='Price'
        ),
        row=1, col=1
    )
    
    # Volume bars
    colors = ['red' if data['Open'].iloc[i] > data['Close'].iloc[i] 
              else 'green' for i in range(len(data))]
    
    fig.add_trace(
        go.Bar(
            x=data.index,
            y=data['Volume'],
            name='Volume',
            marker_color=colors
        ),
        row=2, col=1
    )
    
    # RSI
    rsi = calculate_rsi(data['Close'])
    fig.add_trace(
        go.Scatter(
            x=data.index,
            y=rsi,
            name='RSI',
            line=dict(color='purple')
        ),
        row=3, col=1
    )
    
    # Add RSI levels
    fig.add_hline(y=70, line_dash="dash", line_color="red", row=3, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="green", row=3, col=1)
    
    fig.update_layout(
        height=600,
        showlegend=False,
        xaxis_rangeslider_visible=False
    )
    
    return fig

def calculate_rsi(prices, period=14):
    """Calculate RSI indicator"""
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def execute_trade(symbol, action, shares, price):
    """Execute buy/sell orders"""
    total_cost = shares * price
    
    if action == 'Buy':
        if total_cost <= st.session_state.portfolio['cash']:
            # Update cash
            st.session_state.portfolio['cash'] -= total_cost
            
            # Update holdings
            if symbol in st.session_state.portfolio['holdings']:
                old_shares = st.session_state.portfolio['holdings'][symbol]['shares']
                old_avg = st.session_state.portfolio['holdings'][symbol]['avg_price']
                new_shares = old_shares + shares
                new_avg = ((old_avg * old_shares) + (price * shares)) / new_shares
                st.session_state.portfolio['holdings'][symbol] = {
                    'shares': new_shares,
                    'avg_price': new_avg
                }
            else:
                st.session_state.portfolio['holdings'][symbol] = {
                    'shares': shares,
                    'avg_price': price
                }
            
            # Record transaction
            st.session_state.portfolio['transactions'].append({
                'date': datetime.now(),
                'symbol': symbol,
                'action': action,
                'shares': shares,
                'price': price,
                'total': total_cost
            })
            
            return True, f"Successfully bought {shares} shares of {symbol}"
        else:
            return False, f"Insufficient funds! Need ${total_cost:,.2f}, have ${st.session_state.portfolio['cash']:,.2f}"
    
    elif action == 'Sell':
        if symbol in st.session_state.portfolio['holdings'] and \
           st.session_state.portfolio['holdings'][symbol]['shares'] >= shares:
            
            # Update cash
            st.session_state.portfolio['cash'] += total_cost
            
            # Update holdings
            st.session_state.portfolio['holdings'][symbol]['shares'] -= shares
            if st.session_state.portfolio['holdings'][symbol]['shares'] == 0:
                del st.session_state.portfolio['holdings'][symbol]
            
            # Record transaction
            st.session_state.portfolio['transactions'].append({
                'date': datetime.now(),
                'symbol': symbol,
                'action': action,
                'shares': shares,
                'price': price,
                'total': total_cost
            })
            
            return True, f"Successfully sold {shares} shares of {symbol}"
        else:
            return False, f"Insufficient shares! You own {st.session_state.portfolio['holdings'].get(symbol, {}).get('shares', 0)} shares"

def calculate_portfolio_value():
    """Calculate total portfolio value"""
    total_value = st.session_state.portfolio['cash']
    
    for symbol, holding in st.session_state.portfolio['holdings'].items():
        if symbol in st.session_state.current_prices:
            current_price = st.session_state.current_prices[symbol]['price']
            total_value += holding['shares'] * current_price
    
    return total_value

def calculate_daily_change():
    """Calculate daily P&L"""
    total_change = 0
    for symbol, holding in st.session_state.portfolio['holdings'].items():
        if symbol in st.session_state.current_prices:
            current_data = st.session_state.current_prices[symbol]
            total_change += holding['shares'] * current_data['change']
    
    return total_change

# Main app layout
st.title("📈 Paper Trading Pro - Learn Stock Trading Risk-Free")
st.markdown("Trade with **$100,000 virtual money** using real market data")

# Sidebar
with st.sidebar:
    st.header("📊 Account Overview")
    
    # Portfolio value
    portfolio_value = calculate_portfolio_value()
    daily_change = calculate_daily_change()
    daily_change_percent = (daily_change / portfolio_value) * 100 if portfolio_value > 0 else 0
    
    st.metric(
        "Portfolio Value",
        f"${portfolio_value:,.2f}",
        f"{daily_change:+,.2f} ({daily_change_percent:+.2f}%)"
    )
    
    st.metric("Cash Balance", f"${st.session_state.portfolio['cash']:,.2f}")
    
    # Quick actions
    st.header("⚡ Quick Actions")
    if st.button("🔄 Refresh Prices"):
        st.rerun()
    
    if st.button("🏠 Reset Portfolio"):
        st.session_state.portfolio = {
            'cash': 100000.00,
            'holdings': {},
            'transactions': [],
            'watchlist': ['AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA']
        }
        st.rerun()

# Main content tabs
tab1, tab2, tab3, tab4 = st.tabs(["📈 Trade", "📊 Portfolio", "📜 History", "🔍 Watchlist"])

# Tab 1: Trading
with tab1:
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("Market Overview")
        
        # Stock selector
        default_symbols = ['AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA', 'META', 'NVDA', 'JPM']
        selected_symbol = st.selectbox(
            "Select Stock",
            default_symbols + st.session_state.portfolio['watchlist']
        )
        
        # Stock chart
        if selected_symbol:
            chart_data = get_stock_chart(selected_symbol, period='1d')
            if chart_data is not None:
                fig = create_stock_chart(chart_data, selected_symbol)
                st.plotly_chart(fig, use_container_width=True)
                
                # Time period selector
                period = st.select_slider(
                    "Chart Period",
                    options=['1d', '5d', '1mo', '3mo', '1y'],
                    value='1d'
                )
    
    with col2:
        st.subheader("Place Order")
        
        # Get live price
        price_data = get_live_price(selected_symbol)
        if price_data:
            st.session_state.current_prices[selected_symbol] = price_data
            
            # Stock info
            st.markdown(f"### {selected_symbol}")
            st.markdown(f"**Current Price:** ${price_data['price']:.2f}")
            change_color = "green" if price_data['change'] >= 0 else "red"
            st.markdown(f"**Change:** <span style='color:{change_color}'>{price_data['change']:+.2f} ({price_data['change_percent']:+.2f}%)</span>", unsafe_allow_html=True)
            st.markdown(f"**Day High:** ${price_data['high']:.2f}")
            st.markdown(f"**Day Low:** ${price_data['low']:.2f}")
            st.markdown(f"**Volume:** {price_data['volume']:,.0f}")
            
            # Trading form
            with st.form(key='trade_form'):
                shares = st.number_input(
                    "Number of Shares",
                    min_value=1,
                    value=1,
                    step=1
                )
                
                total_value = shares * price_data['price']
                st.markdown(f"**Total Value:** ${total_value:,.2f}")
                
                col_buy, col_sell = st.columns(2)
                
                with col_buy:
                    buy_submitted = st.form_submit_button("BUY", use_container_width=True)
                    if buy_submitted:
                        success, message = execute_trade(
                            selected_symbol, 'Buy', shares, price_data['price']
                        )
                        if success:
                            st.success(message)
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error(message)
                
                with col_sell:
                    sell_submitted = st.form_submit_button("SELL", use_container_width=True)
                    if sell_submitted:
                        success, message = execute_trade(
                            selected_symbol, 'Sell', shares, price_data['price']
                        )
                        if success:
                            st.success(message)
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error(message)

# Tab 2: Portfolio
with tab2:
    st.subheader("Your Holdings")
    
    if st.session_state.portfolio['holdings']:
        # Create holdings dataframe
        holdings_data = []
        for symbol, holding in st.session_state.portfolio['holdings'].items():
            current_price = st.session_state.current_prices.get(symbol, {}).get('price', holding['avg_price'])
            total_value = holding['shares'] * current_price
            cost_basis = holding['shares'] * holding['avg_price']
            profit_loss = total_value - cost_basis
            profit_loss_percent = (profit_loss / cost_basis) * 100 if cost_basis > 0 else 0
            
            holdings_data.append({
                'Symbol': symbol,
                'Shares': holding['shares'],
                'Avg Price': f"${holding['avg_price']:.2f}",
                'Current Price': f"${current_price:.2f}",
                'Total Value': f"${total_value:,.2f}",
                'P&L': f"${profit_loss:+,.2f}",
                'P&L %': f"{profit_loss_percent:+.2f}%"
            })
        
        df_holdings = pd.DataFrame(holdings_data)
        st.dataframe(df_holdings, use_container_width=True, hide_index=True)
        
        # Portfolio distribution pie chart
        fig = go.Figure(data=[go.Pie(
            labels=[h['Symbol'] for h in holdings_data],
            values=[float(h['Total Value'].replace('$', '').replace(',', '')) for h in holdings_data],
            hole=.3
        )])
        fig.update_layout(title="Portfolio Distribution")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("You don't have any holdings yet. Start trading to build your portfolio!")

# Tab 3: Transaction History
with tab3:
    st.subheader("Order History")
    
    if st.session_state.portfolio['transactions']:
        # Reverse to show newest first
        transactions = st.session_state.portfolio['transactions'][::-1]
        
        # Create transactions dataframe
        transactions_data = []
        for t in transactions:
            transactions_data.append({
                'Date': t['date'].strftime('%Y-%m-%d %H:%M'),
                'Symbol': t['symbol'],
                'Action': t['action'],
                'Shares': t['shares'],
                'Price': f"${t['price']:.2f}",
                'Total': f"${t['total']:,.2f}"
            })
        
        df_transactions = pd.DataFrame(transactions_data)
        st.dataframe(df_transactions, use_container_width=True, hide_index=True)
        
        # Performance chart
        if len(transactions) > 5:
            st.subheader("Portfolio Performance")
            # Calculate daily portfolio value (simplified)
            dates = []
            values = []
            for i in range(30):
                date = datetime.now() - timedelta(days=i)
                dates.append(date.strftime('%Y-%m-%d'))
                values.append(100000 + np.random.randint(-5000, 5000))  # Simulated data
            
            fig = go.Figure(data=go.Scatter(x=dates, y=values, mode='lines+markers'))
            fig.update_layout(title="30-Day Portfolio Performance (Simulated)")
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No transactions yet. Make your first trade to see history!")

# Tab 4: Watchlist
with tab4:
    st.subheader("Your Watchlist")
    
    # Add to watchlist
    new_symbol = st.text_input("Add Symbol to Watchlist", max_chars=10).upper()
    if st.button("Add to Watchlist") and new_symbol:
        if new_symbol not in st.session_state.portfolio['watchlist']:
            st.session_state.portfolio['watchlist'].append(new_symbol)
            st.success(f"Added {new_symbol} to watchlist")
            st.rerun()
    
    # Display watchlist
    if st.session_state.portfolio['watchlist']:
        watchlist_data = []
        for symbol in st.session_state.portfolio['watchlist']:
            price_data = get_live_price(symbol)
            if price_data:
                st.session_state.current_prices[symbol] = price_data
                watchlist_data.append({
                    'Symbol': symbol,
                    'Price': f"${price_data['price']:.2f}",
                    'Change': f"{price_data['change']:+.2f}",
                    'Change %': f"{price_data['change_percent']:+.2f}%"
                })
        
        if watchlist_data:
            df_watchlist = pd.DataFrame(watchlist_data)
            
            # Color code the changes
            def color_change(val):
                color = 'green' if float(val.split('+')[-1].replace('f', '')) > 0 else 'red'
                return f'color: {color}'
            
            styled_df = df_watchlist.style.applymap(color_change, subset=['Change', 'Change %'])
            st.dataframe(styled_df, use_container_width=True, hide_index=True)
            
            # Remove from watchlist
            remove_symbol = st.selectbox("Remove from Watchlist", st.session_state.portfolio['watchlist'])
            if st.button("Remove") and remove_symbol:
                st.session_state.portfolio['watchlist'].remove(remove_symbol)
                st.rerun()
    else:
        st.info("Your watchlist is empty. Add stocks to track them!")

# Footer
st.markdown("---")
st.markdown("""
    <div style='text-align: center'>
        <p>⚠️ This is a paper trading app for educational purposes only. All trades are simulated with virtual money.</p>
        <p>Data provided by Yahoo Finance. Prices may be delayed.</p>
    </div>
""", unsafe_allow_html=True)

# Auto-refresh every 60 seconds
if st.session_state.last_update:
    time_diff = (datetime.now() - st.session_state.last_update).seconds
    if time_diff > 60:
        st.session_state.last_update = datetime.now()
        st.rerun()