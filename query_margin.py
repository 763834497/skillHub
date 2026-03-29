import sys
sys.path.insert(0, 'skills/market-sentiment/scripts')
from fetch_market_data import get_margin_data

print('=' * 60)
print('📊 融资融券数据查询')
print('=' * 60)
print()

margin_df = get_margin_data(days=5)

if margin_df is not None and len(margin_df) > 0:
    print()
    print('【最近5个交易日融资融券数据】')
    print('-' * 60)
    
    for idx, row in margin_df.iterrows():
        print(f"日期: {row.get('信用交易日期', 'N/A')}")
        if '融资余额' in row:
            financing = row['融资余额']
            if isinstance(financing, (int, float)):
                print(f'  融资余额: {financing/100000000:.2f} 亿元')
            else:
                print(f'  融资余额: {financing}')
        if '融资买入额' in row:
            buy_amount = row['融资买入额']
            if isinstance(buy_amount, (int, float)):
                print(f'  融资买入额: {buy_amount/100000000:.2f} 亿元')
            else:
                print(f'  融资买入额: {buy_amount}')
        if '融资融券余额' in row:
            total = row['融资融券余额']
            if isinstance(total, (int, float)):
                print(f'  融资融券余额: {total/100000000:.2f} 亿元')
            else:
                print(f'  融资融券余额: {total}')
        print()
    
    latest = margin_df.iloc[-1]
    print('=' * 60)
    print('📈 最新融资余额（最近一个交易日）:')
    if '融资余额' in latest:
        financing = latest['融资余额']
        print(f'  💰 融资余额: {financing/100000000:.2f} 亿元')
        print(f'  💰 融资余额: {financing/1000000000000:.4f} 万亿元')
    if '融资买入额' in latest:
        buy_amount = latest['融资买入额']
        print(f'  📊 融资买入额: {buy_amount/100000000:.2f} 亿元')
    print('=' * 60)
    
    if len(margin_df) >= 2:
        prev = margin_df.iloc[-2]
        curr_financing = latest['融资余额']
        prev_financing = prev['融资余额']
        change = curr_financing - prev_financing
        change_pct = (change / prev_financing) * 100
        print()
        print('📉 融资余额变动:')
        print(f'  变动金额: {change/100000000:+.2f} 亿元')
        print(f'  变动比例: {change_pct:+.2f}%')
        print('=' * 60)
else:
    print('❌ 未获取到融资融券数据')
