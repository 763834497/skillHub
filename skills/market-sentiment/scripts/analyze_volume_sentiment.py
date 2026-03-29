"""
指标二：成交量 / 换手率 / 融资余额分析
=====================================
衡量资金热度、交易活跃度和杠杆资金的风险偏好。
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fetch_market_data import get_index_data, get_a_stock_spot, get_margin_data
from datetime import datetime
import pandas as pd
import numpy as np


def analyze_volume_sentiment():
    """
    分析成交量、换手率、融资余额等资金面指标
    
    返回:
        dict: 包含分析结果和评分
    """
    print("=" * 60)
    print("📊 指标二：成交量 / 换手率 / 融资余额分析")
    print("=" * 60)
    print()
    
    result = {
        "指标名称": "量能融资",
        "分析时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "成交额": None,
        "成交额趋势": None,
        "换手率统计": None,
        "融资余额": None,
        "融资变动": None,
        "融资占比": None,
        "人气判断": None,
        "操作建议": None,
        "得分": 0,
    }
    
    volume_score = 0
    turnover_score = 0
    margin_score = 0
    
    print("【一、成交额分析】")
    print("-" * 60)
    try:
        spot_df = get_a_stock_spot()
        
        if spot_df is not None and len(spot_df) > 0:
            if "成交额" in spot_df.columns:
                total_amount = spot_df["成交额"].sum()
            elif "amount" in spot_df.columns:
                total_amount = spot_df["amount"].sum()
            else:
                total_amount = 0
            
            total_amount_yi = total_amount / 100000000
            result["成交额"] = f"{total_amount_yi:.2f}亿"
            
            print(f"💰 两市总成交额: {total_amount_yi:.2f} 亿元")
            
            if total_amount_yi >= 10000:
                print(f"  ✅ 成交额突破万亿，市场活跃度高")
                volume_score = 100
            elif total_amount_yi >= 8000:
                print(f"  🟡 成交额接近万亿，市场活跃度中等")
                volume_score = 70
            elif total_amount_yi >= 5000:
                print(f"  ⚠️ 成交额偏低，市场活跃度一般")
                volume_score = 50
            else:
                print(f"  ❌ 成交额低迷，市场交投清淡")
                volume_score = 30
            
            result["成交额趋势"] = f"成交额 {total_amount_yi:.2f}亿"
            
    except Exception as e:
        print(f"⚠️ 成交额分析失败: {e}")
        volume_score = 50
    
    print()
    
    print("【二、换手率分析】")
    print("-" * 60)
    try:
        if spot_df is not None and len(spot_df) > 0:
            if "换手率" in spot_df.columns:
                turnover_col = spot_df["换手率"]
            elif "turnover" in spot_df.columns:
                turnover_col = spot_df["turnover"]
            else:
                turnover_col = None
            
            if turnover_col is not None:
                avg_turnover = turnover_col.mean()
                high_turnover_count = len(spot_df[turnover_col > 20])
                medium_turnover_count = len(spot_df[(turnover_col > 10) & (turnover_col <= 20)])
                
                result["换手率统计"] = {
                    "平均换手率": f"{avg_turnover:.2f}%",
                    "高换手个股(>20%)": high_turnover_count,
                    "中换手个股(10-20%)": medium_turnover_count,
                }
                
                print(f"🔄 市场平均换手率: {avg_turnover:.2f}%")
                print(f"  高换手个股(>20%): {high_turnover_count} 只")
                print(f"  中换手个股(10-20%): {medium_turnover_count} 只")
                
                if high_turnover_count > 100:
                    print(f"  ⚠️ 大量个股高换手，市场情绪可能过热")
                    turnover_score = 80
                elif high_turnover_count > 50:
                    print(f"  ✅ 部分个股高换手，投机情绪活跃")
                    turnover_score = 70
                elif avg_turnover > 5:
                    print(f"  🟡 市场换手率适中")
                    turnover_score = 60
                else:
                    print(f"  ❌ 市场换手率偏低，交投清淡")
                    turnover_score = 40
            else:
                print("⚠️ 未找到换手率数据")
                turnover_score = 50
                
    except Exception as e:
        print(f"⚠️ 换手率分析失败: {e}")
        turnover_score = 50
    
    print()
    
    print("【三、融资余额分析】")
    print("-" * 60)
    try:
        margin_df = get_margin_data(days=15)
        
        if margin_df is not None and len(margin_df) > 0:
            print(f"📊 融资融券数据列: {list(margin_df.columns)}")
            
            latest_margin = margin_df.iloc[-1]
            
            if "融资余额" in margin_df.columns:
                financing_balance = latest_margin["融资余额"]
                if isinstance(financing_balance, (int, float, np.integer, np.floating)):
                    financing_balance_yi = float(financing_balance) / 100000000
                    result["融资余额"] = f"{financing_balance_yi:.2f}亿"
                else:
                    result["融资余额"] = str(financing_balance)
                print(f"💰 最新融资余额: {result['融资余额']}")
            
            if len(margin_df) >= 2:
                prev_margin = margin_df.iloc[-2]
                if "融资余额" in margin_df.columns:
                    current_balance = float(latest_margin["融资余额"]) if isinstance(latest_margin["融资余额"], (int, float, np.integer, np.floating)) else 0
                    prev_balance = float(prev_margin["融资余额"]) if isinstance(prev_margin["融资余额"], (int, float, np.integer, np.floating)) else 0
                    
                    if prev_balance != 0:
                        change_pct = ((current_balance - prev_balance) / prev_balance) * 100
                        change_amount_yi = (current_balance - prev_balance) / 100000000
                        result["融资变动"] = f"{change_pct:+.2f}% ({change_amount_yi:+.2f}亿)"
                        print(f"📈 融资余额变动: {result['融资变动']}")
                        
                        if change_pct > 2:
                            print(f"  ✅ 融资余额大幅增加，杠杆资金积极")
                            margin_score = 80
                        elif change_pct > 0:
                            print(f"  🟡 融资余额小幅增加")
                            margin_score = 65
                        elif change_pct > -2:
                            print(f"  ⚠️ 融资余额小幅减少")
                            margin_score = 50
                        else:
                            print(f"  ❌ 融资余额大幅减少，杠杆资金撤退")
                            margin_score = 30
            
            if result["成交额"]:
                try:
                    amount_str = result["成交额"].replace("亿", "")
                    total_amount = float(amount_str)
                    if "融资买入额" in margin_df.columns:
                        financing_buy = latest_margin.get("融资买入额", 0)
                        if isinstance(financing_buy, (int, float)) and total_amount > 0:
                            financing_ratio = (financing_buy / total_amount) * 100
                            result["融资占比"] = f"{financing_ratio:.2f}%"
                            print(f"📊 融资买入占比: {result['融资占比']}")
                            
                            if financing_ratio > 11:
                                print(f"  ⚠️ 融资占比过高(>11%)，市场可能过热")
                            elif financing_ratio > 10:
                                print(f"  🟡 融资占比较高，需警惕过热")
                except Exception:
                    pass
        else:
            print("⚠️ 未获取到融资融券数据")
            margin_score = 50
            
    except Exception as e:
        print(f"⚠️ 融资余额分析失败: {e}")
        margin_score = 50
    
    print()
    
    total_score = int(volume_score * 0.4 + turnover_score * 0.3 + margin_score * 0.3)
    result["得分"] = total_score
    
    if total_score >= 70:
        result["人气判断"] = "✅ 资金面活跃 - 量能充沛，人气旺盛"
        result["操作建议"] = "资金积极入场，可适当参与"
    elif total_score >= 50:
        result["人气判断"] = "🟡 资金面中性 - 量能一般，人气平稳"
        result["操作建议"] = "资金面无明显信号，谨慎操作"
    else:
        result["人气判断"] = "⚠️ 资金面偏弱 - 量能不足，人气低迷"
        result["操作建议"] = "资金观望情绪浓厚，建议等待"
    
    print("=" * 60)
    print(f"🎯 综合判断: {result['人气判断']}")
    print(f"💡 操作建议: {result['操作建议']}")
    print(f"📈 指标得分: {total_score}/100")
    print("=" * 60)
    
    return result


if __name__ == "__main__":
    result = analyze_volume_sentiment()
    print()
    print("📋 分析结果摘要:")
    for key, value in result.items():
        if value is not None:
            print(f"  {key}: {value}")
