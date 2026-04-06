"""
分析报告生成模块
================
生成详细的HTML格式分析报告。
"""

import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import argparse
import sys
import json
import os


def get_stock_data(symbol, days=60):
    """获取股票历史数据"""
    def _fetch():
        df = ak.stock_zh_a_hist(symbol=symbol, period="daily", adjust="qfq")
        return df
    
    try:
        df = _fetch()
        df = df.tail(days).reset_index(drop=True)
        return df
    except Exception as e:
        print(f"❌ 获取数据失败: {e}")
        return pd.DataFrame()


def calculate_indicators(df):
    """计算技术指标"""
    df = df.copy()
    
    df['成交量_MA5'] = df['成交量'].rolling(window=5).mean()
    df['成交量_MA10'] = df['成交量'].rolling(window=10).mean()
    
    delta = df['收盘'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=6).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=6).mean()
    rs = gain / loss
    df['RSI6'] = 100 * rs / (1 + rs)
    
    gain12 = (delta.where(delta > 0, 0)).rolling(window=12).mean()
    loss12 = (-delta.where(delta < 0, 0)).rolling(window=12).mean()
    rs12 = gain12 / loss12
    df['RSI12'] = 100 * rs12 / (1 + rs12)
    
    gain24 = (delta.where(delta > 0, 0)).rolling(window=24).mean()
    loss24 = (-delta.where(delta < 0, 0)).rolling(window=24).mean()
    rs24 = gain24 / loss24
    df['RSI24'] = 100 * rs24 / (1 + rs24)
    
    ema_fast = df['收盘'].ewm(span=12, adjust=False).mean()
    ema_slow = df['收盘'].ewm(span=26, adjust=False).mean()
    df['DIF'] = ema_fast - ema_slow
    df['DEA'] = df['DIF'].ewm(span=9, adjust=False).mean()
    df['MACD'] = (df['DIF'] - df['DEA']) * 2
    
    low_n = df['最低'].rolling(window=9).min()
    high_n = df['最高'].rolling(window=9).max()
    df['RSV'] = (df['收盘'] - low_n) / (high_n - low_n) * 100
    df['K'] = df['RSV'].ewm(alpha=1/3, adjust=False).mean()
    df['D'] = df['K'].ewm(alpha=1/3, adjust=False).mean()
    df['J'] = 3 * df['K'] - 2 * df['D']
    
    df['MA5'] = df['收盘'].rolling(window=5).mean()
    df['MA10'] = df['收盘'].rolling(window=10).mean()
    df['MA20'] = df['收盘'].rolling(window=20).mean()
    df['MA60'] = df['收盘'].rolling(window=60).mean()
    
    return df


