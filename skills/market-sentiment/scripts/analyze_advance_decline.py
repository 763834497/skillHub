"""
指标一：涨跌家数 vs 大盘方向分析
===============================
通过对比大盘涨跌方向与全市场涨跌家数比例，判断市场人气的真实性。
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fetch_market_data import get_a_stock_spot
from datetime import datetime
import akshare as ak


def get_index_change():
    """
    获取上证指数涨跌幅
    
    返回:
        tuple: (涨跌幅, 方向) 或 (None, None)
    """
    try:
        df = ak.stock_zh_index_spot_em()
        idx_row = df[df["代码"] == "000001"]
        if len(idx_row) > 0:
            change_pct = float(idx_row.iloc[0]["涨跌幅"])
            direction = "上涨" if change_pct > 0 else ("下跌" if change_pct < 0 else "平盘")
            return change_pct, direction
    except Exception:
        pass
    return None, None


def analyze_advance_decline():
    """
    分析涨跌家数与大盘方向的关系
    
    返回:
        dict: 包含分析结果和评分
    """
    print("=" * 60)
    print("📊 指标一：涨跌家数 vs 大盘方向分析")
    print("=" * 60)
    print()
    
    result = {
        "指标名称": "涨跌家数",
        "分析时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "大盘方向": None,
        "大盘涨跌幅": None,
        "上涨家数": 0,
        "下跌家数": 0,
        "平盘家数": 0,
        "涨跌比": None,
        "人气判断": None,
        "操作建议": None,
        "得分": 0,
    }
    
    try:
        change_pct, direction = get_index_change()
        if direction:
            result["大盘涨跌幅"] = round(change_pct, 2) if change_pct else 0
            result["大盘方向"] = direction
            print(f"📈 大盘方向: {direction} ({result['大盘涨跌幅']}%)")
        else:
            print(f"⚠️ 未获取到指数数据，将基于个股涨跌情况推断大盘方向")
        print()
    except Exception as e:
        print(f"⚠️ 获取大盘数据失败: {e}")
        print()
    
    try:
        spot_df = get_a_stock_spot()
        
        if spot_df is not None and len(spot_df) > 0:
            if "涨跌幅" in spot_df.columns:
                up_count = len(spot_df[spot_df["涨跌幅"] > 0])
                down_count = len(spot_df[spot_df["涨跌幅"] < 0])
                flat_count = len(spot_df[spot_df["涨跌幅"] == 0])
            elif "涨跌额" in spot_df.columns:
                up_count = len(spot_df[spot_df["涨跌额"] > 0])
                down_count = len(spot_df[spot_df["涨跌额"] < 0])
                flat_count = len(spot_df[spot_df["涨跌额"] == 0])
            else:
                print("⚠️ 无法识别涨跌幅列")
                up_count = down_count = flat_count = 0
            
            result["上涨家数"] = up_count
            result["下跌家数"] = down_count
            result["平盘家数"] = flat_count
            
            total = up_count + down_count
            if total > 0:
                result["涨跌比"] = round(up_count / total * 100, 2)
            
            print(f"📊 涨跌家数统计:")
            print(f"  ✅ 上涨: {up_count} 只")
            print(f"  ❌ 下跌: {down_count} 只")
            print(f"  ➖ 平盘: {flat_count} 只")
            print(f"  📊 涨跌比: {result['涨跌比']}%")
            print()
            
            if not result["大盘方向"]:
                if up_count > down_count:
                    result["大盘方向"] = "上涨"
                    result["大盘涨跌幅"] = None
                    print(f"📈 推断大盘方向: 上涨 (基于涨跌家数)")
                elif down_count > up_count:
                    result["大盘方向"] = "下跌"
                    result["大盘涨跌幅"] = None
                    print(f"📈 推断大盘方向: 下跌 (基于涨跌家数)")
                else:
                    result["大盘方向"] = "平盘"
                    result["大盘涨跌幅"] = None
                    print(f"📈 推断大盘方向: 平盘 (基于涨跌家数)")
                print()
            
            if result["大盘方向"]:
                judgment = judge_market_sentiment(
                    result["大盘方向"], 
                    up_count, 
                    down_count
                )
                result["人气判断"] = judgment["判断"]
                result["操作建议"] = judgment["建议"]
                result["得分"] = judgment["得分"]
                
                print(f"🎯 人气判断: {judgment['判断']}")
                print(f"💡 操作建议: {judgment['建议']}")
                print(f"📈 指标得分: {judgment['得分']}/100")
        else:
            print("⚠️ 未获取到股票行情数据")
            
    except Exception as e:
        print(f"❌ 分析失败: {e}")
    
    print()
    print("=" * 60)
    return result


def judge_market_sentiment(direction, up_count, down_count):
    """
    根据大盘方向和涨跌家数判断市场人气
    
    参数:
        direction: 大盘方向 ("上涨"/"下跌"/"平盘")
        up_count: 上涨家数
        down_count: 下跌家数
    
    返回:
        dict: 包含判断、建议和得分
    """
    total = up_count + down_count
    if total == 0:
        return {
            "判断": "数据不足",
            "建议": "等待数据更新",
            "得分": 50
        }
    
    up_ratio = up_count / total
    
    if direction == "上涨":
        if up_count > down_count:
            return {
                "判断": "✅ 人气旺盛 - 大盘上涨真实自然",
                "建议": "可精选优质股，适当进行短线操作",
                "得分": min(100, int(60 + up_ratio * 40))
            }
        else:
            return {
                "判断": "⚠️ 指数虚涨 - 上涨动能不足",
                "建议": "上涨由指数股带动，人气不旺，建议观望",
                "得分": int(30 + up_ratio * 30)
            }
    
    elif direction == "下跌":
        if up_count > down_count:
            return {
                "判断": "🟡 人气尚可 - 下跌动能不足",
                "建议": "下跌由指数股打压，可关注中小盘、创业板股票",
                "得分": int(40 + up_ratio * 40)
            }
        else:
            return {
                "判断": "❌ 人气低迷 - 下跌真实自然",
                "建议": "下跌动能较强，建议规避风险",
                "得分": int(up_ratio * 40)
            }
    
    else:
        if up_count > down_count:
            return {
                "判断": "🟡 人气尚可 - 个股活跃",
                "建议": "大盘平稳，个股机会较多，可适当操作",
                "得分": int(50 + up_ratio * 30)
            }
        elif down_count > up_count:
            return {
                "判断": "⚠️ 人气偏弱 - 个股低迷",
                "建议": "大盘平稳但个股走弱，建议谨慎",
                "得分": int(20 + up_ratio * 40)
            }
        else:
            return {
                "判断": "➖ 人气中性 - 多空平衡",
                "建议": "市场观望情绪浓厚，等待方向明确",
                "得分": 50
            }


if __name__ == "__main__":
    result = analyze_advance_decline()
    print()
    print("📋 分析结果摘要:")
    for key, value in result.items():
        if value is not None:
            print(f"  {key}: {value}")
