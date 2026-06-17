import os
import json
import google.generativeai as genai

def get_insights(metrics_summary, api_key_override=None):
    """
    Sends the metrics summary to Google Gemini to get structured PM recommendations,
    or falls back to mock insights if no API key is available.
    """
    api_key = api_key_override or os.environ.get("GEMINI_API_KEY")
    
    if not api_key:
        return get_mock_insights(metrics_summary)
        
    try:
        # Configure Gemini API
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        prompt = f"""
You are a Senior Product Management Consultant and Product Analytics Expert.
Analyze the following product metrics and generate structured, highly actionable insights.

Metrics Summary:
{json.dumps(metrics_summary, indent=2)}

Please return a valid JSON object matching this schema:
{{
  "improving": [
    {{
      "metric_name": "Metric Name (e.g. Daily Active Users)",
      "trend": "Description of the positive trend (e.g. Up 12% WoW)",
      "positive_drivers": [
        "Possible driver 1 (e.g. Higher engagement from the new onboarding flow)",
        "Possible driver 2"
      ],
      "next_steps": [
        "Recommended action 1 (e.g. Double-down on prompt triggers)",
        "Recommended action 2"
      ]
    }}
  ],
  "declining": [
    {{
      "metric_name": "Metric Name (e.g. Day 7 Retention Rate)",
      "trend": "Description of the negative trend (e.g. Dropped from 18% to 12% this week)",
      "possible_reasons": [
        "Reason 1 (e.g. High friction in dashboard customisation)",
        "Reason 2"
      ],
      "recommended_actions": [
        "Recommended action 1 (e.g. Run an A/B test simplifying the empty state setup)",
        "Recommended action 2"
      ]
    }}
  ],
  "general_recommendation": "A short, high-impact summary of the product health and focus area (e.g. focus on activation cohort vs monetization)."
}}

Return ONLY valid raw JSON, with no markdown formatting tags like ```json or ```.
"""
        response = model.generate_content(prompt)
        response_text = response.text.strip()
        
        # Strip code block decorators if present
        if response_text.startswith("```"):
            lines = response_text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines[-1].startswith("```"):
                lines = lines[:-1]
            response_text = "\n".join(lines).strip()
            
        insights = json.loads(response_text)
        insights["is_mock"] = False
        return insights
        
    except Exception as e:
        print(f"Error calling Gemini API: {e}. Falling back to mock insights.")
        return get_mock_insights(metrics_summary)