def generate_html_report(df, symbol, output_path=None):
    """
    生成HTML格式报告
    
    参数:
        df: 包含指标数据的DataFrame
        symbol: 股票代码
        output_path: 输出文件路径
    
    返回:
        str HTML内容
    """
    latest = df.iloc[-1]
    prev = df.iloc[-2]
    
    price_change = (latest['收盘'] - prev['收盘']) / prev['收盘'] * 100
    vol_ratio = latest['成交量'] / latest['成交量_MA5'] if latest['成交量_MA5'] > 0 else 1
    
    vol_status = "放量" if vol_ratio > 1.2 else ("缩量" if vol_ratio < 0.8 else "平量")
    
    if price_change > 0 and vol_status == "放量":
        vp_pattern = "量价齐升"
        vp_signal = "看多"
        vp_color = "#28a745"
    elif price_change > 0 and vol_status == "缩量":
        vp_pattern = "量价背离"
        vp_signal = "谨慎"
        vp_color = "#ffc107"
    elif price_change < 0 and vol_status == "放量":
        vp_pattern = "放量下跌"
        vp_signal = "看空"
        vp_color = "#dc3545"
    elif price_change < 0 and vol_status == "缩量":
        vp_pattern = "缩量下跌"
        vp_signal = "观望"
        vp_color = "#17a2b8"
    else:
        vp_pattern = "平量整理"
        vp_signal = "中性"
        vp_color = "#6c757d"
    
    rsi_status = "超买" if latest['RSI6'] > 70 else ("超卖" if latest['RSI6'] < 30 else "正常")
    kdj_status = "超买" if latest['K'] > 80 and latest['D'] > 80 else ("超卖" if latest['K'] < 20 and latest['D'] < 20 else "正常")
    
    macd_cross = "金叉" if latest['DIF'] > latest['DEA'] else "死叉"
    macd_position = "零轴上方" if latest['DIF'] > 0 and latest['DEA'] > 0 else ("零轴下方" if latest['DIF'] < 0 and latest['DEA'] < 0 else "零轴附近")
    
    buy_signals = []
    sell_signals = []
    
    if latest['RSI6'] < 30:
        buy_signals.append(f"RSI超卖 ({latest['RSI6']:.2f})")
    elif latest['RSI6'] > 70:
        sell_signals.append(f"RSI超买 ({latest['RSI6']:.2f})")
    
    if latest['J'] < 10:
        buy_signals.append(f"J值极度超卖 ({latest['J']:.2f})")
    elif latest['J'] > 90:
        sell_signals.append(f"J值极度超买 ({latest['J']:.2f})")
    
    if latest['K'] < 20 and latest['D'] < 20:
        buy_signals.append(f"KDJ超卖区 (K={latest['K']:.2f})")
    elif latest['K'] > 80 and latest['D'] > 80:
        sell_signals.append(f"KDJ超买区 (K={latest['K']:.2f})")
    
    if latest['DIF'] > latest['DEA'] and prev['DIF'] <= prev['DEA']:
        buy_signals.append("MACD金叉")
    elif latest['DIF'] < latest['DEA'] and prev['DIF'] >= prev['DEA']:
        sell_signals.append("MACD死叉")
    
    if price_change > 0 and vol_ratio > 1.2:
        buy_signals.append("量价齐升")
    elif price_change > 0 and vol_ratio < 0.8:
        sell_signals.append("量价背离")
    
    buy_count = len(buy_signals)
    sell_count = len(sell_signals)
    
    if buy_count >= 4:
        recommendation = "强烈买入"
        rec_color = "#28a745"
        position = "70-80%"
        action = "立即买入"
    elif buy_count >= 2:
        recommendation = "买入"
        rec_color = "#5cb85c"
        position = "50-60%"
        action = "逢低买入"
    elif sell_count >= 4:
        recommendation = "强烈卖出"
        rec_color = "#dc3545"
        position = "建议清仓"
        action = "立即卖出"
    elif sell_count >= 2:
        recommendation = "卖出"
        rec_color = "#d9534f"
        position = "建议减仓"
        action = "逢高减仓"
    elif buy_count >= 1 and sell_count >= 1:
        recommendation = "持仓观望"
        rec_color = "#17a2b8"
        position = "维持当前仓位"
        action = "持有"
    elif buy_count >= 1:
        recommendation = "持仓"
        rec_color = "#17a2b8"
        position = "维持当前仓位"
        action = "持有"
    elif sell_count >= 1:
        recommendation = "减仓"
        rec_color = "#ffc107"
        position = "减至半仓"
        action = "部分减仓"
    else:
        recommendation = "观望"
        rec_color = "#6c757d"
        position = "空仓"
        action = "暂不操作"
    
    dates = df['日期'].tolist() if '日期' in df.columns else df.index.tolist()
    prices = df['收盘'].tolist()
    volumes = df['成交量'].tolist()
    ma5 = df['MA5'].tolist()
    ma10 = df['MA10'].tolist()
    ma20 = df['MA20'].tolist()
    
    html_content = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>个股量价分析报告 - {symbol}</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            min-height: 100vh;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }}
        .header h1 {{
            font-size: 32px;
            margin-bottom: 10px;
        }}
        .header .subtitle {{
            font-size: 16px;
            opacity: 0.9;
        }}
        .content {{
            padding: 30px;
        }}
        .card {{
            background: #f8f9fa;
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 20px;
            border-left: 4px solid #667eea;
        }}
        .card h2 {{
            color: #333;
            margin-bottom: 15px;
            font-size: 20px;
        }}
        .price-info {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }}
        .price-item {{
            background: white;
            padding: 15px;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        .price-item .label {{
            color: #666;
            font-size: 14px;
            margin-bottom: 5px;
        }}
        .price-item .value {{
            font-size: 24px;
            font-weight: bold;
            color: #333;
        }}
        .price-item .value.up {{
            color: #dc3545;
        }}
        .price-item .value.down {{
            color: #28a745;
        }}
        .indicator-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
        }}
        .indicator-card {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        .indicator-card h3 {{
            color: #667eea;
            margin-bottom: 15px;
            font-size: 18px;
        }}
        .indicator-row {{
            display: flex;
            justify-content: space-between;
            padding: 8px 0;
            border-bottom: 1px solid #eee;
        }}
        .indicator-row:last-child {{
            border-bottom: none;
        }}
        .indicator-row .label {{
            color: #666;
        }}
        .indicator-row .value {{
            font-weight: 600;
            color: #333;
        }}
        .signal-box {{
            padding: 15px;
            border-radius: 8px;
            margin: 10px 0;
        }}
        .signal-box.buy {{
            background: #d4edda;
            border-left: 4px solid #28a745;
        }}
        .signal-box.sell {{
            background: #f8d7da;
            border-left: 4px solid #dc3545;
        }}
        .signal-box h4 {{
            margin-bottom: 10px;
            font-size: 16px;
        }}
        .signal-box ul {{
            list-style: none;
            padding-left: 0;
        }}
        .signal-box li {{
            padding: 5px 0;
            padding-left: 20px;
            position: relative;
        }}
        .signal-box li:before {{
            content: '✓';
            position: absolute;
            left: 0;
            color: inherit;
        }}
        .recommendation-box {{
            background: {rec_color};
            color: white;
            padding: 30px;
            border-radius: 12px;
            text-align: center;
            margin: 20px 0;
        }}
        .recommendation-box h2 {{
            font-size: 36px;
            margin-bottom: 10px;
        }}
        .recommendation-box p {{
            font-size: 18px;
            opacity: 0.9;
        }}
        .chart-container {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin: 20px 0;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        .chart-container h3 {{
            color: #667eea;
            margin-bottom: 15px;
        }}
        .footer {{
            background: #f8f9fa;
            padding: 20px;
            text-align: center;
            color: #666;
            font-size: 14px;
        }}
        .risk-warning {{
            background: #fff3cd;
            border: 1px solid #ffc107;
            border-radius: 8px;
            padding: 15px;
            margin: 20px 0;
        }}
        .risk-warning h4 {{
            color: #856404;
            margin-bottom: 10px;
        }}
        .risk-warning ul {{
            color: #856404;
            padding-left: 20px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 个股量价分析报告</h1>
            <div class="subtitle">股票代码: {symbol} | 分析日期: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>
        </div>
        
        <div class="content">
            <div class="price-info">
                <div class="price-item">
                    <div class="label">最新价格</div>
                    <div class="value">{latest['收盘']:.2f} 元</div>
                </div>
                <div class="price-item">
                    <div class="label">涨跌幅</div>
                    <div class="value {'up' if price_change > 0 else 'down'}">{price_change:+.2f}%</div>
                </div>
                <div class="price-item">
                    <div class="label">成交量</div>
                    <div class="value">{latest['成交量']/10000:.2f} 万手</div>
                </div>
                <div class="price-item">
                    <div class="label">量比</div>
                    <div class="value">{vol_ratio:.2f}</div>
                </div>
            </div>
            
            <div class="recommendation-box">
                <h2>{recommendation}</h2>
                <p>操作行动: {action}</p>
                <p>建议仓位: {position}</p>
            </div>
            
            <div class="card">
                <h2>📈 量价分析</h2>
                <div class="indicator-grid">
                    <div class="indicator-card">
                        <h3>量价形态</h3>
                        <div class="indicator-row">
                            <span class="label">成交量状态</span>
                            <span class="value">{vol_status} ({vol_ratio:.2f}倍)</span>
                        </div>
                        <div class="indicator-row">
                            <span class="label">价格趋势</span>
                            <span class="value">{'上涨' if price_change > 0 else '下跌'}</span>
                        </div>
                        <div class="indicator-row">
                            <span class="label">量价形态</span>
                            <span class="value" style="color: {vp_color}">{vp_pattern}</span>
                        </div>
                        <div class="indicator-row">
                            <span class="label">量价信号</span>
                            <span class="value">{vp_signal}</span>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="card">
                <h2>📊 技术指标</h2>
                <div class="indicator-grid">
                    <div class="indicator-card">
                        <h3>RSI 指标</h3>
                        <div class="indicator-row">
                            <span class="label">RSI(6)</span>
                            <span class="value">{latest['RSI6']:.2f}</span>
                        </div>
                        <div class="indicator-row">
                            <span class="label">RSI(12)</span>
                            <span class="value">{latest['RSI12']:.2f}</span>
                        </div>
                        <div class="indicator-row">
                            <span class="label">RSI(24)</span>
                            <span class="value">{latest['RSI24']:.2f}</span>
                        </div>
                        <div class="indicator-row">
                            <span class="label">RSI状态</span>
                            <span class="value" style="color: {'#dc3545' if rsi_status == '超买' else '#28a745' if rsi_status == '超卖' else '#333'}">{rsi_status}</span>
                        </div>
                    </div>
                    
                    <div class="indicator-card">
                        <h3>MACD 指标</h3>
                        <div class="indicator-row">
                            <span class="label">DIF</span>
                            <span class="value">{latest['DIF']:.4f}</span>
                        </div>
                        <div class="indicator-row">
                            <span class="label">DEA</span>
                            <span class="value">{latest['DEA']:.4f}</span>
                        </div>
                        <div class="indicator-row">
                            <span class="label">MACD柱</span>
                            <span class="value">{latest['MACD']:.4f}</span>
                        </div>
                        <div class="indicator-row">
                            <span class="label">交叉状态</span>
                            <span class="value" style="color: {'#28a745' if macd_cross == '金叉' else '#dc3545'}">{macd_cross}</span>
                        </div>
                        <div class="indicator-row">
                            <span class="label">位置</span>
                            <span class="value">{macd_position}</span>
                        </div>
                    </div>
                    
                    <div class="indicator-card">
                        <h3>KDJ 指标</h3>
                        <div class="indicator-row">
                            <span class="label">K值</span>
                            <span class="value">{latest['K']:.2f}</span>
                        </div>
                        <div class="indicator-row">
                            <span class="label">D值</span>
                            <span class="value">{latest['D']:.2f}</span>
                        </div>
                        <div class="indicator-row">
                            <span class="label">J值</span>
                            <span class="value">{latest['J']:.2f}</span>
                        </div>
                        <div class="indicator-row">
                            <span class="label">KDJ状态</span>
                            <span class="value" style="color: {'#dc3545' if kdj_status == '超买' else '#28a745' if kdj_status == '超卖' else '#333'}">{kdj_status}</span>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="card">
                <h2>🎯 买卖信号</h2>
                <div class="indicator-grid">
                    <div class="signal-box buy">
                        <h4>✅ 买入信号 ({len(buy_signals)}条)</h4>
                        <ul>
                            {''.join([f'<li>{s}</li>' for s in buy_signals]) if buy_signals else '<li>暂无买入信号</li>'}
                        </ul>
                    </div>
                    
                    <div class="signal-box sell">
                        <h4>❌ 卖出信号 ({len(sell_signals)}条)</h4>
                        <ul>
                            {''.join([f'<li>{s}</li>' for s in sell_signals]) if sell_signals else '<li>暂无卖出信号</li>'}
                        </ul>
                    </div>
                </div>
            </div>
            
            <div class="card">
                <h2>📉 价格走势图</h2>
                <div class="chart-container">
                    <canvas id="priceChart"></canvas>
                </div>
            </div>
            
            <div class="card">
                <h2>📊 成交量图</h2>
                <div class="chart-container">
                    <canvas id="volumeChart"></canvas>
                </div>
            </div>
            
            <div class="risk-warning">
                <h4>⚠️ 风险提示</h4>
                <ul>
                    <li>本分析报告仅供参考，不构成投资建议</li>
                    <li>技术分析存在局限性，请结合基本面分析</li>
                    <li>市场环境变化会影响策略有效性，需动态调整</li>
                    <li>请严格执行风险控制规则，避免过度交易</li>
                    <li>投资有风险，入市需谨慎</li>
                </ul>
            </div>
        </div>
        
        <div class="footer">
            <p>中国股票市场量价分析技能 | 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
    </div>
    
    <script>
        const ctx1 = document.getElementById('priceChart').getContext('2d');
        new Chart(ctx1, {{
            type: 'line',
            data: {{
                labels: {dates[-30:]},
                datasets: [
                    {{
                        label: '收盘价',
                        data: {prices[-30:]},
                        borderColor: '#667eea',
                        backgroundColor: 'rgba(102, 126, 234, 0.1)',
                        borderWidth: 2,
                        fill: true,
                        tension: 0.4
                    }},
                    {{
                        label: 'MA5',
                        data: {ma5[-30:]},
                        borderColor: '#ffc107',
                        borderWidth: 1,
                        fill: false,
                        tension: 0.4
                    }},
                    {{
                        label: 'MA10',
                        data: {ma10[-30:]},
                        borderColor: '#28a745',
                        borderWidth: 1,
                        fill: false,
                        tension: 0.4
                    }},
                    {{
                        label: 'MA20',
                        data: {ma20[-30:]},
                        borderColor: '#dc3545',
                        borderWidth: 1,
                        fill: false,
                        tension: 0.4
                    }}
                ]
            }},
            options: {{
                responsive: true,
                plugins: {{
                    legend: {{
                        position: 'top',
                    }}
                }},
                scales: {{
                    y: {{
                        beginAtZero: false
                    }}
                }}
            }}
        }});
        
        const ctx2 = document.getElementById('volumeChart').getContext('2d');
        new Chart(ctx2, {{
            type: 'bar',
            data: {{
                labels: {dates[-30:]},
                datasets: [{{
                    label: '成交量',
                    data: {volumes[-30:]},
                    backgroundColor: 'rgba(102, 126, 234, 0.6)',
                    borderColor: '#667eea',
                    borderWidth: 1
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{
                    legend: {{
                        position: 'top',
                    }}
                }},
                scales: {{
                    y: {{
                        beginAtZero: true
                    }}
                }}
            }}
        }});
    </script>
</body>
</html>"""
    
    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        print(f"✅ 报告已生成: {output_path}")
    
    return html_content


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="生成个股分析报告")
    parser.add_argument("--stock", "-s", type=str, required=True, help="股票代码")
    parser.add_argument("--days", "-d", type=int, default=60, help="分析天数，默认60天")
    parser.add_argument("--output", "-o", type=str, help="输出文件路径（HTML格式）")
    
    args = parser.parse_args()
    
    if not args.output:
        args.output = f"report_{args.stock}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
    
    print(f"\n{'='*60}")
    print(f"📊 生成个股分析报告")
    print(f"{'='*60}\n")
    print(f"股票代码: {args.stock}")
    print(f"分析天数: {args.days}")
    print(f"输出文件: {args.output}\n")
    
    df = get_stock_data(args.stock, args.days)
    
    if df.empty:
        print("❌ 无法获取数据，报告生成失败")
        sys.exit(1)
    
    print("📊 计算技术指标...")
    df = calculate_indicators(df)
    
    print("📊 生成HTML报告...")
    generate_html_report(df, args.stock, args.output)
    
    print(f"\n{'='*60}")
    print(f"✅ 报告生成完成")
    print(f"{'='*60}\n")
