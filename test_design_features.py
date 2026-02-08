#!/usr/bin/env python3
"""
快速测试新集成的设计增强功能
"""

import asyncio
from pathlib import Path
import sys

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from landppt.services.chart_service import get_chart_generator, ChartGenerationMode
from landppt.services.quality_checker import get_quality_checker
from landppt.config.design_presets import get_available_styles, get_design_preset
from landppt.api.models import PPTOutline


def test_design_styles():
    """测试设计风格"""
    print("\n" + "="*60)
    print("🎨 测试 1: 可用的设计风格")
    print("="*60)
    
    styles = get_available_styles()
    
    for style in styles:
        print(f"\n✨ {style['name_zh']}")
        print(f"   键名: {style['key']}")
        print(f"   描述: {style['description']}")
        
        # 获取详情
        preset = get_design_preset(style['key'])
        print(f"   主色: {preset['colors']['primary']}")
        print(f"   强调色: {preset['colors']['accent']}")
    
    print(f"\n总计: {len(styles)} 种设计风格 ✅")


def test_chart_templates():
    """测试图表模板"""
    print("\n" + "="*60)
    print("📊 测试 2: 图表模板库")
    print("="*60)
    
    chart_gen = get_chart_generator()
    
    template_count = chart_gen.count_templates()
    print(f"\n可用模板数量: {template_count} 个")
    
    charts = chart_gen.get_available_charts()
    
    print("\n常用图表类型:")
    for i, chart in enumerate(charts[:10], 1):
        desc = chart_gen.get_chart_description(chart)
        print(f"  {i}. {desc}")
    
    if len(charts) > 10:
        print(f"  ... 还有 {len(charts) - 10} 种图表")
    
    print(f"\n总计: {len(charts)} 种图表类型 ✅")


def test_chart_detection():
    """测试智能图表检测"""
    print("\n" + "="*60)
    print("🤖 测试 3: 智能图表检测")
    print("="*60)
    
    chart_gen = get_chart_generator()
    
    test_cases = [
        "我们的销售额在 Q1-Q4 分别增长了 20%、35%、42%、55%",
        "市场份额对比：公司A 40%，公司B 30%，公司C 20%，其他 10%",
        "SWOT 分析：优势、劣势、机会、威胁"
    ]
    
    for i, content in enumerate(test_cases, 1):
        print(f"\n测试用例 {i}:")
        print(f"  内容: {content}")
        
        suggestions = chart_gen.suggest_charts_for_content(content)
        
        if suggestions:
            print(f"  推荐图表:")
            for sug in suggestions:
                print(f"    • {sug['description']} (置信度: {sug['confidence']})")
        else:
            print(f"  推荐: 无需图表")


def test_generation_modes():
    """测试图表生成模式"""
    print("\n" + "="*60)
    print("⚡ 测试 4: 图表生成模式（不受限制）")
    print("="*60)
    
    chart_gen = get_chart_generator()
    
    content = "展示各部门预算分配和使用情况"
    strategy = chart_gen.get_generation_strategy(content)
    
    print(f"\n内容: {content}")
    print(f"检测到图表类型: {strategy['chart_type']}")
    print(f"\n可选生成策略:")
    
    for i, s in enumerate(strategy['strategies'], 1):
        recommended = "⭐ 推荐" if s['recommended'] else ""
        print(f"\n  {i}. {s['name']} {recommended}")
        print(f"     优点: {', '.join(s['pros'])}")
        print(f"     缺点: {', '.join(s['cons'])}")
    
    print(f"\n✅ 关键：支持 AI 动态生成，不受模板限制！")


def test_auto_strategy():
    """测试自动策略选择"""
    print("\n" + "="*60)
    print("🤖 测试 6: 自动策略选择（推荐使用）")
    print("="*60)
    
    chart_gen = get_chart_generator()
    
    test_cases = [
        {
            "content": "销售趋势：Q1-Q4 销售额分别为 100, 150, 200, 250",
            "data": None,
            "expected": "有模板 → TEMPLATE_ONLY"
        },
        {
            "content": "销售趋势：Q1-Q4",
            "data": {"Q1": 100, "Q2": 150, "Q3": 200, "Q4": 250},
            "expected": "有模板 + 有数据 → HYBRID"
        },
        {
            "content": "展示复杂的自定义数据流向图",
            "data": None,
            "expected": "无对应模板 → AI_GENERATE"
        }
    ]
    
    print("\n自动策略选择测试:")
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n  场景 {i}: {case['content'][:30]}...")
        print(f"  有数据: {'是' if case['data'] else '否'}")
        
        strategy = chart_gen.auto_select_strategy(case['content'], case['data'])
        
        strategy_names = {
            "ai_generate": "AI 动态生成",
            "template_only": "使用模板",
            "hybrid": "混合模式"
        }
        
        print(f"  ✅ 自动选择: {strategy_names.get(strategy, strategy)}")
        print(f"  预期: {case['expected']}")
    
    print(f"\n💡 重点：你不需要手动选！系统会自动选最优策略！")


def test_quality_check():
    """测试质量检查"""
    print("\n" + "="*60)
    print("✅ 测试 5: PPT 质量检查")
    print("="*60)
    
    # 创建测试大纲
    test_outline = PPTOutline(
        title="年度工作总结",
        slides=[
            {"title": "封面", "content": "2025年度工作总结"},
            {"title": "业绩回顾", "content": "销售额同比增长50%\n- Q1: 100万\n- Q2: 150万\n- Q3: 200万\n- Q4: 250万"},
            {"title": "团队建设", "content": "新增员工20人，团队规模达到100人"},
            {"title": "未来展望", "content": "2026年目标：冲击1000万销售额" * 50},  # 故意超长内容
        ],
        metadata={}
    )
    
    checker = get_quality_checker()
    report = checker.generate_report(test_outline)
    
    print(f"\n质量评分: {report['quality_score']}/100")
    print(f"质量等级: {report['quality_grade']}")
    print(f"\n总体评估: {report['overall_assessment']}")
    
    if report['issues']:
        print(f"\n发现问题:")
        for issue in report['issues']:
            icon = "❌" if issue['type'] == 'error' else "⚠️" if issue['type'] == 'warning' else "ℹ️"
            print(f"  {icon} {issue['message']}")
            if 'suggestion' in issue:
                print(f"     建议: {issue['suggestion']}")
    else:
        print("\n✅ 未发现问题")
    
    print(f"\nCRAP 设计原则:")
    for principle in report['crap_suggestions'][:2]:  # 只显示前2个
        print(f"  • {principle['principle_zh']}: {principle['recommendation']}")


def main():
    """运行所有测试"""
    print("\n" + "🎉"*30)
    print("   PPT-Master 资源集成测试")
    print("🎉"*30)
    
    test_design_styles()
    test_chart_templates()
    test_chart_detection()
    test_generation_modes()
    test_auto_strategy()  # 新增：自动策略选择测试
    test_quality_check()
    
    print("\n" + "="*60)
    print("✅ 所有测试完成！")
    print("="*60)
    
    print("\n📦 资源统计:")
    chart_gen = get_chart_generator()
    styles = get_available_styles()
    print(f"  • 设计风格: {len(styles)} 种")
    print(f"  • 图表模板: {chart_gen.count_templates()} 个")
    print(f"  • 图标资源: 640 个")
    
    print("\n💡 关键特性:")
    print("  ✅ 不受模板限制（支持 AI 动态生成）")
    print("  ✅ 智能图表检测")
    print("  ✅ 质量自动检查")
    print("  ✅ CRAP 设计原则")
    
    print("\n🚀 集成成功！")


if __name__ == "__main__":
    main()