def get_mock_insights(metrics_summary):
    """
    Generates smart, highly relevant mock product recommendations
    based on the actual calculated trend statuses.
    """
    kpis = metrics_summary.get("kpis", {})
    improving = []
    declining = []
    
    for key, info in kpis.items():
        name = info["label"]
        val = info["value"]
        status = info["status"]
        
        if status == "declining":
            if key == "dau":
                declining.append({
                    "metric_name": name,
                    "trend": f"Daily active users show a downward trend. Current DAU: {val}.",
                    "possible_reasons": [
                        "User fatigue or lack of repeating utility in the core product loop.",
                        "Technical regression or slow loading speeds on main landing dashboard screens.",
                        "Session duration is too brief, and users fail to complete a critical value path."
                    ],
                    "recommended_actions": [
                        "Implement daily email digests or trigger push reminders for incomplete user actions.",
                        "Check web vitals and optimize page load speeds on high-traffic paths.",
                        "Analyze user-day event counts to identify where the dropout is happening."
                    ]
                })
            elif key == "retention":
                declining.append({
                    "metric_name": name,
                    "trend": f"Day 7 retention has dropped to a critical {val}%.",
                    "possible_reasons": [
                        "Ineffective onboarding that fails to deliver the 'Aha!' moment within the first 24 hours.",
                        "Complexity in the setup process causing users to drop off before experiencing core value.",
                        "Product value proposition is not aligned with initial user expectations."
                    ],
                    "recommended_actions": [
                        "Redesign the activation flow to guide users to create their first report in <3 clicks.",
                        "Add interactive tooltips, progress bars, or onboarding checklists.",
                        "Send a short automated survey to users who churned within the first 48 hours."
                    ]
                })
            elif key == "revenue_growth":
                declining.append({
                    "metric_name": name,
                    "trend": f"Revenue growth has slowed down or declined to {val}%.",
                    "possible_reasons": [
                        "Higher check-out page friction or billing errors.",
                        "Recent churn of a few high-value account tiers.",
                        "Upsells are not prominent or lack compelling value propositions."
                    ],
                    "recommended_actions": [
                        "Conduct audit on billing/payment gateways to resolve check-out issues.",
                        "Run a win-back discount campaign for premium features targeting active team leads.",
                        "Introduce a tier with more volume limits at a slightly lower entry price."
                    ]
                })
            else:
                declining.append({
                    "metric_name": name,
                    "trend": f"This metric has declined. Current: {val}.",
                    "possible_reasons": [
                        "Decreasing user interest or lack of feature updates.",
                        "Usability bottlenecks causing dropouts."
                    ],
                    "recommended_actions": [
                        "Introduce micro-surveys at drop-off points.",
                        "Audit the user flow for this feature to identify points of friction."
                    ]
                })
        elif status == "improving" or (status == "stable" and key in ["dau", "wau", "mau"] and val > 50):
            if key == "dau":
                improving.append({
                    "metric_name": name,
                    "trend": f"DAU is growing steadily. Current DAU: {val}.",
                    "positive_drivers": [
                        "New feature release has spurred high daily repeat usage.",
                        "Successful organic expansion or user invite loop is active."
                    ],
                    "next_steps": [
                        "Double-down on the feature driving daily utility by putting it front-and-center.",
                        "A/B test incentive designs for the user invite buttons to boost organic virality."
                    ]
                })
            elif key == "retention":
                improving.append({
                    "metric_name": name,
                    "trend": f"D7 Retention is strong at {val}%.",
                    "positive_drivers": [
                        "Users are getting immediate utility and completing setup rapidly.",
                        "Sticky notification triggers are bringing users back successfully."
                    ],
                    "next_steps": [
                        "Analyze characteristics of this high-retention cohort to refine target personas.",
                        "A/B test early upsell opportunities for this highly engaged segment."
                    ]
                })
            elif key == "revenue_growth":
                improving.append({
                    "metric_name": name,
                    "trend": f"Revenue growth is solid at {val}% WoW.",
                    "positive_drivers": [
                        "Higher average order value or upgrade volumes.",
                        "New tier pricing adoption is performing exceptionally well."
                    ],
                    "next_steps": [
                        "Run surveys with upgraded users to double check what value drove their purchase.",
                        "Showcase this specific tier features more prominently during onboarding."
                    ]
                })
            else:
                improving.append({
                    "metric_name": name,
                    "trend": f"Trajectory is positive. Current: {val}.",
                    "positive_drivers": [
                        "Core loop optimization is working.",
                        "High user satisfaction and product market fit."
                    ],
                    "next_steps": [
                        "Monitor stability of the feature.",
                        "Look for scaling opportunities."
                    ]
                })

    # Default fallbacks if lists are empty
    if not improving:
        improving.append({
            "metric_name": "Active User Base",
            "trend": f"WAU is healthy at {kpis.get('wau', {}).get('value', 0)} active users.",
            "positive_drivers": [
                "Organic growth and product recommendations.",
                "Stable service performance with high load speeds."
            ],
            "next_steps": [
                "Collect feedback from these active users to guide the product roadmap.",
                "Encourage positive reviews or social shares within the application."
            ]
        })
    if not declining:
        declining.append({
            "metric_name": "Monetization Activation",
            "trend": "Monetization growth has flattened.",
            "possible_reasons": [
                "Pricing and features table in billing page lacks clarity.",
                "Value metric triggers are set too high (users don't hit billing walls)."
            ],
            "recommended_actions": [
                "Make monetization hooks more contextual (e.g. prompt upgrades only when limits are near).",
                "Simplify billing tables and add customer testimonials near call-to-actions."
            ]
        })
        
    return {
        "improving": improving,
        "declining": declining,
        "general_recommendation": "The metrics indicate healthy engagement. Prioritize product activation and refining early-retention loops before scaling marketing or paid user acquisition.",
        "is_mock": True
    }
